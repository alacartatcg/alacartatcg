#!/usr/bin/env python3
"""Convierte el inventario (CSV exportado de Google Sheets) en productos.js.

Uso:
    python3 scripts/csv_a_productos.py ruta/al/inventario.csv [ruta/al/catalogo.csv]

- El segundo CSV es opcional: un catálogo con columnas Producto, Expansión y Descripción (y opcional Contenido,
  separado con |). Se cruza con el inventario por nombre + expansión y sus textos reemplazan a los actuales.
  Si el catálogo repite un producto + expansión con textos distintos, se usa el primero y se avisa.

- Conserva el bloque CONFIG de productos.js (solo reescribe PRODUCTOS y pone la fecha de hoy en CONFIG.actualizado).
- Junta filas repetidas (mismo producto, expansión y precio) sumando la cantidad.
- Ignora filas vacías, de totales o sin precio.
- Conserva la imagen, la descripción, el contenido y las fotos extra que ya tenga cada producto en productos.js
  (se busca por nombre + expansión). Los productos nuevos reciben un marcador de descripción.
- No publica costo, proveedor, ganancia ni ubicación.

Columnas que usa:  Producto, Expansión, Cantidad, Precio Venta
Columnas opcionales que puedes agregar a tu hoja:
    Imagen  -> ruta de la foto, p. ej. img/etb-pitch-black.jpg
    Nuevo   -> "si" / "x" / "1" para mostrar la etiqueta "¡Nuevo!"
    Filtro  -> categoría del filtro de la tienda (si no, se deduce del nombre)
    Descripción -> texto del detalle del producto (si no, se conserva el de productos.js)
    Contenido   -> lo que incluye, separado con |   p. ej. 9 sobres | 65 micas
    Fotos       -> fotos extra, separadas con |     p. ej. img/a.jpg | img/b.jpg
"""
import csv
import datetime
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
DESCRIPCION_DEFECTO = "Descripción del producto aquí."
CAMPOS_DETALLE = ("descripcion", "contenido", "fotos")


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


def leer_detalles_existentes():
    """Lee descripcion/contenido/fotos del productos.js actual, por (nombre, detalle).

    Solo entiende valores en formato JSON (comillas dobles), que es como los escriben
    este script y admin.html. Si un valor no se entiende, simplemente se ignora.
    """
    if not SALIDA.is_file():
        return {}
    texto = SALIDA.read_text(encoding="utf-8")
    if MARCA not in texto:
        return {}
    resultado = {}
    for bloque in re.findall(r"\n  \{\n(.*?)\n  \},", texto[texto.index(MARCA):], re.S):
        campos = {}
        for campo in ("nombre", "detalle", "imagen") + CAMPOS_DETALLE:
            m = re.search(rf"^    {campo}: (.*),$", bloque, re.M)
            if not m:
                continue
            try:
                campos[campo] = json.loads(m.group(1))
            except ValueError:
                pass
        if "nombre" in campos:
            resultado[(campos["nombre"], campos.get("detalle", ""))] = {
                c: campos[c] for c in ("imagen",) + CAMPOS_DETALLE if c in campos
            }
    return resultado


def lista(texto):
    return [x.strip() for x in (texto or "").split("|") if x.strip()]


def leer_catalogo(ruta):
    """(nombre, expansión) -> {"descripcion": ..., "contenido": [...]} desde el CSV del catálogo."""
    resultado = {}
    for fila in leer_filas(ruta):
        original = fila.get("Producto", "")
        if not original:
            continue
        clave = (normalizar_nombre(original), fila.get("Expansión", ""))
        datos = {}
        if fila.get("Descripción"):
            datos["descripcion"] = fila["Descripción"]
        if fila.get("Contenido"):
            datos["contenido"] = lista(fila["Contenido"])
        if clave in resultado:
            if resultado[clave] != datos:
                print(f"Aviso: '{clave[0]}' ({clave[1]}) aparece repetido en el catálogo con textos distintos; "
                      "se usó el primero.")
            continue
        resultado[clave] = datos
    return resultado


def construir(ruta_csv, catalogo=None):
    catalogo = catalogo or {}
    existentes = leer_detalles_existentes()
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
                "imagen": fila.get("Imagen", "") or existentes.get((nombre, expansion), {}).get("imagen", ""),
                "nuevo": verdadero(fila.get("Nuevo")),
            }
            previo = existentes.get((nombre, expansion), {})
            grupos[clave]["descripcion"] = fila.get("Descripción") or previo.get("descripcion", DESCRIPCION_DEFECTO)
            grupos[clave]["contenido"] = lista(fila.get("Contenido")) or previo.get("contenido", [])
            grupos[clave]["fotos"] = lista(fila.get("Fotos")) or previo.get("fotos", [])
            grupos[clave].update(catalogo.get((nombre, expansion), {}))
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
    # "Precios actualizados el…": se pone la fecha de hoy
    encabezado = re.sub(r'^(  actualizado: )".*?",$', lambda m: f'{m.group(1)}"{datetime.date.today().isoformat()}",',
                        encabezado, flags=re.M)

    lineas = [MARCA]
    expansion_previa = None
    for p in productos:
        if p["detalle"] != expansion_previa:
            if expansion_previa is not None:
                lineas.append("")
            lineas.append(f"  // ---------- {p['detalle'] or 'Sin expansión'} ----------")
            expansion_previa = p["detalle"]
        lineas.append("  {")
        for campo in ("nombre", "detalle", "categoria", "precio", "stock", "imagen", "nuevo") + CAMPOS_DETALLE:
            lineas.append(f"    {campo}: {js(p[campo])},")
        lineas.append("  },")
    lineas.append("];")
    SALIDA.write_text(encabezado + "\n".join(lineas) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        sys.exit(f"No existe el archivo: {ruta}")
    catalogo = None
    if len(sys.argv) == 3:
        ruta_cat = Path(sys.argv[2])
        if not ruta_cat.is_file():
            sys.exit(f"No existe el archivo: {ruta_cat}")
        catalogo = leer_catalogo(ruta_cat)
    productos = construir(ruta, catalogo)
    if not productos:
        sys.exit("No encontré productos con precio en el CSV; no se modificó nada.")
    escribir(productos)
    piezas = sum(p["stock"] for p in productos)
    print(f"Listo: {len(productos)} productos, {piezas} piezas -> {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
