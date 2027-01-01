"""index.html en un navegador de verdad (Playwright + Chromium).

    ~/.venvs/playwright/bin/python -m unittest tests.test_sitio -v

Casi todos los tests cambian productos.js y cartas.js por datos de prueba (así no dependen
del stock de hoy); los de "humo" usan los datos reales.
"""
import json
import unittest
from urllib.parse import parse_qs, urlparse

from tests.ayuda import HAY_PLAYWRIGHT, Servidor, js_datos, requiere_playwright

if HAY_PLAYWRIGHT:
    from playwright.sync_api import sync_playwright

CONFIG = {
    "tienda": "Tienda de prueba", "eslogan": "Eslogan de prueba", "whatsapp": "5210000000000",
    "moneda": "MXN", "ordenSets": ["Set A", "Set B"], "notaEntrega": "Envíos de prueba", "actualizado": "2026-01-01",
    "instagram": "@tienda.prueba",
}
IMG = "img/aura-seeker-booster-box.webp"
PRODUCTOS = [
    {"nombre": "Elite Trainer Box", "detalle": "Set B", "categoria": "Elite Trainer Box", "precio": 1000, "stock": 2,
     "imagen": IMG, "nuevo": False, "descripcion": "Caja de entrenador.", "contenido": [], "fotos": []},
    {"nombre": "Booster Bundle", "detalle": "Set A", "categoria": "Booster Bundle", "precio": 500, "stock": 0,
     "imagen": "", "nuevo": False, "descripcion": "", "contenido": [], "fotos": []},
    {"nombre": "Booster Box", "detalle": "Set A", "categoria": "Booster Box", "precio": 2000, "stock": 1,
     "imagen": IMG, "nuevo": True, "descripcion": "Descripción del producto aquí.", "contenido": ["36 sobres"], "fotos": []},
    {"nombre": "Mini Tin Pikachu", "detalle": "Set B", "categoria": "Mini Tins", "precio": 300, "stock": 5,
     "imagen": "", "nuevo": False, "descripcion": "", "contenido": [], "fotos": []},
]
OFICIAL = "img/cartas/me02-5-113-en-nm-holo-oficial.webp"


def carta(nombre, expansion, numero, idioma, condicion, acabado, precio, stock, **extra):
    return {"nombre": nombre, "expansion": expansion, "numero": numero, "idioma": idioma, "condicion": condicion,
            "acabado": acabado, "precio": precio, "stock": stock, "imagen": OFICIAL, "fotos": [], "nota": "",
            "nuevo": False, **extra}


CARTAS = [
    carta("Pikachu", "Chaos Rising", "057/165", "Español", "NM", "Normal", 50, 1),
    carta("Charizard ex", "Chaos Rising", "006/165", "Inglés", "LP", "Reverse", 1200, 3,
          fotos=[IMG], nota="Marca ligera en la esquina"),
    carta("Mewtwo", "Delta Reign", "100/180", "Español", "NM", "Holo", 0, 1),  # sin precio: no se publica
    carta("Bulbasaur", "Delta Reign", "001/180", "Español", "MP", "Normal", 20, 0),
]
CLAVE_CHARIZARD = "chaos-rising-006-165-ingles-lp-reverse"


@requiere_playwright
class Base(unittest.TestCase):
    ancho = 1100

    @classmethod
    def setUpClass(cls):
        cls.servidor = Servidor().__enter__()
        cls.pw = sync_playwright().start()
        cls.navegador = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.navegador.close()
        cls.pw.stop()
        cls.servidor.__exit__()

    def setUp(self):
        self.contexto = self.navegador.new_context(viewport={"width": self.ancho, "height": 900}, locale="es-MX")
        self.contexto.set_default_timeout(5000)
        self.addCleanup(self.contexto.close)
        self.page = self.contexto.new_page()
        self.errores = []
        self.page.on("pageerror", lambda e: self.errores.append(str(e)))
        self.page.on("console", lambda m: m.type == "error" and self.errores.append(m.text))

    def datos(self, productos=PRODUCTOS, cartas=CARTAS, config=CONFIG):
        """Reemplaza productos.js y cartas.js por datos de prueba."""
        for archivo, cuerpo in (("productos.js", js_datos(CONFIG=config, PRODUCTOS=productos)),
                                ("cartas.js", js_datos(CARTAS_ACTUALIZADO="2026-01-01", CARTAS=cartas))):
            self.page.route(f"**/{archivo}", self._responder(cuerpo))

    @staticmethod
    def _responder(cuerpo):
        return lambda route: route.fulfill(body=cuerpo, content_type="text/javascript")

    def abrir(self, hash_=""):
        self.page.goto(self.servidor.url + hash_)
        self.page.wait_for_selector("#grid .card, #grid .vacio", timeout=5000)

    def numeros(self):
        return self.page.locator("#grid .card .num").all_text_contents()

    def nombres(self):
        return self.page.locator("#grid .card h3").all_text_contents()

    def ficha(self, nombre):
        return self.page.locator("#grid .card", has=self.page.locator("h3", has_text=nombre))

    def tearDown(self):
        self.assertEqual(self.errores, [], "errores en la consola del navegador")


class TestHumo(Base):
    """Con los datos reales: la página carga sin errores y sin imágenes rotas."""

    def revisar(self):
        self.abrir()
        self.assertGreater(self.page.locator("#grid .card").count(), 0)
        imagenes = set()
        for vista in ("sellado", "cartas"):
            if vista == "cartas":
                if self.page.locator("#pestanas").is_hidden():
                    break
                self.page.click("#tab-cartas")
            imagenes |= set(self.page.eval_on_selector_all("#grid img", "els => els.map(e => e.getAttribute('src'))"))
        for src in sorted(imagenes):
            with self.subTest(src):
                self.assertEqual(self.page.request.get(self.servidor.url + src).status, 200)
        # En móvil no debe haber scroll horizontal
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"),
                             self.page.evaluate("window.innerWidth"))

    def test_escritorio(self):
        self.revisar()

    def test_movil(self):
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.revisar()


class TestCatalogo(Base):
    def setUp(self):
        super().setUp()
        self.datos()
        self.abrir()

    def test_textos_generales(self):
        self.assertEqual(self.page.text_content("#titulo").strip(), "Tienda de prueba")
        self.assertEqual(self.page.text_content("#nota").strip(), "Envíos de prueba")
        # El dueño pidió quitar "Precios actualizados el…" (2026-12-21)
        self.assertNotIn("Precios actualizados", self.page.inner_text("body"))

    def test_orden_destacados_y_agotados_al_final(self):
        # Primero los nuevos, luego el orden de productos.js; los agotados siempre al final
        self.assertEqual(self.numeros(), ["No. 003", "No. 001", "No. 004", "No. 002"])

    def test_orden_por_precio(self):
        self.page.select_option("#orden", "precio-asc")
        self.assertEqual(self.numeros(), ["No. 004", "No. 001", "No. 003", "No. 002"])
        self.page.select_option("#orden", "precio-desc")
        self.assertEqual(self.numeros(), ["No. 003", "No. 001", "No. 004", "No. 002"])

    def test_stock(self):
        self.assertEqual(self.ficha("Elite Trainer Box").locator(".stock").text_content().strip(), "Disponible")
        self.assertEqual(self.ficha("Booster Box").locator(".stock").text_content().strip(), "Última pieza")
        agotado = self.ficha("Booster Bundle")
        self.assertEqual(agotado.locator(".stock").text_content().strip(), "Agotado")
        self.assertEqual(agotado.locator("button[data-act=mas]").count(), 0)

    def test_filtros(self):
        self.page.click("#filtros button:text-is('Mini Tins')")
        self.assertEqual(self.nombres(), ["Mini Tin Pikachu"])
        self.page.click("#filtros button:text-is('Todos')")
        self.page.fill("#buscar", "box")
        self.assertEqual(sorted(self.nombres()), ["Booster Box", "Elite Trainer Box"])
        self.page.fill("#buscar", "")
        self.page.check("#disponibles")
        self.assertNotIn("Booster Bundle", self.nombres())
        self.assertEqual(len(self.nombres()), 3)

    def test_lista_de_colecciones_en_orden(self):
        opciones = self.page.locator("#f-set option").all_text_contents()
        self.assertEqual(opciones, ["Todas", "Set A", "Set B"])
        self.page.select_option("#f-set", "Set B")
        self.assertEqual(sorted(self.nombres()), ["Elite Trainer Box", "Mini Tin Pikachu"])

    def test_cartas(self):
        self.page.click("#tab-cartas")
        nombres = self.nombres()
        self.assertNotIn("Mewtwo", nombres)  # precio 0: no se publica
        self.assertEqual(nombres[-1], "Bulbasaur")  # agotada al final
        charizard = self.ficha("Charizard ex")
        self.assertEqual(charizard.locator(".stock").text_content().strip(), "3 piezas")
        self.assertEqual(self.ficha("Pikachu").locator(".stock").text_content().strip(), "Disponible")
        self.assertEqual(charizard.locator(".num").text_content().strip(), "006/165")
        self.assertEqual(charizard.locator(".chip").all_text_contents(), ["LP", "Inglés", "Reverse"])
        self.assertEqual(self.ficha("Pikachu").locator(".chip").all_text_contents(), ["NM", "Español"])  # sin "Normal"
        self.page.select_option("#orden", "numero")
        self.assertEqual(self.nombres(), ["Charizard ex", "Pikachu", "Bulbasaur"])
        self.page.select_option("#f-idioma", "Inglés")
        self.assertEqual(self.nombres(), ["Charizard ex"])
        self.assertIn("#cartas", self.page.url)

    def test_listas_de_cartas_con_un_valor_se_ocultan(self):
        self.page.click("#tab-cartas")
        self.assertTrue(self.page.locator("#caja-condicion").is_visible())
        self.assertTrue(self.page.locator("#caja-acabado").is_visible())
        # Ningún filtro de cartas en producto sellado
        self.page.click("#tab-sellado")
        self.assertTrue(self.page.locator("#filtros-carta").is_hidden())

    def test_instagram(self):
        url = "https://www.instagram.com/tienda.prueba/"  # el @ de CONFIG se quita
        for sel in ("#instagram", "#pie-instagram a"):
            enlace = self.page.locator(sel)
            self.assertTrue(enlace.is_visible(), sel)
            self.assertEqual(enlace.get_attribute("href"), url)
            self.assertEqual(enlace.get_attribute("target"), "_blank")
            self.assertIn("@tienda.prueba", enlace.text_content())
            glifo = enlace.locator("svg.glifo-ig").bounding_box()
            self.assertGreaterEqual(min(glifo["width"], glifo["height"]), 29, "Meta pide mínimo 29 px")


class TestPestanas(Base):
    def test_sin_instagram_no_hay_enlace(self):
        self.datos(config={**CONFIG, "instagram": ""})
        self.abrir()
        self.assertTrue(self.page.locator("#redes").is_hidden())
        self.assertTrue(self.page.locator("#pie-instagram").is_hidden())
        datos = json.loads(self.page.evaluate(
            "document.querySelector('script[type=\"application/ld+json\"]').textContent"))
        self.assertNotIn("sameAs", datos["@graph"][0])

    def test_sin_cartas_no_hay_pestanas(self):
        self.datos(cartas=[carta("Mewtwo", "X", "1", "Español", "NM", "Normal", 0, 1)])
        self.abrir()
        self.assertTrue(self.page.locator("#pestanas").is_hidden())

    def test_enlace_cartas(self):
        self.datos()
        self.abrir("#cartas")
        self.assertEqual(self.page.get_attribute("#tab-cartas", "aria-selected"), "true")
        self.assertIn("Pikachu", self.nombres())


class TestPedido(Base):
    def setUp(self):
        super().setUp()
        self.datos()

    def carrito(self):
        return json.loads(self.page.evaluate("localStorage.getItem('tcg-carrito')") or "{}")

    def test_agregar_hasta_el_tope_y_quitar(self):
        self.abrir()
        etb = self.ficha("Elite Trainer Box")
        etb.locator("button[data-act=mas]").click()
        self.assertEqual(etb.locator(".n").text_content().strip(), "1")
        self.assertTrue(self.page.locator("#barra").is_visible())
        etb.locator("button[data-act=mas]").click()
        self.assertIn("máximo disponible", etb.locator(".en-pedido").text_content().strip())
        self.assertTrue(etb.locator("button[data-act=mas]").is_disabled())
        self.assertEqual(self.carrito(), {"Elite Trainer Box|Set B": 2})
        etb.locator("button[data-act=menos]").click()
        etb.locator("button[data-act=menos]").click()
        self.assertEqual(self.carrito(), {})
        self.assertTrue(self.page.locator("#barra").is_hidden())

    def test_se_conserva_al_recargar(self):
        self.abrir()
        self.ficha("Mini Tin Pikachu").locator("button[data-act=mas]").click()
        self.page.reload()
        self.page.wait_for_selector("#grid .card")
        self.assertEqual(self.ficha("Mini Tin Pikachu").locator(".n").text_content().strip(), "1")

    def test_limpia_pedido_viejo(self):
        self.page.add_init_script("""localStorage.setItem('tcg-carrito', JSON.stringify(
            {"Ya no existe|X": 1, "Elite Trainer Box|Set B": 9, "Booster Bundle|Set A": 1}))""")
        self.abrir()
        # El que ya no existe se quita, el de 9 baja al stock (2) y el agotado se quita
        self.assertEqual(self.carrito(), {"Elite Trainer Box|Set B": 2})

    def test_mensaje_de_whatsapp(self):
        self.abrir()
        etb = self.ficha("Elite Trainer Box")
        etb.locator("button[data-act=mas]").click()
        etb.locator("button[data-act=mas]").click()
        self.page.click("#tab-cartas")
        self.ficha("Charizard ex").locator("button[data-act=mas]").click()
        self.assertIn("carta|" + CLAVE_CHARIZARD, self.carrito())

        self.page.click("#ver-pedido")
        self.assertEqual(self.page.locator("#pedido-lista li").count(), 2)
        self.assertEqual(self.page.text_content("#pedido-total").strip(), "$3,200 MXN")
        enlace = urlparse(self.page.get_attribute("#enviar", "href"))
        self.assertEqual((enlace.netloc, enlace.path), ("wa.me", "/5210000000000"))
        mensaje = parse_qs(enlace.query)["text"][0]
        self.assertEqual(mensaje.splitlines(), [
            "Hola, quiero hacer este pedido:",
            "• 2 x Elite Trainer Box – Set B ($1,000 c/u) = $2,000",
            "• 1 x Charizard ex 006/165 (Chaos Rising) · LP · Inglés · Reverse ($1,200)",
            "Subtotal: $3,200 MXN",
            "Envío: por cotizar",
            "¿Siguen disponibles?",
        ])

    def test_quitar_desde_el_panel(self):
        self.abrir()
        self.ficha("Mini Tin Pikachu").locator("button[data-act=mas]").click()
        self.page.click("#ver-pedido")
        self.page.click("#pedido-lista button[data-act=quitar]")
        self.assertEqual(self.carrito(), {})
        self.assertIn("vacío", self.page.text_content("#pedido-lista").strip())


class TestDetalle(Base):
    def setUp(self):
        super().setUp()
        self.datos()

    def abierto(self):
        return self.page.evaluate("document.getElementById('detalle').open")

    def esperar(self, abierto):
        self.page.wait_for_function(("" if abierto else "!") + "document.getElementById('detalle').open")

    def test_abrir_desde_la_ficha_y_cerrar_con_atras(self):
        self.abrir()
        self.ficha("Booster Box").locator(".foto").click()
        self.esperar(True)
        self.assertTrue(self.page.url.endswith("#no-003"))
        self.assertEqual(self.page.text_content("#detalle-titulo").strip(), "Booster Box")
        self.assertIn("36 sobres", self.page.text_content("#detalle .incluye").strip())
        self.page.go_back()
        self.esperar(False)
        self.assertNotIn("#no-003", self.page.url)

    def test_botones_de_la_ficha_no_abren_el_detalle(self):
        self.abrir()
        self.ficha("Elite Trainer Box").locator("button[data-act=mas]").click()
        self.page.wait_for_timeout(200)
        self.assertFalse(self.abierto())
        self.assertNotIn("#", self.page.url)

    def test_enlace_directo_y_esc(self):
        self.abrir("#no-001")
        self.assertTrue(self.abierto())
        self.assertEqual(self.page.text_content("#detalle-titulo").strip(), "Elite Trainer Box")
        self.page.keyboard.press("Escape")
        self.esperar(False)
        self.page.wait_for_function("!location.hash")

    def test_agregar_desde_el_detalle(self):
        self.abrir("#no-004")
        self.page.click("#detalle button[data-act=mas]")
        self.assertEqual(self.page.text_content("#detalle .n").strip(), "1")
        self.page.keyboard.press("Escape")
        self.esperar(False)
        self.assertEqual(self.ficha("Mini Tin Pikachu").locator(".n").text_content().strip(), "1")

    def test_carta_con_foto_real(self):
        self.abrir("#carta-" + CLAVE_CHARIZARD)
        self.assertTrue(self.abierto())
        self.assertEqual(self.page.get_attribute("#tab-cartas", "aria-selected"), "true")
        self.assertEqual(self.page.locator("#detalle .miniaturas span").all_text_contents(), ["Oficial", "Foto real"])
        self.assertTrue(self.page.locator("#detalle .aviso-foto").is_visible())
        self.assertIn("Marca ligera", self.page.text_content("#detalle .descripcion").strip())
        self.assertIn("LP: poco uso", self.page.text_content("#detalle .explica-condicion").strip())
        self.page.click("#detalle .miniaturas button >> nth=1")
        self.assertEqual(self.page.get_attribute("#foto-grande img", "src"), IMG)

    def test_carta_sin_foto_real(self):
        self.abrir("#carta-chaos-rising-057-165-espanol-nm-normal")
        self.assertEqual(self.page.text_content("#detalle-titulo").strip(), "Pikachu")
        self.assertEqual(self.page.locator("#detalle .miniaturas").count(), 0)
        self.assertEqual(self.page.locator("#detalle .aviso-foto").count(), 0)


class TestDatosParaGoogle(Base):
    def test_json_ld(self):
        self.datos()
        self.abrir()
        datos = json.loads(self.page.evaluate(
            "document.querySelector('script[type=\"application/ld+json\"]').textContent"))
        tienda, lista = datos["@graph"]
        self.assertEqual(tienda["@type"], "Store")
        self.assertEqual(tienda["telephone"], "+5210000000000")
        self.assertEqual(tienda["sameAs"], ["https://www.instagram.com/tienda.prueba/"])
        productos = [e["item"] for e in lista["itemListElement"]]
        self.assertEqual(len(productos), 4 + 3)  # Mewtwo (sin precio) no va
        por_nombre = {p["name"]: p for p in productos}
        self.assertNotIn("aquí", por_nombre["Booster Box – Set A"]["description"])
        self.assertEqual(por_nombre["Booster Bundle – Set A"]["offers"]["availability"], "https://schema.org/OutOfStock")
        for p in productos:
            es_carta = p["category"] == "Cartas sueltas"
            self.assertEqual("itemCondition" in p["offers"], not es_carta, p["name"])
            self.assertEqual(p["offers"]["priceCurrency"], "MXN")


class TestMovil(TestCatalogo):
    """Las mismas pruebas del catálogo en un celular (390 px)."""
    ancho = 390


if __name__ == "__main__":
    unittest.main()
