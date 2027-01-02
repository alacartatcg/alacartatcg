#!/usr/bin/env python3
"""Agrega cartas sueltas a la tienda a partir de fotos.

Uso:
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py foto1.jpg foto2.jpg ...
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py carpeta/con/fotos/

Por cada foto:
  1. Recorta y endereza la carta, y la reconoce contra el índice (scripts/reconocer.py).
  2. Te muestra las 3 cartas más parecidas para que elijas (o escribes los datos a mano).
  3. Te pregunta idioma, condición, acabado, precio, costo (privado), cantidad y una nota opcional.
  4. Descarga la imagen oficial de TCGdex (en el idioma de la carta si existe, si no en inglés)
     y la guarda como img/cartas/<…>-oficial.webp: es la que se ve en la tienda. Tu foto
     (WebP, 800 px, esquinas redondeadas) solo se guarda como foto real si la carta no es NM
     o cuesta más de PRECIO_FOTO_REAL (ahí el cliente quiere ver el estado). Si TCGdex no
     tiene imagen oficial, tu foto queda como la principal.
  5. La anota en el catálogo inventario/cartas.csv (si ya existe igual, suma la cantidad y
     actualiza el precio) y regenera cartas.js desde el catálogo.

Para las cartas que ya están en el catálogo (una sola vez; se puede repetir sin duplicar):
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py --oficiales
  pone la imagen oficial como principal y pasa tu foto a "Fotos". Necesita la columna "ID TCGdex".

Con tu foto tal cual (fondo temático, toploader, etc.), sin recortar ni reconocer:
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py foto.jpg --sin-recorte
  Te pide el ID de TCGdex (ej. mep-039; si la foto se llama "mep-039.jpg" lo toma de ahí), guarda tu
  foto completa como foto real (siempre, sin importar condición ni precio) y la oficial como principal.
  Si la carta ya está en el catálogo, cambia sus fotos por las nuevas (con nombre nuevo, así el
  navegador no muestra la versión vieja guardada en caché) y conserva cantidad, precio y nota.
Imagen oficial propia, cuando TCGdex no la tiene (varias promos "mep"):
    ~/.venvs/escaner/bin/python scripts/agregar_carta.py foto.jpg --sin-recorte --oficial oficial.png
  Se le quita el margen transparente (también a las que baja de TCGdex) y se usa como principal.
  Solo con una foto a la vez.

Reverso: si junto a "pika.jpg" hay "pika-reverso.jpg" (o "_reverso"), se agrega como foto extra.
Formatos: JPG, PNG, WebP y HEIC (iPhone). Las HEIC se convierten a JPG junto al original, que se conserva.
Fotos: frente de la carta sobre un fondo liso que contraste, sin reflejos fuertes.
"""
import datetime
import re
import unicodedata
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import csv_a_cartas as cc  # noqa: E402
import reconocer as rc  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_FOTOS = RAIZ / "img" / "cartas"
EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}  # HEIC (iPhone) se convierte a JPG solo
PRECIO_FOTO_REAL = 300  # más caras que esto (o que no sean NM) llevan foto real en el detalle
REVERSO = re.compile(r"[-_ ]reverso$", re.I)
ID_TCGDEX = re.compile(r"^[a-z0-9.]+(-[a-z0-9.]+)+$", re.I)  # mep-039, sv07-023, me02.5-113, 30th-c-020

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
    """Vacío = sin precio todavía (la carta no se muestra en la tienda hasta que lo tenga)."""
    if not r:
        return 0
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


def guardar_foto(img: Image.Image, recortada: bool, base: str, sufijo: str = "") -> str:
    """Guarda en img/cartas/<base><sufijo>.webp (sin pisar otra foto) y regresa la ruta para cartas.js.
    Si el nombre ya existe, el número va antes del sufijo (…-2-oficial.webp), para que la oficial
    siga terminando en "-oficial.webp"."""
    CARPETA_FOTOS.mkdir(parents=True, exist_ok=True)
    if recortada:
        img = esquinas_redondeadas(img)
    img.thumbnail((800, 1100))
    destino = CARPETA_FOTOS / f"{base}{sufijo}.webp"
    k = 2
    while destino.exists():
        destino = CARPETA_FOTOS / f"{base}-{k}{sufijo}.webp"
        k += 1
    img.save(destino, "WEBP", quality=82, method=6)
    kb = destino.stat().st_size // 1024
    print(f"  Foto guardada: {destino.relative_to(RAIZ)} ({kb} KB)")
    return destino.relative_to(RAIZ).as_posix()


def sin_borde_blanco(img: Image.Image, umbral=40) -> Image.Image:
    """Quita el margen blanco (o casi blanco) alrededor de una carta escaneada sin transparencia."""
    rgb = img.convert("RGB")
    fondo = Image.new("RGB", rgb.size, (255, 255, 255))
    caja = ImageChops.difference(rgb, fondo).convert("L").point(lambda v: 255 if v > umbral else 0).getbbox()
    return img.crop(caja) if caja else img


def sin_margen(img: Image.Image) -> Image.Image:
    """Quita el margen transparente alrededor de la carta (si no hay, la deja igual)."""
    img = img.convert("RGBA")
    caja = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    return img.crop(caja) if caja else img


def guardar_oficial(card_id, idioma, base, archivo=None):
    """Guarda la imagen oficial como <base>-oficial.webp: la de `archivo` si se da, si no la
    descarga de TCGdex. Siempre sin margen transparente. None si no hay."""
    if archivo:
        img = Image.open(archivo)
    elif not card_id:
        return None
    else:
        img = rc.imagen_oficial(card_id, (CODIGO_IDIOMA.get(idioma, "en"),))
    if img is None:
        print("  TCGdex no tiene imagen oficial de esta carta: se usa tu foto.")
        return None
    return guardar_foto(sin_margen(img), False, base, "-oficial")


def necesita_foto_real(condicion, precio):
    return condicion != "NM" or (precio or 0) > PRECIO_FOTO_REAL


def fotos_de_carta(c, m, img, recortada, foto, op, oficial_actual=None):
    """Regresa (imagen, fotos): la oficial primero si existe; tu foto y el reverso solo si hacen falta
    (con --sin-recorte siempre se guardan). `oficial_actual`: oficial que la carta ya tiene y se conserva."""
    base = nombre_archivo(c, m)
    oficial = oficial_actual or guardar_oficial(m.get("id") if m else None, c["idioma"], base, op.oficial)
    if oficial and not op.sin_recorte and not necesita_foto_real(c["condicion"], c["precio"]):
        print("  NM y de precio bajo: solo la imagen oficial (tu foto no se guarda).")
        return oficial, []
    propias = [guardar_foto(img, recortada, base)]
    reverso = buscar_reverso(foto)
    if reverso:
        img_r, rec_r = (abrir_completa(reverso), False) if op.sin_recorte else rc.recortar_carta(reverso)
        propias.append(guardar_foto(img_r, rec_r, base + "-reverso"))
    return (oficial, propias) if oficial else (propias[0], propias[1:])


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
    fotos = [f for f in fotos if not REVERSO.search(f.stem)]
    # Las HEIC del iPhone se convierten a JPG (el original se conserva). Si ya hay un JPG con el
    # mismo nombre (de una corrida anterior), se usa ese y no se procesa dos veces.
    convertidas = []
    for f in fotos:
        j = rc.a_jpg(f)
        if j not in convertidas:
            convertidas.append(j)
    return convertidas


# ---------- Datos de la carta ----------

def abrir_completa(foto):
    """La foto tal cual (respeta la orientación del celular), sin recortar."""
    with Image.open(rc.a_jpg(foto)) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def carta_por_id(card_id, meta):
    """Datos de una carta de TCGdex por su ID (del índice si está; si no, de la API). None si no existe."""
    for x in meta:
        if x["id"].lower() == card_id.lower():
            return x
    try:
        d = rc._get(f"{rc.API}/en/cards/{card_id}")
    except Exception:
        return None
    s = d.get("set") or {}
    return {"id": d["id"], "localId": d["localId"], "nombre": d["name"], "set": s.get("id", ""),
            "expansion": s.get("name", ""), "total": (s.get("cardCount") or {}).get("official", 0)}


def elegir_sin_recorte(foto, meta):
    """Con --sin-recorte no se reconoce la foto: se pide el ID de TCGdex."""
    img = abrir_completa(foto)
    sugerido = foto.stem if ID_TCGDEX.match(foto.stem) else ""
    while True:
        r = preguntar("ID de TCGdex (ej. mep-039; m = escribir a mano, s = saltar)", sugerido).lower()
        if r == "s":
            return img, False, None
        if r == "m":
            return img, False, {}
        m = carta_por_id(r, meta) if r else None
        if m:
            print(f"  {m['nombre']}  {rc.numero_coleccion(m)}  {m['expansion']}")
            return img, False, m
        print("    No encontré esa carta en TCGdex, intenta otra vez.")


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


def costo(texto):
    """Lo que te costó cada pieza. "" = no lo sé (0 sí cuenta); None = no se entiende."""
    t = str(texto).strip()
    if not t:
        return ""
    n = cc.numero(t)
    return None if n is None or n < 0 else cc.entero_si_se_puede(n)


def preguntar_costo():
    return preguntar("Costo por pieza en MXN (privado; Enter = dejarlo vacío)", "", costo)


def sumar_costo(f, nuevo, piezas):
    """Actualiza el "Costo" de una fila que ya existe, antes de sumarle `piezas`. Si ambos lotes
    tienen costo, queda el promedio según las cantidades. Sin piezas (solo fotos), lo reemplaza."""
    if nuevo in (None, ""):
        return
    antes = cc.numero(f.get("Costo"))
    habia = int(cc.numero(f.get("Cantidad")) or 0)
    if antes is not None and piezas and habia:
        nuevo = cc.entero_si_se_puede(round((antes * habia + nuevo * piezas) / (habia + piezas), 2))
        print(f"  Costo promedio: {nuevo} por pieza.")
    elif antes is None and piezas and habia:
        print(f"  Las {habia} que ya tenías no tenían costo: les queda {nuevo} por pieza.")
    f["Costo"] = str(nuevo)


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
        "precio": preguntar("Precio en MXN (Enter = ponerlo después; no se publica sin precio)", "", precio),
        "costo": preguntar_costo(),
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

def poner_oficiales():
    """Cartas del catálogo sin imagen oficial: la descarga y pasa la foto actual a "Fotos"."""
    filas, columnas = cc.leer_catalogo()
    cambios = 0
    for f in filas:
        c = cc.carta_de_fila(f)
        nombre = f"{c['nombre']} {c['numero']} ({c['expansion']})"
        if f.get("Imagen", "").endswith("-oficial.webp"):
            # Ya tiene oficial: solo quita la foto real si ya no hace falta
            extra = cc.lista(f.get("Fotos"))
            if extra and not necesita_foto_real(c["condicion"], cc.numero(f.get("Precio Venta"))):
                for x in extra:
                    (RAIZ / x).unlink(missing_ok=True)
                f["Fotos"] = ""
                cambios += 1
                print(f"  ✓ {nombre}: solo imagen oficial")
            continue
        if not f.get("ID TCGdex"):
            print(f"  {nombre}: sin ID TCGdex, escríbelo en el catálogo (p. ej. me01-158).")
            continue
        base = Path(f["Imagen"]).stem if f.get("Imagen") else nombre_archivo(c, None)
        oficial = guardar_oficial(f["ID TCGdex"], c["idioma"], base)
        if not oficial:
            print(f"  {nombre}: se queda con tu foto.")
            continue
        fotos = [x for x in [f.get("Imagen", "")] + cc.lista(f.get("Fotos")) if x]
        if not necesita_foto_real(c["condicion"], cc.numero(f.get("Precio Venta"))):
            for x in fotos:  # ya no hacen falta: se borran (siguen en el historial de git)
                (RAIZ / x).unlink(missing_ok=True)
            fotos = []
        f["Imagen"], f["Fotos"] = oficial, " | ".join(fotos)
        cambios += 1
        print(f"  ✓ {nombre}")
    if cambios:
        cc.escribir_catalogo(filas, columnas)
        cc.regenerar_desde_catalogo(cc.fecha_actual())
    print(f"Listo: {cambios} carta(s) con imagen oficial.")


def guardar_en_catalogo(c, m, filas, por_clave, hacer_fotos, reemplaza=False,
                        conservar_oficial=True, sumar=True, borrar_viejas=False):
    """Anota la carta `c` en las filas del catálogo (no escribe el archivo) y regresa su fila.

    Si ya existe igual, suma la cantidad (si `sumar`, que puede ser una función que recibe la fila),
    actualiza precio/nota/nuevo y, si `reemplaza` o no tenía imagen, cambia sus fotos.
    `hacer_fotos(oficial_actual=None)` guarda las fotos y regresa (imagen, fotos). Con
    `conservar_oficial`, la oficial que ya tenía se queda. Con `borrar_viejas`, las fotos que
    dejan de usarse se borran de img/cartas (si ninguna otra carta las usa)."""
    k = cc.clave(c)
    if k not in por_clave:
        c["imagen"], c["fotos"] = hacer_fotos()
        f = cc.fila_de_carta(c)
        f["ID TCGdex"] = m.get("id", "") if m else ""
        f["Agregada"] = datetime.date.today().isoformat()
        filas.append(f)
        por_clave[k] = f
        return f
    f = por_clave[k]
    if callable(sumar):
        sumar = sumar(f)
    if not sumar:
        c["stock"] = 0
    sumar_costo(f, c.get("costo"), c["stock"])
    f["Cantidad"] = str(int(cc.numero(f.get("Cantidad")) or 0) + c["stock"])
    if c["precio"]:  # sin precio nuevo, se queda el que ya tenía
        f["Precio Venta"] = str(c["precio"])
    if c["nota"]:
        f["Nota"] = c["nota"]
    if c["nuevo"]:
        f["Nuevo"] = "si"
    if m and not f.get("ID TCGdex"):
        f["ID TCGdex"] = m["id"]
    if not f.get("Imagen") or reemplaza:
        # Con tus fotos nuevas se reemplazan las anteriores; la oficial se conserva si no das otra
        actual = f.get("Imagen") if f.get("Imagen", "").endswith("-oficial.webp") and conservar_oficial else None
        viejas = [x.strip() for x in [f.get("Imagen", ""), *f.get("Fotos", "").split("|")] if x.strip()]
        imagen, nuevas = hacer_fotos(actual)
        f["Imagen"], f["Fotos"] = imagen, " | ".join(nuevas)
        en_uso = {x.strip() for g in filas for x in [g.get("Imagen", ""), *g.get("Fotos", "").split("|")]}
        for v in viejas:
            if v in en_uso:
                continue
            ruta = RAIZ / v
            if borrar_viejas and ruta.is_file() and ruta.parent == CARPETA_FOTOS:
                ruta.unlink()
                print(f"  Borré la foto anterior: {v}")
            else:
                print(f"  Quedó sin usar (puedes borrarla): {v}")
    print(f"  Ya la tenías: ahora hay {f['Cantidad']}"
          f"{', a ' + f['Precio Venta'] if f.get('Precio Venta') else ', sin precio'}.")
    return f


class Opciones:
    sin_recorte = False  # usar la foto completa, sin recortar ni reconocer
    oficial = None       # imagen oficial propia (ruta), en vez de la de TCGdex

    @property
    def reemplaza(self):
        """Con --sin-recorte u --oficial, las fotos nuevas reemplazan a las de una carta que ya existe."""
        return self.sin_recorte or self.oficial is not None


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--oficiales":
        return poner_oficiales()
    args = sys.argv[1:]
    op = Opciones()
    if "--sin-recorte" in args:
        args.remove("--sin-recorte")
        op.sin_recorte = True
    if "--oficial" in args:
        i = args.index("--oficial")
        if i + 1 >= len(args) or not Path(args[i + 1]).is_file():
            sys.exit("--oficial necesita la ruta de la imagen oficial: --oficial oficial.png")
        op.oficial = Path(args[i + 1])
        del args[i:i + 2]
    fotos = fotos_de(args)
    if not fotos:
        sys.exit("No encontré fotos (.jpg, .png, .webp, .heic).")
    if op.oficial and len(fotos) > 1:
        sys.exit("--oficial es para una sola foto a la vez.")
    indice = rc.cargar_indice()
    fecha = cc.fecha_actual()  # agregar cartas no cambia "Precios actualizados el…"
    filas, columnas = cc.leer_catalogo()
    por_clave = {cc.clave(cc.carta_de_fila(f)): f for f in filas}
    agregadas = 0

    for n, foto in enumerate(fotos, 1):
        print(f"\n[{n}/{len(fotos)}] {foto.name}")
        try:
            img, recortada, m = elegir_sin_recorte(foto, indice[1]) if op.sin_recorte \
                else elegir_carta(foto, indice)
        except Exception as e:
            print(f"  No pude procesar la foto: {e}")
            continue
        if m is None:
            print("  Saltada.")
            continue
        c = pedir_datos(m)
        sumar = True
        if op.reemplaza:
            sumar = lambda f, c=c: si_no(preguntar(  # noqa: E731
                f"Ya la tienes ({f.get('Cantidad') or 0} pz). ¿Sumar estas {c['stock']}? (s/n; n = solo cambiar fotos)", "n"))
        f = guardar_en_catalogo(
            c, m, filas, por_clave,
            lambda actual=None: fotos_de_carta(c, m, img, recortada, foto, op, actual),
            reemplaza=op.reemplaza, conservar_oficial=not op.oficial, sumar=sumar)
        # Se guarda después de cada carta, por si cortas a la mitad
        cc.escribir_catalogo(filas, columnas)
        cc.regenerar_desde_catalogo(fecha)
        agregadas += 1
        print(f"  ✓ {c['nombre']} {c['numero']} ({c['expansion']}) · {c['condicion']} · {c['idioma']}")
        if not f.get("Precio Venta"):
            print("    Sin precio: no se muestra en la tienda hasta que se lo pongas en el catálogo.")

    print(f"\nListo: {agregadas} carta(s). Catálogo: {cc.CATALOGO.relative_to(RAIZ)} · tienda: cartas.js")
    if agregadas:
        print("Si cambias precios o cantidades en el catálogo, corre: python3 scripts/csv_a_cartas.py")


if __name__ == "__main__":
    main()
