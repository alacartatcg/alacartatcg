#!/usr/bin/env python3
"""Regenera scripts/montaje/fondo.webp desde fondo.html (solo si cambias el diseño del fondo).

Uso (necesita Playwright y Pillow):
    ~/.venvs/playwright/bin/python scripts/montaje/generar_fondo.py
El logo grande (logo2-grande.webp) es un recorte de reference/originales/logo/logo2.jpeg.
"""
import io
from pathlib import Path

from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent

with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page(viewport={"width": 1200, "height": 1600})
    pagina.goto((AQUI / "fondo.html").as_uri())
    pagina.wait_for_timeout(300)
    png = pagina.screenshot()
    navegador.close()
try:
    from PIL import Image
    Image.open(io.BytesIO(png)).convert("RGB").save(AQUI / "fondo.webp", quality=92)
except ImportError:  # ~/.venvs/playwright no trae Pillow: se guarda PNG y se avisa
    (AQUI / "fondo.png").write_bytes(png)
    print("Guardé fondo.png; conviértelo a fondo.webp con ~/.venvs/escaner/bin/python.")
print("Listo.")
