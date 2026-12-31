"""scripts/montaje.py y scripts/agregar_lote.py, con fotos sintéticas (sin red).

Necesita Pillow y OpenCV (entorno ~/.venvs/escaner); si no están, se salta:
    ~/.venvs/escaner/bin/python -m unittest tests.test_montaje -v
"""
import contextlib
import csv
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tests.ayuda  # noqa: F401  (agrega scripts/ al path)

try:
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw
    import agregar_carta as ac
    import agregar_lote as al
    import csv_a_cartas as cc
    import montaje as mj
except ImportError:  # sin el entorno del escáner
    mj = None


def carta_sintetica(semilla=1, tam=(630, 880)):
    """Una "carta" con mucha textura (SIFT necesita puntos) y esquinas redondeadas."""
    rng = np.random.default_rng(semilla)
    img = Image.new("RGB", tam, (230, 200, 60))
    d = ImageDraw.Draw(img)
    for _ in range(260):
        x, y = rng.integers(20, tam[0] - 60), rng.integers(20, tam[1] - 60)
        w, h = rng.integers(10, 60, 2)
        color = tuple(int(v) for v in rng.integers(0, 255, 3))
        if rng.random() < 0.5:
            d.rectangle([x, y, x + w, y + h], fill=color)
        else:
            d.ellipse([x, y, x + w, y + h], fill=color)
    return ac.esquinas_redondeadas(img)


def foto_sintetica(oficial, mm_px=20.0, origen=(400, 500)):
    """Foto oscura con la carta y un toploader (orillas brillantes) en posiciones conocidas.
    Regresa (foto, esquinas de la carta, esquinas del toploader)."""
    W, H = 2200, 3000
    foto = np.full((H, W, 3), 40, np.uint8)
    ox, oy = origen

    def a_px(x, y):
        return ox + x * mm_px, oy + y * mm_px

    L, T, R, B = mj.TOPLOADER_MM
    top = np.float32([a_px(L, T), a_px(R, T), a_px(R, B), a_px(L, B)])
    # plástico: relleno apenas más claro y orilla brillante delgada
    cv2.fillPoly(foto, [top.astype(np.int32)], (70, 70, 70))
    cv2.polylines(foto, [top.astype(np.int32)], True, (235, 235, 235), 5)
    carta = np.float32([a_px(0, 0), a_px(63, 0), a_px(63, 88), a_px(0, 88)])
    of = np.asarray(oficial.convert("RGBA"))
    h, w = of.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), carta)
    capa = cv2.warpPerspective(of, M, (W, H))
    a = capa[..., 3:4] / 255.0
    foto = (capa[..., :3] * a + foto * (1 - a)).astype(np.uint8)
    # base de acrílico: dos patas claras debajo
    cx = (top[2][0] + top[3][0]) / 2
    yb = top[2][1]
    for dx in (-200, 160):
        cv2.rectangle(foto, (int(cx + dx), int(yb - 20)), (int(cx + dx + 40), int(yb + 260)), (200, 200, 220), -1)
    return Image.fromarray(foto), carta, top


@unittest.skipIf(mj is None, "falta el entorno del escáner (~/.venvs/escaner)")
class TestMontaje(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oficial = carta_sintetica()
        cls.foto, cls.carta, cls.top = foto_sintetica(cls.oficial)

    def test_ubicar_carta(self):
        esq = mj.ubicar_carta(self.foto, self.oficial)
        self.assertIsNotNone(esq)
        self.assertLess(np.abs(esq - self.carta).max(), 5)

    def test_otra_carta_no_se_ubica(self):
        self.assertIsNone(mj.ubicar_carta(self.foto, carta_sintetica(semilla=99)))

    def test_ubicar_toploader(self):
        top = mj.ubicar_toploader(self.foto, self.carta)
        self.assertLess(np.abs(top - self.top).max(), 15)

    def test_oficial_acostada_se_gira(self):
        for giro in (90, -90):  # oficial escaneada acostada, como las mitades de LEGEND
            acostada = self.oficial.rotate(giro, expand=True)
            esq = mj.ubicar_carta(self.foto, acostada)
            self.assertIsNotNone(esq)
            girada, esq2 = mj.orientar(acostada, esq)
            self.assertEqual(girada.size, self.oficial.size)  # vertical, como se ve en la foto
            self.assertLess(np.abs(esq2 - self.carta).max(), 5)

    def test_montar(self):
        res = mj.montar(self.foto, self.oficial)
        self.assertEqual(res.size, (1200, 1600))
        self.assertIsNone(mj.montar(self.foto, carta_sintetica(semilla=99)))

    def test_sin_borde_blanco(self):
        img = Image.new("RGB", (120, 160), "white")
        img.paste(Image.new("RGB", (100, 140), (200, 30, 30)), (10, 12))
        self.assertEqual(ac.sin_borde_blanco(img).size, (100, 140))

    def test_id_con_varios_guiones(self):
        self.assertRegex("30th-c-020", ac.ID_TCGDEX)


@unittest.skipIf(mj is None, "falta el entorno del escáner (~/.venvs/escaner)")
class TestDatosDeFila(unittest.TestCase):
    def test_normaliza(self):
        d = al.datos_de_fila({"Foto": "a.jpg", "ID TCGdex": "SVP-175", "Idioma": "en", "Condicion": "near mint",
                              "Acabado": "h", "Precio": "$1,050", "Cantidad": ""})
        self.assertEqual((d["id"], d["idioma"], d["condicion"], d["acabado"], d["precio"], d["stock"]),
                         ("svp-175", "Inglés", "NM", "Holo", 1050, 1))
        d = al.datos_de_fila({"ID": "sv07-023", "Idioma": "e", "Acabado": "", "Precio": ""})
        self.assertEqual((d["idioma"], d["condicion"], d["acabado"], d["precio"]), ("Español", "NM", "Normal", 0))

    def test_errores(self):
        for fila in ({"ID TCGdex": "hola", "Idioma": "en"},
                     {"ID TCGdex": "sv07-023", "Idioma": "klingon"},
                     {"ID TCGdex": "sv07-023", "Idioma": "en", "Condición": "buena"},
                     {"ID TCGdex": "sv07-023", "Idioma": "en", "Precio": "caro"}):
            with self.assertRaises(ValueError):
                al.datos_de_fila(fila)


@unittest.skipIf(mj is None, "falta el entorno del escáner (~/.venvs/escaner)")
class TestAgregarLote(unittest.TestCase):
    """El lote completo en una carpeta temporal: nunca toca el catálogo, cartas.js ni img/ reales."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        (self.tmp / "img" / "cartas").mkdir(parents=True)
        (self.tmp / "cartas.js").write_text("const CARTAS_ACTUALIZADO = \"2026-01-01\";\nconst CARTAS = [\n];\n",
                                            encoding="utf-8")
        parches = [(ac, "RAIZ", self.tmp), (ac, "CARPETA_FOTOS", self.tmp / "img" / "cartas"),
                   (cc, "RAIZ", self.tmp), (cc, "CATALOGO", self.tmp / "inventario" / "cartas.csv"),
                   (cc, "SALIDA", self.tmp / "cartas.js")]
        for modulo, nombre, valor in parches:
            p = mock.patch.object(modulo, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        self.oficial = carta_sintetica()
        self.tcgdex = carta_sintetica(semilla=5)
        cartas = {"svp-175": {"id": "svp-175", "localId": "175", "nombre": "Espeon ex", "set": "svp",
                              "expansion": "SVP Black Star Promos", "total": 225},
                  "sv07-023": {"id": "sv07-023", "localId": "023", "nombre": "Salandit", "set": "sv07",
                               "expansion": "Stellar Crown", "total": 142}}
        for objetivo, efecto in (("agregar_carta.carta_por_id", lambda i, meta: cartas.get(i)),
                                 ("reconocer.imagen_oficial", lambda i, idiomas: self.tcgdex.copy()),
                                 ("reconocer.nombre_en", lambda i, idioma: "Salandit ES")):
            p = mock.patch(objetivo, side_effect=efecto)
            p.start()
            self.addCleanup(p.stop)
        # el lote: una carta con foto y oficial propia (con borde blanco), otra sin foto
        self.lote = self.tmp / "lote"
        (self.lote / "oficiales").mkdir(parents=True)
        blanco = Image.new("RGB", (670, 920), "white")
        blanco.paste(self.oficial.convert("RGB"), (20, 20))
        blanco.save(self.lote / "oficiales" / "svp-175.png")
        foto, _, _ = foto_sintetica(self.oficial)
        foto.save(self.lote / "espeon.jpg", quality=95)
        with open(self.lote / "lote.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Foto", "ID TCGdex", "Idioma", "Condición", "Acabado", "Precio", "Cantidad"])
            w.writerow(["espeon.jpg", "svp-175", "Inglés", "NM", "Holo", "340", "1"])
            w.writerow(["", "sv07-023", "es", "NM", "Normal", "15", "2"])

    def correr(self):
        with mock.patch.object(sys, "argv", ["agregar_lote.py", str(self.lote)]), \
                contextlib.redirect_stdout(io.StringIO()):
            al.main()
        filas, _ = cc.leer_catalogo()
        return {f["ID TCGdex"]: f for f in filas}

    def test_lote(self):
        filas = self.correr()
        espeon, salandit = filas["svp-175"], filas["sv07-023"]
        self.assertEqual(espeon["Imagen"], "img/cartas/svp-175-en-nm-holo-oficial.webp")
        self.assertEqual(espeon["Fotos"], "img/cartas/svp-175-en-nm-holo.webp")  # el montaje
        self.assertEqual((espeon["Cantidad"], espeon["Precio Venta"]), ("1", "340"))
        with Image.open(self.tmp / espeon["Fotos"]) as m:
            self.assertEqual(m.size, (800, 1067))  # 1200 x 1600 reducido como las demás fotos
        with Image.open(self.tmp / espeon["Imagen"]) as o:
            self.assertEqual(o.getpixel((0, 0))[3], 0)  # sin borde blanco y esquinas transparentes
        self.assertEqual(salandit["Carta"], "Salandit ES")
        self.assertEqual(salandit["Imagen"], "img/cartas/sv07-023-es-nm-normal-oficial.webp")
        self.assertEqual((salandit["Fotos"], salandit["Cantidad"]), ("", "2"))
        # la oficial propia queda en la biblioteca para otros lotes
        self.assertTrue((self.tmp / "reference" / "singles_oficiales" / "svp-175.png").is_file())
        self.assertTrue((self.lote / al.REVISION).is_file())
        self.assertIn("Espeon ex", (self.tmp / "cartas.js").read_text(encoding="utf-8"))

    def test_repetir_suma_y_cambia_la_foto(self):
        self.correr()
        filas = self.correr()
        espeon = filas["svp-175"]
        self.assertEqual(espeon["Cantidad"], "2")
        self.assertEqual(filas["sv07-023"]["Cantidad"], "4")
        # foto nueva con otro nombre (para la caché) y la anterior borrada
        self.assertEqual(espeon["Fotos"], "img/cartas/svp-175-en-nm-holo-2.webp")
        self.assertFalse((self.tmp / "img" / "cartas" / "svp-175-en-nm-holo.webp").exists())
        vivas = {p.name for p in (self.tmp / "img" / "cartas").iterdir()}
        usadas = {Path(x.strip()).name for f in filas.values() for x in [f["Imagen"], *f["Fotos"].split("|")] if x.strip()}
        self.assertEqual(vivas, usadas)  # no quedan fotos huérfanas


if __name__ == "__main__":
    unittest.main()
