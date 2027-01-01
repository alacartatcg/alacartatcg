"""Revisa los datos que edita el dueño (productos.js, cartas.js) y los archivos fijos del sitio."""
import re
import unicodedata
import unittest
import warnings
import xml.etree.ElementTree as ET

from tests.ayuda import RAIZ, leer_cartas_js, leer_productos, requiere_node

FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CONDICIONES = {"NM", "LP", "MP", "HP", "DMG"}
ACABADOS = {"Normal", "Holo", "Reverse"}
IDIOMAS = {"Español", "Inglés", "Japonés"}
DOMINIO = "https://alacartatcg.com/"


def slug(t):
    """Igual que slug() de index.html: el enlace #carta-… y la clave del carrito."""
    t = unicodedata.normalize("NFD", str(t or ""))
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def es_entero(x):
    return isinstance(x, int) and not isinstance(x, bool)


def es_numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


@requiere_node
class TestProductos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        datos = leer_productos()
        cls.config, cls.productos = datos["CONFIG"], datos["PRODUCTOS"]

    def test_config(self):
        c = self.config
        for campo in ("tienda", "eslogan", "whatsapp", "moneda"):
            self.assertTrue(c.get(campo), f"CONFIG.{campo} está vacío")
        self.assertRegex(c["whatsapp"], r"^52\d{10,11}$", "WhatsApp: 52 + número, solo dígitos")
        self.assertEqual(c["moneda"], "MXN")
        self.assertRegex(c.get("actualizado", ""), FECHA)
        self.assertIsInstance(c.get("ordenSets", []), list)
        # Usuario de Instagram sin @ ni URL (la página arma el enlace)
        self.assertRegex(c.get("instagram", ""), r"^[A-Za-z0-9._]*$")

    def test_hay_productos(self):
        self.assertTrue(self.productos, "PRODUCTOS está vacío")

    def test_campos_de_cada_producto(self):
        for i, p in enumerate(self.productos, 1):
            with self.subTest(f"No. {i:03d} {p.get('nombre')}"):
                self.assertTrue(str(p.get("nombre", "")).strip(), "sin nombre")
                self.assertIsInstance(p.get("detalle", ""), str)
                self.assertTrue(p.get("categoria"), "sin categoría")
                self.assertTrue(es_numero(p.get("precio")) and p["precio"] >= 0, "precio inválido")
                self.assertTrue(es_entero(p.get("stock")) and p["stock"] >= 0, "stock debe ser entero >= 0")
                self.assertIsInstance(p.get("nuevo", False), bool)
                self.assertIsInstance(p.get("imagen", ""), str)
                self.assertIsInstance(p.get("contenido", []), list)
                self.assertIsInstance(p.get("fotos", []), list)

    def test_sin_repetidos(self):
        # El carrito usa nombre|detalle como clave: dos iguales se mezclarían en el pedido
        claves = [p["nombre"] + "|" + (p.get("detalle") or "") for p in self.productos]
        repetidos = {k for k in claves if claves.count(k) > 1}
        self.assertFalse(repetidos, f"Productos repetidos: {repetidos}")

    def test_imagenes_existen(self):
        for p in self.productos:
            for ruta in [p.get("imagen")] + list(p.get("fotos") or []):
                if ruta:
                    with self.subTest(ruta):
                        self.assertTrue((RAIZ / ruta).is_file(), f"No existe {ruta} ({p['nombre']})")

    def test_expansiones_en_orden_sets(self):
        orden = self.config.get("ordenSets") or []
        faltan = {p["detalle"] for p in self.productos if p.get("detalle") and p["detalle"] not in orden}
        self.assertFalse(faltan, f"Agrega estas expansiones a CONFIG.ordenSets: {sorted(faltan)}")

    def test_pendientes(self):
        # Solo avisa: textos de ejemplo que falta reemplazar
        marcadores = [p["nombre"] for p in self.productos if re.search(r"aquí\.?\s*$", p.get("descripcion") or "", re.I)]
        if marcadores:
            warnings.warn(f"{len(marcadores)} producto(s) con descripción de ejemplo (…aquí.)")


@requiere_node
class TestCartas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        datos = leer_cartas_js()
        cls.cartas, cls.fecha = datos["CARTAS"], datos["CARTAS_ACTUALIZADO"]

    def test_fecha(self):
        self.assertRegex(self.fecha or "", FECHA)

    def test_campos_de_cada_carta(self):
        for c in self.cartas:
            with self.subTest(f"{c.get('nombre')} {c.get('numero')}"):
                self.assertTrue(c.get("nombre"))
                self.assertTrue(c.get("expansion"))
                self.assertIn(c.get("condicion"), CONDICIONES)
                self.assertIn(c.get("acabado"), ACABADOS)
                self.assertIn(c.get("idioma"), IDIOMAS)
                self.assertTrue(es_numero(c.get("precio")) and c["precio"] >= 0)
                self.assertTrue(es_entero(c.get("stock")) and c["stock"] >= 0)
                self.assertIsInstance(c.get("fotos", []), list)
                self.assertIsInstance(c.get("nuevo", False), bool)

    def test_sin_repetidas(self):
        ids = [slug(" ".join(str(c.get(k, "")) for k in ("expansion", "numero", "idioma", "condicion", "acabado")))
               for c in self.cartas]
        repetidas = {k for k in ids if ids.count(k) > 1}
        self.assertFalse(repetidas, f"Cartas repetidas (misma expansión, número, idioma, condición y acabado): {repetidas}")

    def test_imagenes_existen(self):
        for c in self.cartas:
            for ruta in [c.get("imagen")] + list(c.get("fotos") or []):
                if ruta:
                    with self.subTest(ruta):
                        self.assertTrue((RAIZ / ruta).is_file(), f"No existe {ruta} ({c['nombre']})")

    def test_pendientes(self):
        if any(c.get("expansion") == "Ejemplo" for c in self.cartas):
            warnings.warn("cartas.js todavía tiene cartas de ejemplo")


class TestArchivosFijos(unittest.TestCase):
    def test_sitemap(self):
        raiz = ET.parse(RAIZ / "sitemap.xml").getroot()
        locs = [e.text for e in raiz.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(locs, [DOMINIO])

    def test_robots(self):
        texto = (RAIZ / "robots.txt").read_text(encoding="utf-8")
        self.assertIn(f"Sitemap: {DOMINIO}sitemap.xml", texto)
        # admin.html y qr.html tienen noindex: Google necesita poder leerlas para respetarlo
        self.assertNotRegex(texto, r"(?im)^disallow:\s*/\S")

    def test_cname(self):
        self.assertEqual((RAIZ / "CNAME").read_text().strip(), "alacartatcg.com")

    def test_noindex(self):
        for pagina in ("admin.html", "qr.html"):
            self.assertIn('name="robots" content="noindex"', (RAIZ / pagina).read_text(encoding="utf-8"), pagina)
        self.assertNotIn("noindex", (RAIZ / "index.html").read_text(encoding="utf-8"))

    def test_urls_del_dominio(self):
        html = (RAIZ / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'<link rel="canonical" href="{DOMINIO}">', html)
        self.assertIn(f'<meta property="og:url" content="{DOMINIO}">', html)
        self.assertNotIn("TU-USUARIO", html)

    def test_qr_sin_cdn(self):
        self.assertTrue((RAIZ / "qrcode.js").is_file())
        self.assertIn('src="qrcode.js"', (RAIZ / "qr.html").read_text(encoding="utf-8"))

    def test_archivos_locales_existen(self):
        # Todo src/href local de las páginas apunta a un archivo que existe
        for pagina in ("index.html", "admin.html", "qr.html"):
            html = (RAIZ / pagina).read_text(encoding="utf-8")
            for ruta in re.findall(r'(?:src|href)="([^"#:?]+\.(?:js|css|png|webp|jpg|ico|svg))"', html):
                with self.subTest(f"{pagina}: {ruta}"):
                    self.assertTrue((RAIZ / ruta).is_file(), ruta)


if __name__ == "__main__":
    unittest.main()
