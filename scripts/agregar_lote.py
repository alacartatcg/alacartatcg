#!/usr/bin/env python3
"""Carga un lote de cartas sueltas de una vez, sin preguntas, con foto real de fondo de la tienda.

Uso:
    ~/.venvs/escaner/bin/python scripts/agregar_lote.py reference/singles/batch3/
    ~/.venvs/escaner/bin/python scripts/agregar_lote.py reference/singles/batch3/ --solo-montajes

La carpeta lleva:
  lote.csv    Columnas: Foto, ID TCGdex, Idioma, Condición, Acabado, Precio, Cantidad
              (opcionales: Costo, Nota, Nuevo). Costo = lo que te costó cada pieza; es privado,
              solo queda en el catálogo. Ejemplo:
                  Foto,ID TCGdex,Idioma,Condición,Acabado,Precio,Cantidad
                  IMG_8937.HEIC,30th-c-008,Inglés,NM,Holo,400,1
                  ,sv07-023,es,NM,Normal,15,3
              Idioma: Español/Inglés/Japonés (o es/en/jp, e/i/j). Condición: NM, LP, MP, HP, DMG
              (vacía = NM). Acabado: Normal, Holo o Reverse (o n/h/r). Cantidad vacía = 1.
              Precio vacío = sin precio (no se muestra en la tienda hasta que lo tenga).
              Sin Foto se carga solo con la imagen oficial (como agregar_barata.py).
  las fotos   HEIC/JPG de la carta en su toploader, parada en la base, sobre la mesa oscura.
  oficiales/  (opcional) la imagen oficial de las cartas que TCGdex no tiene, nombrada con su ID:
              oficiales/svp-175.webp. Se guarda una copia en reference/singles_oficiales/ para
              reutilizarla en lotes futuros sin volver a pasarla.

Por cada fila:
  - Toma nombre, expansión y número de TCGdex (el nombre en español si la carta es en español).
  - Imagen oficial, en este orden: oficiales/ del lote, reference/singles_oficiales/, la que ya
    tenga la carta en la tienda, TCGdex. A las tuyas les quita el borde blanco y les redondea
    las esquinas. Se publica como img/cartas/<…>-oficial.webp.
  - Con foto: arma el montaje (scripts/montaje.py) y lo guarda como foto real (siempre, aunque sea
    NM barata). Si la carta ya está en la tienda, suma la cantidad y cambia su foto (borra la anterior).
  - Escribe el catálogo inventario/cartas.csv y regenera cartas.js después de cada carta.
Al final deja montajes-revision.jpg en la carpeta del lote para revisar todos de un vistazo.
--solo-montajes: arma los montajes y la hoja de revisión sin tocar el catálogo ni la tienda.
"""
import shutil
import sys
import unicodedata
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agregar_carta as ac  # noqa: E402
import csv_a_cartas as cc  # noqa: E402
import montaje as mj  # noqa: E402
import reconocer as rc  # noqa: E402

EXT_IMAGEN = (".webp", ".png", ".jpg", ".jpeg")
REVISION = "montajes-revision.jpg"


def biblioteca():
    """Carpeta común de oficiales propias (en reference/, no se sube a git)."""
    return ac.RAIZ / "reference" / "singles_oficiales"


def _llave(texto):
    t = unicodedata.normalize("NFD", (texto or "").strip().lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


def campo(fila, *nombres):
    """Valor de la primera columna que coincida (sin importar mayúsculas ni acentos)."""
    por_llave = {_llave(k): v for k, v in fila.items()}
    for n in nombres:
        v = por_llave.get(_llave(n))
        if v:
            return v.strip()
    return ""


def interpretar(texto, tabla_larga, tabla_letra, validos, defecto=None):
    """Idioma/acabado: acepta la palabra completa, la abreviatura o la primera letra."""
    t = (texto or "").strip()
    if not t:
        return defecto
    v = cc.normal(t, tabla_larga)
    if v in validos:
        return v
    v = tabla_letra.get(t[:1].lower()) if len(t) == 1 else None
    return v if v in validos else None


def datos_de_fila(fila):
    """Diccionario con los datos de la fila ya validados. Lanza ValueError si algo no se entiende."""
    card_id = campo(fila, "ID TCGdex", "ID")
    if not card_id or not ac.ID_TCGDEX.match(card_id):
        raise ValueError(f"ID de TCGdex inválido: {card_id!r} (ej. sv07-023)")
    idioma = interpretar(campo(fila, "Idioma"), cc.IDIOMAS, ac.IDIOMAS, set(ac.IDIOMAS.values()))
    if not idioma:
        raise ValueError(f"idioma no reconocido: {campo(fila, 'Idioma')!r}")
    cond_txt = campo(fila, "Condición", "Condicion")
    condicion = ac.condicion(cond_txt) if cond_txt else "NM"
    if not condicion:
        raise ValueError(f"condición no reconocida: {cond_txt!r}")
    acabado = interpretar(campo(fila, "Acabado"), cc.ACABADOS, ac.ACABADOS, set(ac.ACABADOS.values()), "Normal")
    if not acabado:
        raise ValueError(f"acabado no reconocido: {campo(fila, 'Acabado')!r}")
    precio = ac.precio(campo(fila, "Precio", "Precio Venta"))
    if precio is None:
        raise ValueError(f"precio no reconocido: {campo(fila, 'Precio', 'Precio Venta')!r}")
    costo = ac.costo(campo(fila, "Costo"))
    if costo is None:
        raise ValueError(f"costo no reconocido: {campo(fila, 'Costo')!r}")
    cant_txt = campo(fila, "Cantidad")
    cantidad = ac.entero_positivo(cant_txt) if cant_txt else 1
    if not cantidad:
        raise ValueError(f"cantidad no reconocida: {cant_txt!r}")
    return {"id": card_id.lower(), "foto": campo(fila, "Foto"), "idioma": idioma, "condicion": condicion,
            "acabado": acabado, "precio": precio, "costo": costo, "stock": cantidad, "nota": campo(fila, "Nota"),
            "nuevo": cc.verdadero(campo(fila, "Nuevo"))}


def buscar_archivo(carpeta: Path, card_id):
    if not carpeta.is_dir():
        return None
    for f in sorted(carpeta.iterdir()):
        if f.suffix.lower() in EXT_IMAGEN and f.stem.lower() == card_id.lower():
            return f
    return None


def preparar_propia(ruta: Path) -> Image.Image:
    """Oficial que pasó el dueño: sin borde blanco, con esquinas redondeadas y sin margen transparente."""
    img = Image.open(ruta)
    img.load()
    if img.mode != "RGBA" or img.getchannel("A").getextrema()[0] == 255:  # sin transparencia
        img = ac.esquinas_redondeadas(ac.sin_borde_blanco(img.convert("RGB")))
    return ac.sin_margen(img)


def conseguir_oficial(card_id, idioma, lote: Path, fila_existente=None):
    """(imagen RGBA, origen) con origen 'propia', 'tienda' o 'tcgdex'; (None, None) si no hay.
    Las del lote se copian a la biblioteca."""
    propia = buscar_archivo(lote / "oficiales", card_id)
    if propia:
        destino = biblioteca() / propia.name
        if propia.resolve() != destino.resolve():
            destino.parent.mkdir(parents=True, exist_ok=True)
            for vieja in biblioteca().glob(f"{card_id}.*"):  # una sola por ID
                vieja.unlink()
            shutil.copy2(propia, destino)
    else:
        propia = buscar_archivo(biblioteca(), card_id)
    if propia:
        return preparar_propia(propia), "propia"
    actual = (fila_existente or {}).get("Imagen", "")
    if actual.endswith("-oficial.webp") and (ac.RAIZ / actual).is_file():
        return Image.open(ac.RAIZ / actual).convert("RGBA"), "tienda"
    img = rc.imagen_oficial(card_id, (ac.CODIGO_IDIOMA.get(idioma, "en"),))
    return (ac.sin_margen(img), "tcgdex") if img is not None else (None, None)


def carta_de(d, m):
    nombre = m["nombre"]
    if d["idioma"] != "Inglés":
        nombre = rc.nombre_en(m["id"], ac.CODIGO_IDIOMA[d["idioma"]]) or nombre
    return {"nombre": nombre, "expansion": m["expansion"], "numero": rc.numero_coleccion(m),
            "idioma": d["idioma"], "condicion": d["condicion"], "acabado": d["acabado"],
            "precio": d["precio"], "costo": d["costo"], "stock": d["stock"], "nota": d["nota"], "nuevo": d["nuevo"],
            "imagen": "", "fotos": []}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    solo_montajes = "--solo-montajes" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    lote = Path(args[0]).expanduser().resolve()
    hoja = lote / "lote.csv"
    if not hoja.is_file():
        sys.exit(f"No encontré {hoja}. Mira el formato con: ~/.venvs/escaner/bin/python scripts/agregar_lote.py")

    fecha = cc.fecha_actual()  # agregar cartas no cambia "Precios actualizados el…"
    filas, columnas = cc.leer_catalogo()
    por_clave = {cc.clave(cc.carta_de_fila(f)): f for f in filas}
    montajes, fallas, agregadas = [], [], 0
    renglones = [f for f in cc.leer_filas(hoja) if any(f.values())]

    for n, fila in enumerate(renglones, 1):
        etiqueta = campo(fila, "Foto") or campo(fila, "ID TCGdex", "ID") or f"fila {n}"
        print(f"\n[{n}/{len(renglones)}] {etiqueta}")
        try:
            d = datos_de_fila(fila)
            m = ac.carta_por_id(d["id"], [])
            if not m:
                raise ValueError(f"no encontré {d['id']} en TCGdex")
            c = carta_de(d, m)
            print(f"  {c['nombre']}  {c['numero']}  {c['expansion']} · {c['idioma']} · {c['condicion']} · {c['acabado']}")
            existente = por_clave.get(cc.clave(c))
            oficial, origen = conseguir_oficial(d["id"], d["idioma"], lote, existente)
            if oficial is None:
                print("  Sin imagen oficial (ni en oficiales/ ni en TCGdex): tu foto queda como principal.")
            foto = montado = None
            if d["foto"]:
                ruta = lote / d["foto"]
                if not ruta.is_file():
                    raise ValueError(f"no existe la foto {d['foto']}")
                foto = mj.abrir_foto(ruta)
                if oficial is not None:  # la oficial sale girada si la carta se ve girada en la foto
                    montado, oficial = mj.montar(foto, oficial, regresar_oficial=True)
                if montado is None and oficial is not None:
                    print("  No pude ubicar la carta en la foto (¿la oficial es de esta carta?): "
                          "uso la foto completa.")
                if montado is not None:
                    montajes.append(montado)
            if solo_montajes:
                print("  Montaje listo." if montado is not None else "  Sin montaje.")
                continue

            base = ac.nombre_archivo(c, m)

            def hacer_fotos(actual=None, c=c, base=base, oficial=oficial, origen=origen, foto=foto, montado=montado):
                if actual and origen == "tienda":
                    principal = actual
                elif oficial is not None:
                    principal = ac.guardar_foto(oficial, False, base, "-oficial")
                else:
                    principal = None
                propias = []
                if montado is not None:
                    propias.append(ac.guardar_foto(montado, False, base))
                elif foto is not None:
                    propias.append(ac.guardar_foto(foto, False, base))
                if principal:
                    return principal, propias
                return (propias[0], propias[1:]) if propias else ("", [])

            f = ac.guardar_en_catalogo(c, m, filas, por_clave, hacer_fotos,
                                       reemplaza=bool(d["foto"]),
                                       conservar_oficial=origen == "tienda", borrar_viejas=True)
            cc.escribir_catalogo(filas, columnas)
            cc.regenerar_desde_catalogo(fecha)
            agregadas += 1
            print(f"  ✓ {c['nombre']} {c['numero']} ({c['expansion']}) · {c['condicion']} · {c['idioma']}")
            if not f.get("Precio Venta"):
                print("    Sin precio: no se muestra en la tienda hasta que se lo pongas en el catálogo.")
        except Exception as e:  # una fila mala no detiene el lote
            print(f"  ✗ {e}")
            fallas.append(f"{etiqueta}: {e}")

    if montajes:
        mj.hoja_revision(montajes, lote / REVISION)
        print(f"\nRevisa los montajes en: {lote / REVISION}")
    if not solo_montajes:
        print(f"Listo: {agregadas} carta(s). Catálogo: {cc.CATALOGO.relative_to(ac.RAIZ)} · tienda: cartas.js")
    if fallas:
        print(f"\nFaltaron {len(fallas)}:")
        for x in fallas:
            print(f"  - {x}")
        sys.exit(1)


if __name__ == "__main__":
    main()
