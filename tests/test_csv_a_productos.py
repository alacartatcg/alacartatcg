"""scripts/csv_a_productos.py: CSV del inventario -> productos.js."""
import contextlib
import datetime
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ayuda import DATOS, RAIZ, leer_productos, requiere_node
import csv_a_productos as cp

PRODUCTOS_PREVIO = '''const CONFIG = {
  tienda: "Tienda de prueba",
  whatsapp: "5210000000000",
  moneda: "MXN",
  ordenSets: ["Delta Reign", "Chaos Rising"],
  notaEntrega: "Envíos a todo México",
  actualizado: "2020-01-01",
};

const PRODUCTOS = [
  {
    nombre: "Elite Trainer Box Chaos Rising",
    detalle: "Chaos Rising",
    categoria: "Elite Trainer Box",
    precio: 1000,
    stock: 0,
    imagen: "img/chaos-rising-elite-trainer-box.webp",
    nuevo: false,
    descripcion: "Descripción escrita antes.",
    contenido: ["9 sobres"],
    fotos: ["img/real-1.webp"],
  },
];
'''


class TestFunciones(unittest.TestCase):
    def test_numero(self):
        self.assertEqual(cp.numero("$1,299.00"), 1299.0)
        self.assertEqual(cp.numero(" 650 "), 650.0)
        self.assertIsNone(cp.numero(""))
        self.assertIsNone(cp.numero(None))
        self.assertIsNone(cp.numero("abc"))

    def test_entero_si_se_puede(self):
        self.assertEqual(cp.entero_si_se_puede(1299.0), 1299)
        self.assertIsInstance(cp.entero_si_se_puede(1299.0), int)
        self.assertEqual(cp.entero_si_se_puede(99.5), 99.5)

    def test_verdadero(self):
        for t in ("si", "Sí", "x", "1", "TRUE", " yes "):
            self.assertTrue(cp.verdadero(t), t)
        for t in ("no", "", None, "0"):
            self.assertFalse(cp.verdadero(t), t)

    def test_lista(self):
        self.assertEqual(cp.lista("a | b || c "), ["a", "b", "c"])
        self.assertEqual(cp.lista(""), [])

    def test_normalizar_nombre(self):
        self.assertEqual(cp.normalizar_nombre(" ETB Chaos Rising "), "Elite Trainer Box Chaos Rising")
        self.assertEqual(cp.normalizar_nombre("Mega Charizard Ex Box"), "Mega Charizard ex Box")

    def test_categoria_de(self):
        casos = {
            "Micas ETB Chaos Rising": "Accesorios",
            "Sleeves Pikachu": "Accesorios",
            "Binder": "Accesorios",
            "Binder Collection": "Colecciones",
            "ETB Delta Reign": "Elite Trainer Box",
            "Elite Trainer Box Pitch Black": "Elite Trainer Box",
            "Booster Bundle": "Booster Bundle",
            "Booster Box": "Booster Box",
            "Display japonés": "Booster Box",
            "Booster Blister": "Blisters",
            "Mini Tin Pikachu": "Mini Tins",
            "Figure Collection Mew": "Colecciones",
        }
        for nombre, cat in casos.items():
            with self.subTest(nombre):
                self.assertEqual(cp.categoria_de(cp.normalizar_nombre(nombre), nombre), cat)


class ConArchivoTemporal(unittest.TestCase):
    """productos.js de prueba en una carpeta temporal (nunca se toca el real)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.salida = self.tmp / "productos.js"
        self.salida.write_text(PRODUCTOS_PREVIO, encoding="utf-8")
        p = mock.patch.object(cp, "SALIDA", self.salida)
        p.start()
        self.addCleanup(p.stop)


class TestConstruir(ConArchivoTemporal):
    def setUp(self):
        super().setUp()
        self.productos = cp.construir(DATOS / "inventario.csv")
        self.por_nombre = {p["nombre"]: p for p in self.productos}

    def test_ignora_sin_precio_o_sin_nombre(self):
        self.assertNotIn("Producto sin precio", self.por_nombre)
        self.assertEqual(len(self.productos), 4)

    def test_suma_filas_repetidas(self):
        etb = self.por_nombre["Elite Trainer Box Chaos Rising"]
        self.assertEqual(etb["stock"], 3)
        self.assertEqual(etb["precio"], 1299)
        self.assertTrue(etb["nuevo"])

    def test_filtro_manda_sobre_categoria(self):
        self.assertEqual(self.por_nombre["Mega Charizard ex Box"]["categoria"], "Colecciones especiales")
        self.assertEqual(self.por_nombre["Booster Box"]["categoria"], "Booster Box")

    def test_conserva_textos_e_imagen_previos(self):
        etb = self.por_nombre["Elite Trainer Box Chaos Rising"]
        self.assertEqual(etb["imagen"], "img/chaos-rising-elite-trainer-box.webp")
        self.assertEqual(etb["descripcion"], "Descripción escrita antes.")
        self.assertEqual(etb["contenido"], ["9 sobres"])
        self.assertEqual(etb["fotos"], ["img/real-1.webp"])

    def test_textos_por_defecto(self):
        bundle = self.por_nombre["Booster Bundle Chaos Rising"]
        self.assertEqual(bundle["imagen"], "img/cr-bundle.webp")
        self.assertEqual(bundle["descripcion"], cp.DESCRIPCION_DEFECTO)
        self.assertEqual(bundle["contenido"], [])
        self.assertFalse(bundle["nuevo"])

    def test_no_publica_costo(self):
        for p in self.productos:
            self.assertNotIn("costo", {k.lower() for k in p})

    def test_orden_por_expansion_y_precio(self):
        self.assertEqual([(p["detalle"], p["precio"]) for p in self.productos],
                         [("Chaos Rising", 1299), ("Chaos Rising", 650), ("Delta Reign", 2500), ("Delta Reign", 999)])

    def test_catalogo_reemplaza_textos(self):
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            catalogo = cp.leer_catalogo(DATOS / "catalogo.csv")
        self.assertIn("repetido", salida.getvalue())  # el repetido avisa y gana el primero
        etb = {p["nombre"]: p for p in cp.construir(DATOS / "inventario.csv", catalogo)}["Elite Trainer Box Chaos Rising"]
        self.assertEqual(etb["descripcion"], "Caja de entrenador de Chaos Rising.")
        self.assertEqual(etb["contenido"], ["9 sobres", "65 micas"])


@requiere_node
class TestEscribir(ConArchivoTemporal):
    def test_ida_y_vuelta(self):
        productos = cp.construir(DATOS / "inventario.csv")
        cp.escribir(productos)
        datos = leer_productos(self.salida)
        # CONFIG se conserva tal cual (incluido ordenSets) y la fecha pasa a hoy
        self.assertEqual(datos["CONFIG"]["tienda"], "Tienda de prueba")
        self.assertEqual(datos["CONFIG"]["ordenSets"], ["Delta Reign", "Chaos Rising"])
        self.assertEqual(datos["CONFIG"]["actualizado"], datetime.date.today().isoformat())
        self.assertEqual(datos["PRODUCTOS"], productos)
        # leer_detalles_existentes entiende lo que escribe el script
        previos = cp.leer_detalles_existentes()
        for p in productos:
            self.assertEqual(previos[(p["nombre"], p["detalle"])]["descripcion"], p["descripcion"])

    def test_lee_el_productos_js_real(self):
        # El parser del script debe entender el productos.js publicado (lo escriben admin.html y el script)
        with mock.patch.object(cp, "SALIDA", RAIZ / "productos.js"):
            previos = cp.leer_detalles_existentes()
        reales = leer_productos()["PRODUCTOS"]
        self.assertEqual(len(previos), len({(p["nombre"], p["detalle"]) for p in reales}))


if __name__ == "__main__":
    unittest.main()
