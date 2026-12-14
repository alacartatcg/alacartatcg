#!/usr/bin/env python3
"""Convierte el inventario (CSV exportado de Google Sheets) en productos.js.

Uso:
    python3 scripts/csv_a_productos.py ruta/al/inventario.csv

- Conserva intacto el bloque CONFIG de productos.js (solo reescribe PRODUCTOS).
- Junta filas repetidas (mismo producto, expansión y precio) sumando la cantidad.
- Ignora filas vacías, de totales o sin precio.
- No publica costo, proveedor, ganancia ni ubicación.

Columnas que usa:  Producto, Expansión, Cantidad, Precio Venta
Columnas opcionales que puedes agregar a tu hoja:
    Imagen  -> ruta de la foto, p. ej. img/etb-pitch-black.jpg
    Nuevo   -> "si" / "x" / "1" para mostrar la etiqueta "¡Nuevo!"
    Filtro  -> categoría del filtro de la tienda (si no, se deduce del nombre)
"""
import csv
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "productos.js"
MARCA = "const PRODUCTOS = ["

# (patrón en el nombre, categoría del filtro). El primero que coincida gana.
REGLAS_CATEGORIA = [
    (r"\b(etb|elite trainer)\b.*\bmicas?\b|\bmicas?\b|\bsleeves?\b|\bbinder\b(?!\s+collection)", "Accesorios"),
    (r"\b(etb|elite trainer)\b", "Elite Trainer Box"),
    (r"booster bundle", "Booster Bundle"),
    (r"booster box|display", "Booster Box"),
    (r"blister", "Blisters"),
    (r"mini tin", "Mini Tins"),
]
CATEGORIA_DEFECTO = "Colecciones"


def numero(texto):
    limpio = re.sub(r"[^\d.\-]", "", (texto or "").replace(",", ""))
    try:
        return float(limpio)
    except ValueError:
        return None


def entero_si_se_puede(x):
    return int(x) if x == int(x) else x


def normalizar_nombre(nombre):
    nombre = nombre.strip()
    nombre = re.sub(r"^ETB\b", "Elite Trainer Box", nombre)
    nombre = re.sub(r"\bEx\b", "ex", nombre)
    return nombre


def categoria_de(nombre, original):
    for patron, cat in REGLAS_CATEGORIA:
        if re.search(patron, original, re.I):
            return cat
    return CATEGORIA_DEFECTO


def verdadero(texto):
    return (texto or "").strip().lower() in {"si", "sí", "x", "1", "true", "yes", "verdadero"}


def leer_filas(ruta):
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        for fila in csv.DictReader(f):
            yield {(k or "").strip(): (v or "").strip() for k, v in fila.items()}


def construir(ruta_csv):
    grupos = {}  # (nombre, expansion, precio) -> dict
    for fila in leer_filas(ruta_csv):
        original = fila.get("Producto", "")
        precio = numero(fila.get("Precio Venta"))
        if not original or precio is None or precio <= 0:
            continue
        nombre = normalizar_nombre(original)
        expansion = fila.get("Expansión", "")
        cantidad = numero(fila.get("Cantidad")) or 0
        clave = (nombre, expansion, precio)
        if clave not in grupos:
            grupos[clave] = {
                "nombre": nombre,
                "detalle": expansion,
                "categoria": fila.get("Filtro") or categoria_de(nombre, original),
                "precio": entero_si_se_puede(precio),
                "stock": 0,
                "imagen": fila.get("Imagen", ""),
                "nuevo": verdadero(fila.get("Nuevo")),
            }
        g = grupos[clave]
        g["stock"] += int(cantidad)
        g["imagen"] = g["imagen"] or fila.get("Imagen", "")
        g["nuevo"] = g["nuevo"] or verdadero(fila.get("Nuevo"))

    # Agrupar por expansión (en el orden en que aparecen) y, dentro, de más caro a más barato
    orden_exp = {}
    for (_, exp, _) in grupos:
        orden_exp.setdefault(exp, len(orden_exp))
    return sorted(
        grupos.values(),
        key=lambda p: (orden_exp[p["detalle"]], -p["precio"]),
    )


def js(valor):
    if isinstance(valor, bool):
        return "true" if valor else "false"
    return json.dumps(valor, ensure_ascii=False)


def escribir(productos):
    actual = SALIDA.read_text(encoding="utf-8")
    if MARCA not in actual:
        sys.exit(f"No encontré '{MARCA}' en {SALIDA}; no se modificó nada.")
    encabezado = actual[: actual.index(MARCA)]

    lineas = [MARCA]
    expansion_previa = None
    for p in productos:
        if p["detalle"] != expansion_previa:
            if expansion_previa is not None:
                lineas.append("")
            lineas.append(f"  // ---------- {p['detalle'] or 'Sin expansión'} ----------")
            expansion_previa = p["detalle"]
        lineas.append("  {")
        for campo in ("nombre", "detalle", "categoria", "precio", "stock", "imagen", "nuevo"):
            lineas.append(f"    {campo}: {js(p[campo])},")
        lineas.append("  },")
    lineas.append("];")
    SALIDA.write_text(encabezado + "\n".join(lineas) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        sys.exit(f"No existe el archivo: {ruta}")
    productos = construir(ruta)
    if not productos:
        sys.exit("No encontré productos con precio en el CSV; no se modificó nada.")
    escribir(productos)
    piezas = sum(p["stock"] for p in productos)
    print(f"Listo: {len(productos)} productos, {piezas} piezas -> {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
