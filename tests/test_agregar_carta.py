"""scripts/agregar_carta.py: funciones que no usan la red ni la cámara.

Necesita Pillow, OpenCV y timm (entorno ~/.venvs/escaner); si no están, se salta:
    ~/.venvs/escaner/bin/python -m unittest tests.test_agregar_carta -v
"""
import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import tests.ayuda  # noqa: F401  (agrega scripts/ al path)

try:
    from PIL import Image
    import agregar_carta as ac
except ImportError:  # sin el entorno del escáner
    ac = None


@unittest.skipIf(ac is None, "falta el entorno del escáner (~/.venvs/escaner)")
class TestValidadores(unittest.TestCase):
    def test_necesita_foto_real(self):
        self.assertFalse(ac.necesita_foto_real("NM", 300))
        self.assertFalse(ac.necesita_foto_real("NM", 0))
        self.assertTrue(ac.necesita_foto_real("NM", 301))
        self.assertTrue(ac.necesita_foto_real("LP", 20))

    def test_precio(self):
        self.assertEqual(ac.precio(""), 0)  # vacío: sin precio todavía
        self.assertEqual(ac.precio("$1,200"), 1200)
        self.assertEqual(ac.precio("99.5"), 99.5)
        self.assertIsNone(ac.precio("-5"))
        self.assertIsNone(ac.precio("abc"))

    def test_costo(self):
        self.assertEqual(ac.costo(""), "")  # vacío: no se sabe
        self.assertEqual(ac.costo("0"), 0)  # gratis sí cuenta
        self.assertEqual(ac.costo("$1,050"), 1050)
        self.assertIsNone(ac.costo("-1"))
        self.assertIsNone(ac.costo("caro"))

    def test_sumar_costo(self):
        def suma(fila, nuevo, piezas):
            with contextlib.redirect_stdout(io.StringIO()):
                ac.sumar_costo(fila, nuevo, piezas)
            return fila.get("Costo", "")
        self.assertEqual(suma({"Cantidad": "1", "Costo": "50"}, 70, 1), "60")   # promedio
        self.assertEqual(suma({"Cantidad": "3", "Costo": "10"}, 30, 1), "15")   # según cantidades
        self.assertEqual(suma({"Cantidad": "1", "Costo": "50"}, "", 1), "50")   # sin dato: no cambia
        self.assertEqual(suma({"Cantidad": "2", "Costo": ""}, 40, 1), "40")
        self.assertEqual(suma({"Cantidad": "0", "Costo": "50"}, 70, 1), "70")   # ya no quedaban
        self.assertEqual(suma({"Cantidad": "2", "Costo": "50"}, 70, 0), "70")   # solo corrección

    def test_condicion(self):
        self.assertEqual(ac.condicion("near mint"), "NM")
        self.assertEqual(ac.condicion("lp"), "LP")
        self.assertIsNone(ac.condicion("buena"))

    def test_entero_positivo_y_si_no(self):
        self.assertEqual(ac.entero_positivo("3"), 3)
        self.assertIsNone(ac.entero_positivo("0"))
        self.assertIsNone(ac.entero_positivo("dos"))
        self.assertTrue(ac.si_no("Sí"))
        self.assertFalse(ac.si_no("no"))

    def test_opcion(self):
        idioma = ac.opcion(ac.IDIOMAS)
        self.assertEqual(idioma("e"), "Español")
        self.assertEqual(idioma("Inglés"), "Inglés")
        self.assertIsNone(idioma(""))

    def test_id_tcgdex(self):
        for bueno in ("mep-039", "sv07-023", "me02.5-113"):
            self.assertRegex(bueno, ac.ID_TCGDEX)
        for malo in ("hola", "sv07 023", "-023"):
            self.assertNotRegex(malo, ac.ID_TCGDEX)

    def test_slug_y_nombre_archivo(self):
        self.assertEqual(ac.slug("Pokémon Día: 057/165"), "pokemon-dia-057-165")
        c = {"expansion": "Chaos Rising", "numero": "057/165", "idioma": "Español", "condicion": "NM", "acabado": "Holo"}
        self.assertEqual(ac.nombre_archivo(c, {"set": "me04", "localId": "057"}), "me04-057-es-nm-holo")
        self.assertEqual(ac.nombre_archivo(c, None), "chaos-rising-057-165-es-nm-holo")


@unittest.skipIf(ac is None, "falta el entorno del escáner (~/.venvs/escaner)")
class TestFotos(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for nombre, valor in (("RAIZ", self.tmp), ("CARPETA_FOTOS", self.tmp / "img" / "cartas")):
            p = mock.patch.object(ac, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        silencio = contextlib.redirect_stdout(io.StringIO())
        silencio.__enter__()
        self.addCleanup(silencio.__exit__, None, None, None)

    def test_sin_margen(self):
        img = Image.new("RGBA", (100, 140), (0, 0, 0, 0))
        img.paste(Image.new("RGBA", (60, 84), (200, 0, 0, 255)), (20, 30))
        self.assertEqual(ac.sin_margen(img).size, (60, 84))
        lleno = Image.new("RGB", (50, 70), "white")
        self.assertEqual(ac.sin_margen(lleno).size, (50, 70))

    def test_guardar_foto_no_pisa_y_conserva_sufijo(self):
        img = Image.new("RGB", (630, 880), "blue")
        a = ac.guardar_foto(img, True, "me04-057-es-nm-normal", "-oficial")
        b = ac.guardar_foto(img, True, "me04-057-es-nm-normal", "-oficial")
        self.assertEqual(a, "img/cartas/me04-057-es-nm-normal-oficial.webp")
        # index.html reconoce la oficial por el sufijo -oficial.webp: el número va antes
        self.assertEqual(b, "img/cartas/me04-057-es-nm-normal-2-oficial.webp")
        with Image.open(self.tmp / b) as guardada:
            self.assertLessEqual(guardada.width, 800)
            self.assertEqual(guardada.mode, "RGBA")  # esquinas redondeadas con transparencia

    def fotos(self, condicion, precio, oficial):
        c = {"expansion": "Chaos Rising", "numero": "057/165", "idioma": "Español",
             "condicion": condicion, "acabado": "Normal", "precio": precio}
        foto = self.tmp / "pika.jpg"
        foto.touch()
        op = SimpleNamespace(sin_recorte=False, oficial=None)
        with mock.patch.object(ac, "guardar_oficial", return_value=oficial):
            return ac.fotos_de_carta(c, {"set": "me04", "localId": "057", "id": "me04-057"},
                                     Image.new("RGB", (630, 880)), True, foto, op)

    def test_nm_barata_solo_oficial(self):
        self.assertEqual(self.fotos("NM", 50, "img/cartas/x-oficial.webp"), ("img/cartas/x-oficial.webp", []))

    def test_cara_o_usada_lleva_foto_real(self):
        imagen, fotos = self.fotos("LP", 50, "img/cartas/x-oficial.webp")
        self.assertEqual(imagen, "img/cartas/x-oficial.webp")
        self.assertEqual(fotos, ["img/cartas/me04-057-es-lp-normal.webp"])

    def test_sin_oficial_la_foto_real_es_la_principal(self):
        imagen, fotos = self.fotos("NM", 50, None)
        self.assertEqual((imagen, fotos), ("img/cartas/me04-057-es-nm-normal.webp", []))


if __name__ == "__main__":
    unittest.main()
