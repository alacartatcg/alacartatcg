"""admin.html: el panel genera un productos.js correcto (Playwright + node).

    ~/.venvs/playwright/bin/python -m unittest tests.test_admin -v
"""
import json
import unittest

from tests.ayuda import HAY_PLAYWRIGHT, Servidor, evaluar_js, leer_productos, requiere_node, requiere_playwright

if HAY_PLAYWRIGHT:
    from playwright.sync_api import sync_playwright


@requiere_playwright
@requiere_node
class TestAdmin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = Servidor().__enter__()
        cls.pw = sync_playwright().start()
        cls.navegador = cls.pw.chromium.launch()
        cls.real = leer_productos()

    @classmethod
    def tearDownClass(cls):
        cls.navegador.close()
        cls.pw.stop()
        cls.servidor.__exit__()

    def setUp(self):
        self.contexto = self.navegador.new_context()
        self.contexto.set_default_timeout(5000)
        self.addCleanup(self.contexto.close)
        self.page = self.contexto.new_page()
        self.errores = []
        self.page.on("pageerror", lambda e: self.errores.append(str(e)))
        self.page.goto(self.servidor.url + "admin.html")
        self.page.wait_for_selector("#lista .item, #lista > *")

    def tearDown(self):
        self.assertEqual(self.errores, [], "errores en la consola del navegador")

    def generado(self):
        return evaluar_js(self.page.evaluate("generarArchivo()"), ["CONFIG", "PRODUCTOS"])

    def test_sin_cambios_genera_lo_mismo(self):
        datos = self.generado()
        # Todos los campos de CONFIG (incluido ordenSets) y de cada producto se conservan
        self.assertEqual(datos["CONFIG"], self.real["CONFIG"])
        self.assertEqual(datos["PRODUCTOS"], self.real["PRODUCTOS"])

    def test_editar_stock(self):
        self.page.click("#lista [data-a=mas] >> nth=0")
        datos = self.generado()
        self.assertEqual(datos["PRODUCTOS"][0]["stock"], self.real["PRODUCTOS"][0]["stock"] + 1)
        self.assertEqual(datos["PRODUCTOS"][1:], self.real["PRODUCTOS"][1:])
        self.assertIn("cambios", self.page.get_attribute("#estado", "class"))

    def test_editar_config(self):
        self.page.fill("#c-eslogan", "Eslogan nuevo")
        self.assertEqual(self.generado()["CONFIG"]["eslogan"], "Eslogan nuevo")
        self.assertEqual(self.generado()["CONFIG"]["ordenSets"], self.real["CONFIG"]["ordenSets"])

    def test_borrador_sobrevive_a_recargar(self):
        self.page.fill("#c-eslogan", "Borrador de prueba")
        borrador = json.loads(self.page.evaluate("localStorage.getItem('tcg-admin-borrador')"))
        self.assertEqual(borrador["datos"]["config"]["eslogan"], "Borrador de prueba")
        self.page.reload()
        self.page.wait_for_selector("#avisoBorrador", state="visible")
        self.assertEqual(self.page.input_value("#c-eslogan"), "Borrador de prueba")


if __name__ == "__main__":
    unittest.main()
