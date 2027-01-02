"""scripts/csv_a_cartas.py: catálogo de cartas sueltas (CSV) -> cartas.js."""
import contextlib
import csv
import datetime
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.ayuda import DATOS, RAIZ, leer_cartas_js, requiere_node
import csv_a_cartas as cc


def carta(**datos):
    base = {"nombre": "Pikachu", "expansion": "Chaos Rising", "numero": "057/165", "idioma": "Español",
            "condicion": "NM", "acabado": "Normal", "precio": 50, "stock": 1, "imagen": "",
            "fotos": [], "nota": "", "nuevo": False}
    return {**base, **datos}


class TestNormalizar(unittest.TestCase):
    def test_carta_de_fila(self):
        c = cc.carta_de_fila({"Carta": "Pikachu", "Expansión": "CR", "Número": "1",
                              "Idioma": "es", "Condición": "near mint", "Acabado": "rh"})
        self.assertEqual((c["idioma"], c["condicion"], c["acabado"]), ("Español", "NM", "Reverse"))

    def test_valores_por_defecto(self):
        c = cc.carta_de_fila({"Carta": "Pikachu"})
        self.assertEqual((c["condicion"], c["acabado"]), ("NM", "Normal"))

    def test_columnas_sin_acento(self):
        c = cc.carta_de_fila({"Nombre": "Mew", "Expansion": "151", "Numero": "151/165", "Condicion": "lp"})
        self.assertEqual((c["nombre"], c["expansion"], c["numero"], c["condicion"]), ("Mew", "151", "151/165", "LP"))

    def test_tablas(self):
        for texto, esperado in {"ingles": "Inglés", "EN": "Inglés", "jp": "Japonés", "Español": "Español"}.items():
            self.assertEqual(cc.normal(texto, cc.IDIOMAS), esperado)
        for texto, esperado in {"lightly played": "LP", "Played": "MP", "dañada": "DMG", "hp": "HP"}.items():
            self.assertEqual(cc.normal(texto, cc.CONDICIONES), esperado)
        self.assertEqual(cc.normal("Reverse Holo", cc.ACABADOS), "Reverse")


class ConCarpetaTemporal(unittest.TestCase):
    """cartas.js e inventario/cartas.csv de prueba en una carpeta temporal."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.salida = self.tmp / "cartas.js"
        self.catalogo = self.tmp / "inventario" / "cartas.csv"
        for nombre, valor in (("SALIDA", self.salida), ("CATALOGO", self.catalogo), ("RAIZ", self.tmp)):
            p = mock.patch.object(cc, nombre, valor)
            p.start()
            self.addCleanup(p.stop)


class TestConstruir(ConCarpetaTemporal):
    def construir(self):
        return {c["nombre"]: c for c in cc.construir(DATOS / "cartas.csv")}

    def test_junta_repetidas(self):
        pika = self.construir()["Pikachu"]
        self.assertEqual(pika["stock"], 3)
        self.assertEqual(pika["precio"], 60)  # gana el precio de la última fila

    def test_normaliza(self):
        cartas = self.construir()
        self.assertEqual(cartas["Charizard ex"]["precio"], 1200)
        self.assertEqual((cartas["Charizard ex"]["condicion"], cartas["Charizard ex"]["acabado"]), ("LP", "Reverse"))
        self.assertEqual(cartas["Charizard ex"]["nota"], "Marca ligera")
        self.assertEqual(cartas["Bulbasaur"]["idioma"], "Inglés")

    def test_sin_precio_queda_en_cero(self):
        self.assertEqual(self.construir()["Mewtwo"]["precio"], 0)

    def test_ignora_sin_nombre_y_no_publica_costo(self):
        cartas = self.construir()
        self.assertEqual(len(cartas), 4)
        for c in cartas.values():
            self.assertEqual(set(c), set(cc.CAMPOS))

    def test_conserva_imagen_fotos_y_nota_previas(self):
        cc.escribir([carta(stock=1, imagen="img/cartas/pika.webp", fotos=["img/cartas/pika-real.webp"], nota="Nota previa")])
        pika = self.construir()["Pikachu"]
        self.assertEqual(pika["imagen"], "img/cartas/pika.webp")
        self.assertEqual(pika["fotos"], ["img/cartas/pika-real.webp"])
        self.assertEqual(pika["nota"], "Nota previa")

    def test_columna_fotos_vacia_borra_fotos(self):
        cc.escribir([carta(fotos=["img/cartas/vieja.webp"])])
        csv_ = self.tmp / "con-fotos.csv"
        csv_.write_text("Carta,Expansión,Número,Idioma,Condición,Cantidad,Precio Venta,Fotos\n"
                        "Pikachu,Chaos Rising,057/165,es,NM,1,50,\n", encoding="utf-8")
        self.assertEqual(cc.construir(csv_)[0]["fotos"], [])

    def test_ordenar_por_expansion(self):
        cartas = [carta(nombre="A", expansion="X"), carta(nombre="B", expansion="Y"), carta(nombre="C", expansion="X")]
        self.assertEqual([c["nombre"] for c in cc.ordenar(cartas)], ["A", "C", "B"])


@requiere_node
class TestEscribir(ConCarpetaTemporal):
    def test_ida_y_vuelta(self):
        cartas = [carta(), carta(nombre="Charizard ex", numero="006/165", condicion="LP", acabado="Reverse",
                                 precio=1200, fotos=["a.webp", "b.webp"], nota='Con "comillas"', nuevo=True)]
        cc.escribir(cartas, "2026-01-15")
        self.assertEqual(cc.leer_cartas(), cartas)
        self.assertEqual(cc.fecha_actual(), "2026-01-15")
        datos = leer_cartas_js(self.salida)  # JS válido para el navegador
        self.assertEqual(datos["CARTAS"], cartas)
        self.assertEqual(datos["CARTAS_ACTUALIZADO"], "2026-01-15")

    def test_fecha_de_hoy(self):
        cc.escribir([carta()])
        self.assertEqual(cc.fecha_actual(), datetime.date.today().isoformat())

    def test_lee_el_cartas_js_real(self):
        with mock.patch.object(cc, "SALIDA", RAIZ / "cartas.js"):
            self.assertEqual(cc.leer_cartas(), leer_cartas_js()["CARTAS"])


class TestCatalogo(ConCarpetaTemporal):
    def test_fila_de_carta_guarda_el_costo(self):
        c = {"nombre": "Pikachu", "expansion": "X", "numero": "1", "idioma": "Inglés", "condicion": "NM",
             "acabado": "Normal", "stock": 1, "precio": 10, "imagen": "", "fotos": [], "nota": "", "nuevo": False}
        self.assertEqual(cc.fila_de_carta(c)["Costo"], "")
        self.assertEqual(cc.fila_de_carta({**c, "costo": 0})["Costo"], "0")
        self.assertEqual(cc.fila_de_carta({**c, "costo": 7.5})["Costo"], "7.5")
        self.assertIn("Costo", cc.COLUMNAS_CATALOGO)
        self.assertNotIn("costo", cc.CAMPOS)  # nunca se publica

    def test_crea_catalogo_sin_ejemplos(self):
        cc.escribir([carta(), carta(nombre="Ejemplo", expansion="Ejemplo")])
        with contextlib.redirect_stdout(io.StringIO()):
            filas, columnas = cc.leer_catalogo()
        self.assertEqual([f["Carta"] for f in filas], ["Pikachu"])
        self.assertEqual(columnas, cc.COLUMNAS_CATALOGO)
        self.assertTrue(self.catalogo.read_bytes().startswith(b"\xef\xbb\xbf"), "el CSV lleva BOM para Excel")

    def test_conserva_columnas_privadas(self):
        self.catalogo.parent.mkdir()
        shutil.copy(DATOS / "cartas.csv", self.catalogo)
        filas, columnas = cc.leer_catalogo()
        self.assertIn("Costo", columnas)
        cc.escribir_catalogo(filas, columnas)
        with open(self.catalogo, newline="", encoding="utf-8-sig") as f:
            self.assertEqual(next(csv.DictReader(f))["Costo"], "10")
        # ...pero el costo no llega a cartas.js
        cc.regenerar_desde_catalogo("2026-01-01")
        texto = self.salida.read_text(encoding="utf-8")
        self.assertNotIn("Costo", texto)
        self.assertNotIn("costo", texto)


if __name__ == "__main__":
    unittest.main()
