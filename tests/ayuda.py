"""Utilidades compartidas por los tests."""
import functools
import http.server
import json
import shutil
import socketserver
import subprocess
import sys
import threading
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(__file__).resolve().parent / "datos"
sys.path.insert(0, str(RAIZ / "scripts"))

NODE = shutil.which("node")
requiere_node = unittest.skipUnless(NODE, "falta node")

try:
    import playwright.sync_api  # noqa: F401
    HAY_PLAYWRIGHT = True
except ImportError:
    HAY_PLAYWRIGHT = False
requiere_playwright = unittest.skipUnless(HAY_PLAYWRIGHT, "falta Playwright (usa ~/.venvs/playwright/bin/python)")


def evaluar_js(texto, nombres):
    """Evalúa un archivo de datos (productos.js / cartas.js) con node y regresa sus constantes."""
    cuerpo = texto + "\n;return {" + ", ".join(
        f"{n}: typeof {n} === 'undefined' ? undefined : {n}" for n in nombres) + "};"
    programa = ("const fs = require('fs');"
                "const src = fs.readFileSync(0, 'utf8');"
                f"const r = new Function(src)();"
                "process.stdout.write(JSON.stringify(r));")
    res = subprocess.run([NODE, "-e", programa], input=cuerpo, capture_output=True, text=True)
    if res.returncode:
        raise AssertionError("JavaScript inválido:\n" + res.stderr)
    return json.loads(res.stdout)


def leer_productos(ruta=RAIZ / "productos.js"):
    return evaluar_js(Path(ruta).read_text(encoding="utf-8"), ["CONFIG", "PRODUCTOS"])


def leer_cartas_js(ruta=RAIZ / "cartas.js"):
    return evaluar_js(Path(ruta).read_text(encoding="utf-8"), ["CARTAS", "CARTAS_ACTUALIZADO"])


def js_datos(**constantes):
    """Texto de un archivo de datos de prueba: const NOMBRE = <json>;"""
    return "\n".join(f"const {k} = {json.dumps(v, ensure_ascii=False)};" for k, v in constantes.items())


class _Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Servidor:
    """Sirve la carpeta del repo en un puerto libre mientras dura el `with`."""

    def __enter__(self):
        manejador = functools.partial(_Silencioso, directory=str(RAIZ))
        socketserver.TCPServer.allow_reuse_address = True
        self.httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), manejador)
        self.httpd.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.httpd.shutdown()
        self.httpd.server_close()
