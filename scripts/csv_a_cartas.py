#!/usr/bin/env python3
"""Convierte la hoja de cartas sueltas (CSV exportado de Google Sheets) en cartas.js.

Uso:
    python3 scripts/csv_a_cartas.py ruta/a/cartas.csv

- Reescribe cartas.js completo y pone la fecha de hoy en "Precios actualizados el…".
- Junta filas repetidas (misma carta, expansión, número, idioma, condición y acabado) sumando la cantidad.
- Ignora filas vacías o sin precio.
- Conserva la imagen, las fotos y la nota que ya tenga cada carta en cartas.js si la hoja no las trae.
- No publica costo, proveedor ni ubicación.

Columnas que usa:  Carta (o Nombre), Expansión, Número, Idioma, Condición, Acabado, Cantidad, Precio Venta
Columnas opcionales:
    Imagen  -> foto del frente, p. ej. img/cartas/cr-057-pikachu.webp
    Fotos   -> fotos extra (reverso…), separadas con |
    Nota    -> comentario de la condición, p. ej. Marca ligera en la esquina
    Nuevo   -> "si" / "x" / "1" para mostrar la etiqueta "¡Nuevo!"
Condición: NM, LP, MP, HP o DMG (también entiende Near Mint, Lightly Played, etc.).
Acabado: Normal, Holo o Reverse (vacío = Normal).
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from csv_a_productos import js, leer_filas, lista, numero, verdadero, entero_si_se_puede  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "cartas.js"
MARCA = "const CARTAS = ["

CONDICIONES = {
    "nm": "NM", "near mint": "NM", "mint": "NM", "m": "NM",
    "lp": "LP", "lightly played": "LP", "excellent": "LP", "ex": "LP",
    "mp": "MP", "moderately played": "MP", "played": "MP",
    "hp": "HP", "heavily played": "HP",
    "dmg": "DMG", "damaged": "DMG", "dañada": "DMG", "danada": "DMG",
}
ACABADOS = {"": "Normal", "normal": "Normal", "holo": "Holo", "reverse": "Reverse",
            "reverse holo": "Reverse", "rh": "Reverse"}
IDIOMAS = {"es": "Español", "esp": "Español", "español": "Español", "espanol": "Español",
           "en": "Inglés", "eng": "Inglés", "inglés": "Inglés", "ingles": "Inglés",
           "jp": "Japonés", "jap": "Japonés", "japonés": "Japonés", "japones": "Japonés"}
CAMPOS = ("nombre", "expansion", "numero", "idioma", "condicion", "acabado",
          "precio", "stock", "imagen", "fotos", "nota", "nuevo")
CONSERVAR = ("imagen", "fotos", "nota")

ENCABEZADO = """// ============================================================
//  CARTAS SUELTAS (singles)
//  Se ven en la pestaña "Cartas sueltas" de la tienda.
//  Lo normal es generar este archivo desde tu hoja de Google Sheets con:
//      python3 scripts/csv_a_cartas.py cartas.csv
//  pero también lo puedes editar a mano.
// ============================================================

// Fecha en que revisaste los precios (año-mes-día). Se muestra como "Precios actualizados el…".
const CARTAS_ACTUALIZADO = {fecha};

// Cada carta es un bloque entre llaves {{ }}.
//  - numero: el número de colección impreso en la carta, por ejemplo "057/165"
//  - idioma: Español, Inglés, Japonés…
//  - condicion: NM (casi perfecta), LP (poco uso), MP (uso moderado), HP (mucho uso), DMG (dañada)
//  - acabado: Normal, Holo o Reverse
//  - stock: cuántas tienes de esa misma carta en esa condición e idioma (0 = "Agotado")
//  - imagen: foto del frente, por ejemplo "img/cartas/cr-057-pikachu.webp"
//  - fotos: fotos extra para el detalle (por ejemplo el reverso)
//  - nota: comentario de la condición, por ejemplo "Marca ligera en la esquina". Opcional.
//  - nuevo: true muestra la etiqueta "¡Nuevo!"
"""


def normal(texto, tabla):
    t = (texto or "").strip()
    return tabla.get(t.lower(), t)


def clave(c):
    return tuple(c[k].lower() for k in ("nombre", "expansion", "numero", "idioma", "condicion", "acabado"))


def leer_cartas():
    """Todas las cartas de cartas.js, en orden (solo valores en formato JSON, como los escriben los scripts)."""
    if not SALIDA.is_file():
        return []
    texto = SALIDA.read_text(encoding="utf-8")
    if MARCA not in texto:
        return []
    cartas = []
    for bloque in re.findall(r"\n  \{\n(.*?)\n  \},", texto[texto.index(MARCA):], re.S):
        c = {}
        for campo in CAMPOS:
            m = re.search(rf"^    {campo}: (.*),$", bloque, re.M)
            if m:
                try:
                    c[campo] = json.loads(m.group(1))
                except ValueError:
                    pass
        if c.get("nombre"):
            cartas.append({**{k: "" for k in CAMPOS}, "fotos": [], "stock": 0, "nuevo": False, **c})
    return cartas


def fecha_actual():
    """Fecha de CARTAS_ACTUALIZADO en cartas.js (o "" si no hay)."""
    m = SALIDA.is_file() and re.search(r'^const CARTAS_ACTUALIZADO = "(.*?)";', SALIDA.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else ""


def leer_existentes():
    """Imagen, fotos y nota de las cartas que ya están en cartas.js (solo valores en formato JSON)."""
    if not SALIDA.is_file():
        return {}
    texto = SALIDA.read_text(encoding="utf-8")
    if MARCA not in texto:
        return {}
    resultado = {}
    for bloque in re.findall(r"\n  \{\n(.*?)\n  \},", texto[texto.index(MARCA):], re.S):
        campos = {}
        for campo in CAMPOS:
            m = re.search(rf"^    {campo}: (.*),$", bloque, re.M)
            if m:
                try:
                    campos[campo] = json.loads(m.group(1))
                except ValueError:
                    pass
        if all(isinstance(campos.get(k), str) for k in ("nombre", "expansion", "numero", "idioma", "condicion", "acabado")):
            resultado[clave(campos)] = {k: campos[k] for k in CONSERVAR if k in campos}
    return resultado


def construir(ruta_csv):
    existentes = leer_existentes()
    cartas = {}
    for fila in leer_filas(ruta_csv):
        nombre = fila.get("Carta") or fila.get("Nombre") or ""
        precio = numero(fila.get("Precio Venta") or fila.get("Precio"))
        if not nombre or precio is None or precio <= 0:
            continue
        c = {
            "nombre": nombre,
            "expansion": fila.get("Expansión") or fila.get("Expansion") or "",
            "numero": fila.get("Número") or fila.get("Numero") or "",
            "idioma": normal(fila.get("Idioma"), IDIOMAS),
            "condicion": normal(fila.get("Condición") or fila.get("Condicion"), CONDICIONES).upper() or "NM",
            "acabado": normal(fila.get("Acabado"), ACABADOS),
        }
        k = clave(c)
        cantidad = int(numero(fila.get("Cantidad")) or 0)
        if k in cartas:
            g = cartas[k]
            g["stock"] += cantidad
            g["precio"] = entero_si_se_puede(precio)  # si cambió el precio, gana la última fila
            g["nuevo"] = g["nuevo"] or verdadero(fila.get("Nuevo"))
            continue
        previo = existentes.get(k, {})
        c.update({
            "precio": entero_si_se_puede(precio),
            "stock": cantidad,
            "imagen": fila.get("Imagen") or previo.get("imagen", ""),
            "fotos": lista(fila.get("Fotos")) or previo.get("fotos", []),
            "nota": fila.get("Nota") or previo.get("nota", ""),
            "nuevo": verdadero(fila.get("Nuevo")),
        })
        cartas[k] = c
    return list(cartas.values())


def escribir(cartas, fecha=None):
    """Reescribe cartas.js. fecha=None pone la de hoy en "Precios actualizados el…"."""
    fecha = fecha or datetime.date.today().isoformat()
    lineas = [ENCABEZADO.format(fecha=js(fecha)) + MARCA]
    expansion_previa = None
    for c in cartas:
        if c["expansion"] != expansion_previa:
            if expansion_previa is not None:
                lineas.append("")
            lineas.append(f"  // ---------- {c['expansion'] or 'Sin expansión'} ----------")
            expansion_previa = c["expansion"]
        lineas.append("  {")
        for campo in CAMPOS:
            lineas.append(f"    {campo}: {js(c[campo])},")
        lineas.append("  },")
    lineas.append("];")
    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ruta = Path(sys.argv[1])
    if not ruta.is_file():
        sys.exit(f"No existe el archivo: {ruta}")
    cartas = construir(ruta)
    if not cartas:
        sys.exit("No encontré cartas con precio en el CSV; no se modificó nada.")
    # Agrupar por expansión en el orden en que aparecen en la hoja (el orden dentro se respeta)
    orden_exp = {}
    for c in cartas:
        orden_exp.setdefault(c["expansion"], len(orden_exp))
    cartas.sort(key=lambda c: orden_exp[c["expansion"]])
    escribir(cartas)
    piezas = sum(c["stock"] for c in cartas)
    print(f"Listo: {len(cartas)} cartas, {piezas} piezas -> {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
