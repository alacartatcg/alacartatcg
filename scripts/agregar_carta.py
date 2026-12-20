#!/usr/bin/env python3
"""Agrega cartas sueltas a la tienda a partir de fotos.

Uso:
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py foto1.jpg foto2.jpg ...
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py carpeta/con/fotos/

Por cada foto:
  1. Recorta y endereza la carta, y la reconoce contra el índice (scripts/reconocer.py).
  2. Te muestra las 3 cartas más parecidas para que elijas (o escribes los datos a mano).
  3. Te pregunta idioma, condición, acabado, precio, cantidad y una nota opcional.
  4. Guarda tu foto en img/cartas/ (WebP, 800 px, esquinas redondeadas con transparencia).
  5. Agrega la carta a cartas.js (si ya existe igual, suma la cantidad y actualiza el precio)
     y anota la fila en cartas-nuevas.csv para que la pegues en tu Google Sheet.

Reverso: si junto a "pika.jpg" hay "pika-reverso.jpg" (o "_reverso"), se agrega como foto extra.
Fotos: frente de la carta sobre un fondo liso que contraste, sin reflejos fuertes.
"""
import csv
import re
import unicodedata
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import csv_a_cartas as cc  # noqa: E402
import reconocer as rc  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_FOTOS = RAIZ / "img" / "cartas"
CSV_NUEVAS = RAIZ / "cartas-nuevas.csv"
COLUMNAS_CSV = ["Carta", "Expansión", "Número", "Idioma", "Condición", "Acabado",
                "Cantidad", "Precio Venta", "Imagen", "Fotos", "Nota", "Nuevo"]
EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}  # HEIC del iPhone: exporta como JPG
REVERSO = re.compile(r"[-_ ]reverso$", re.I)
EJEMPLO = "Ejemplo"  # expansión de las cartas de ejemplo de cartas.js

IDIOMAS = {"e": "Español", "i": "Inglés", "j": "Japonés"}
ACABADOS = {"n": "Normal", "h": "Holo", "r": "Reverse"}
CODIGO_IDIOMA = {"Español": "es", "Inglés": "en", "Japonés": "ja"}


# ---------- Preguntas ----------

def preguntar(texto, defecto="", validar=None):
    while True:
        r = input(f"  {texto}{f' [{defecto}]' if defecto != '' else ''}: ").strip()
        r = r or str(defecto)
        if validar is None:
            return r
        valor = validar(r)
        if valor is not None:
            return valor
        print("    No entendí, intenta otra vez.")


def opcion(tabla):
    return lambda r: tabla.get(r[:1].lower()) if r else None


def condicion(r):
    c = cc.normal(r, cc.CONDICIONES).upper()
    return c if c in {"NM", "LP", "MP", "HP", "DMG"} else None


def precio(r):
    n = cc.numero(r)
    return cc.entero_si_se_puede(n) if n and n > 0 else None


def entero_positivo(r):
    return int(r) if r.isdigit() and int(r) > 0 else None


def si_no(r):
    return r.lower() in {"s", "si", "sí", "y", "x", "1"}


# ---------- Fotos ----------

def esquinas_redondeadas(img: Image.Image) -> Image.Image:
    """Quita el fondo de las esquinas (la carta tiene esquinas redondeadas)."""
    img = img.convert("RGBA")
    mascara = Image.new("L", img.size, 0)
    radio = round(img.width * 0.05)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radio, fill=255)
    img.putalpha(mascara)
    return img


def guardar_foto(img: Image.Image, recortada: bool, base: str) -> str:
    """Guarda en img/cartas/<base>.webp (sin pisar otra foto) y regresa la ruta para cartas.js."""
    CARPETA_FOTOS.mkdir(parents=True, exist_ok=True)
    if recortada:
        img = esquinas_redondeadas(img)
    img.thumbnail((800, 1100))
    destino = CARPETA_FOTOS / f"{base}.webp"
    k = 2
    while destino.exists():
        destino = CARPETA_FOTOS / f"{base}-{k}.webp"
        k += 1
    img.save(destino, "WEBP", quality=82, method=6)
    kb = destino.stat().st_size // 1024
    print(f"  Foto guardada: {destino.relative_to(RAIZ)} ({kb} KB)")
    return destino.relative_to(RAIZ).as_posix()


def buscar_reverso(foto: Path):
    for f in foto.parent.iterdir():
        if f.stem.lower() in {foto.stem.lower() + s for s in ("-reverso", "_reverso", " reverso")} \
                and f.suffix.lower() in EXTENSIONES:
            return f
    return None


def fotos_de(args):
    fotos = []
    for a in args:
        p = Path(a)
        if p.is_dir():
            fotos += sorted(f for f in p.iterdir() if f.suffix.lower() in EXTENSIONES)
        elif p.is_file():
            fotos.append(p)
        else:
            print(f"No existe: {a}")
    # Los reversos no se procesan solos: se pegan a su frente
    return [f for f in fotos if not REVERSO.search(f.stem)]


# ---------- Datos de la carta ----------

def elegir_carta(foto, indice):
    img, recortada, res = rc.buscar(foto, top=3, indice=indice)
    if not recortada:
        print("  (No encontré el borde de la carta; usé la foto completa.)")
    print("  ¿Cuál es?")
    for k, m in enumerate(res, 1):
        print(f"    {k}) {m['nombre']}  {rc.numero_coleccion(m)}  {m['expansion']}   parecido {m['parecido']:.2f}")
    print("    m) Ninguna, la escribo a mano     s) Saltar esta foto")
    while True:
        r = input("  Opción [1]: ").strip().lower() or "1"
        if r == "s":
            return img, recortada, None
        if r == "m":
            return img, recortada, {}
        if r.isdigit() and 1 <= int(r) <= len(res):
            return img, recortada, res[int(r) - 1]
        print("    No entendí, intenta otra vez.")


def pedir_datos(m):
    idioma = preguntar("Idioma (e = Español, i = Inglés, j = Japonés)", "e", opcion(IDIOMAS))
    nombre_sugerido = ""
    if m:
        nombre_sugerido = m["nombre"]
        if idioma != "Inglés":
            nombre_sugerido = rc.nombre_en(m["id"], CODIGO_IDIOMA[idioma]) or nombre_sugerido
    carta = {
        "nombre": preguntar("Nombre", nombre_sugerido, lambda r: r or None),
        "expansion": preguntar("Expansión", m.get("expansion", ""), lambda r: r or None),
        "numero": preguntar("Número", rc.numero_coleccion(m) if m else "", lambda r: r or None),
        "idioma": idioma,
        "condicion": preguntar("Condición (NM, LP, MP, HP, DMG)", "NM", condicion),
        "acabado": preguntar("Acabado (n = Normal, h = Holo, r = Reverse)", "n", opcion(ACABADOS)),
        "precio": preguntar("Precio (MXN)", "", precio),
        "stock": preguntar("Cantidad", 1, entero_positivo),
        "nota": preguntar("Nota de condición (opcional)", ""),
        "nuevo": si_no(preguntar("¿Marcar como nueva? (s/n)", "n")),
        "imagen": "",
        "fotos": [],
    }
    return carta


def nombre_archivo(c, m):
    partes = [m["set"], m["localId"]] if m else [c["expansion"], c["numero"]]
    partes += [CODIGO_IDIOMA.get(c["idioma"], c["idioma"]), c["condicion"], c["acabado"]]
    return slug(" ".join(partes))


def slug(texto):
    t = unicodedata.normalize("NFD", texto)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


# ---------- Guardar ----------

def anotar_csv(c):
    nuevo = not CSV_NUEVAS.exists()
    with open(CSV_NUEVAS, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(COLUMNAS_CSV)
        w.writerow([c["nombre"], c["expansion"], c["numero"], c["idioma"], c["condicion"], c["acabado"],
                    c["stock"], c["precio"], c["imagen"], " | ".join(c["fotos"]), c["nota"],
                    "si" if c["nuevo"] else ""])


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    fotos = fotos_de(sys.argv[1:])
    if not fotos:
        sys.exit("No encontré fotos (.jpg, .png, .webp).")
    indice = rc.cargar_indice()
    cartas = cc.leer_cartas()
    fecha = cc.fecha_actual()
    if any(c["expansion"] == EJEMPLO for c in cartas):
        cartas = [c for c in cartas if c["expansion"] != EJEMPLO]
        print("Quité las cartas de ejemplo de cartas.js.")
    por_clave = {cc.clave(c): c for c in cartas}
    agregadas = 0

    for n, foto in enumerate(fotos, 1):
        print(f"\n[{n}/{len(fotos)}] {foto.name}")
        try:
            img, recortada, m = elegir_carta(foto, indice)
        except Exception as e:
            print(f"  No pude procesar la foto: {e}")
            continue
        if m is None:
            print("  Saltada.")
            continue
        c = pedir_datos(m)
        fila = c  # lo que se anota en cartas-nuevas.csv: solo las piezas de esta foto
        k = cc.clave(c)
        if k in por_clave:
            previa = por_clave[k]
            previa["stock"] += c["stock"]
            previa["precio"] = c["precio"]
            previa["nota"] = c["nota"] or previa["nota"]
            print(f"  Ya la tenías: ahora hay {previa['stock']}, a {previa['precio']}.")
            if not previa["imagen"]:
                previa["imagen"] = guardar_foto(img, recortada, nombre_archivo(c, m))
            fila = {**c, "imagen": previa["imagen"], "fotos": previa["fotos"]}
            c = previa
        else:
            base = nombre_archivo(c, m)
            c["imagen"] = guardar_foto(img, recortada, base)
            reverso = buscar_reverso(foto)
            if reverso:
                img_r, rec_r = rc.recortar_carta(reverso)
                c["fotos"] = [guardar_foto(img_r, rec_r, base + "-reverso")]
            cartas.append(c)
            por_clave[k] = c
        # Se guarda después de cada carta, por si cortas a la mitad
        cc.escribir(cartas, fecha)
        anotar_csv(fila)
        agregadas += 1
        print(f"  ✓ {c['nombre']} {c['numero']} ({c['expansion']}) · {c['condicion']} · {c['idioma']}")

    print(f"\nListo: {agregadas} carta(s) en cartas.js.")
    if agregadas:
        print(f"Pega las filas de {CSV_NUEVAS.name} en tu hoja de Google Sheets (y luego borra ese archivo),")
        print("así la próxima vez que corras csv_a_cartas.py no se pierden.")


if __name__ == "__main__":
    main()
