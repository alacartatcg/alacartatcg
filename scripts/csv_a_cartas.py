#!/usr/bin/env python3
"""Convierte la hoja de cartas sueltas (CSV exportado de Google Sheets) en cartas.js.

Uso:
    python3 scripts/csv_a_cartas.py                       # usa el catálogo inventario/cartas.csv
    python3 scripts/csv_a_cartas.py ruta/a/cartas.csv     # o cualquier CSV (p. ej. exportado de Google Sheets)

- Reescribe cartas.js completo y pone la fecha de hoy en "Precios actualizados el…".
- Junta filas repetidas (misma carta, expansión, número, idioma, condición y acabado) sumando la cantidad.
- Ignora filas vacías. Una carta sin precio se guarda con precio 0 y la tienda no la muestra hasta que lo tenga.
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
import csv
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
# Catálogo maestro de cartas: lo actualiza agregar_carta.py y de él sale cartas.js.
# No se sube a GitHub (tiene columnas privadas como Costo); respáldalo o impórtalo en Google Sheets.
CATALOGO = RAIZ / "inventario" / "cartas.csv"
COLUMNAS_CATALOGO = ["Carta", "Expansión", "Número", "Idioma", "Condición", "Acabado",
                     "Cantidad", "Precio Venta", "Costo", "Imagen", "Fotos", "Nota", "Nuevo",
                     "ID TCGdex", "Agregada"]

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
//  - precio: en pesos. Si es 0 (sin precio todavía), la carta NO se muestra en la tienda.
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


def carta_de_fila(fila):
    """Datos que identifican la carta, normalizados (idioma, condición y acabado)."""
    return {
        "nombre": fila.get("Carta") or fila.get("Nombre") or "",
        "expansion": fila.get("Expansión") or fila.get("Expansion") or "",
        "numero": fila.get("Número") or fila.get("Numero") or "",
        "idioma": normal(fila.get("Idioma"), IDIOMAS),
        "condicion": normal(fila.get("Condición") or fila.get("Condicion"), CONDICIONES).upper() or "NM",
        "acabado": normal(fila.get("Acabado"), ACABADOS),
    }


def construir(ruta_csv):
    existentes = leer_existentes()
    cartas = {}
    for fila in leer_filas(ruta_csv):
        precio = numero(fila.get("Precio Venta") or fila.get("Precio"))
        c = carta_de_fila(fila)
        if not c["nombre"]:
            continue
        precio = precio if precio and precio > 0 else 0  # sin precio: se guarda, pero la tienda no la muestra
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
            # Con columna "Fotos" (aunque esté vacía) manda el CSV; sin columna se conservan las de cartas.js
            "fotos": lista(fila.get("Fotos")) if "Fotos" in fila else previo.get("fotos", []),
            "nota": fila.get("Nota") or previo.get("nota", ""),
            "nuevo": verdadero(fila.get("Nuevo")),
        })
        cartas[k] = c
    return list(cartas.values())


def ordenar(cartas):
    """Agrupa por expansión en el orden en que aparecen (dentro de cada una se respeta el orden)."""
    orden_exp = {}
    for c in cartas:
        orden_exp.setdefault(c["expansion"], len(orden_exp))
    return sorted(cartas, key=lambda c: orden_exp[c["expansion"]])


# ---------- Catálogo (inventario/cartas.csv) ----------

def fila_de_carta(c):
    return {
        "Carta": c["nombre"], "Expansión": c["expansion"], "Número": c["numero"],
        "Idioma": c["idioma"], "Condición": c["condicion"], "Acabado": c["acabado"],
        "Cantidad": str(c["stock"]), "Precio Venta": str(c["precio"]) if c["precio"] else "",
        # Costo por pieza: privado, solo vive en el catálogo (0 es válido: te salió gratis)
        "Costo": "" if c.get("costo") in (None, "") else str(c["costo"]),
        "Imagen": c["imagen"], "Fotos": " | ".join(c["fotos"]), "Nota": c["nota"],
        "Nuevo": "si" if c["nuevo"] else "",
    }


def leer_catalogo():
    """Regresa (filas, columnas). Si el catálogo no existe, lo crea con las cartas de cartas.js
    (sin las de ejemplo) para no perder nada."""
    if CATALOGO.is_file():
        with open(CATALOGO, newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f)
            filas = [{k: (v or "") for k, v in fila.items() if k} for fila in lector]
            columnas = list(lector.fieldnames or [])
        # Columnas que falten se agregan al final; las tuyas (costo, ubicación…) se conservan
        columnas += [c for c in COLUMNAS_CATALOGO if c not in columnas]
        return filas, columnas
    filas = [fila_de_carta(c) for c in leer_cartas() if c["expansion"] != "Ejemplo"]
    escribir_catalogo(filas, COLUMNAS_CATALOGO)
    print(f"Creé el catálogo {CATALOGO.relative_to(RAIZ)} con {len(filas)} carta(s) de cartas.js.")
    return filas, list(COLUMNAS_CATALOGO)


def escribir_catalogo(filas, columnas):
    CATALOGO.parent.mkdir(exist_ok=True)
    # utf-8 con BOM para que Excel y Google Sheets lean bien los acentos
    with open(CATALOGO, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
        w.writeheader()
        for fila in filas:
            w.writerow({c: fila.get(c, "") for c in columnas})


def regenerar_desde_catalogo(fecha=None):
    """cartas.js a partir del catálogo. fecha=None pone la de hoy."""
    cartas = ordenar(construir(CATALOGO))
    escribir(cartas, fecha)
    return cartas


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
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    ruta = Path(sys.argv[1]) if len(sys.argv) == 2 else CATALOGO
    if not ruta.is_file():
        sys.exit(f"No existe el archivo: {ruta}")
    cartas = ordenar(construir(ruta))
    if not cartas:
        sys.exit("No encontré cartas en el CSV; no se modificó nada.")
    escribir(cartas)
    piezas = sum(c["stock"] for c in cartas)
    print(f"Listo: {len(cartas)} cartas, {piezas} piezas -> {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
