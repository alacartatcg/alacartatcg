#!/usr/bin/env python3
"""Agrega cartas baratas a la tienda, de una en una y sin foto.

Uso:
    ~/.venvs/escaner/bin/python scripts/agregar_barata.py              # te pide cada carta
    ~/.venvs/escaner/bin/python scripts/agregar_barata.py sv07-023     # la primera ya viene dada

La carta se indica con su ID de TCGdex ("sv07-023", "mep-039") o con "set número" ("sv07 23").
Los IDs de las expansiones salen de: scripts/reconocer.py sets

Por cada carta:
  1. Busca la carta en TCGdex y descarga su imagen oficial (sin margen transparente).
  2. Pregunta idioma, condición, acabado, precio y cantidad. Lo que contestes se queda como
     valor por defecto en la siguiente carta (Enter = repetir), para cargar varias seguidas.
  3. La anota en inventario/cartas.csv (si ya la tenías, suma la cantidad y actualiza el precio)
     y regenera cartas.js.

No usa tu foto: para cartas baratas y NM basta la oficial. Si la carta no es NM o es cara,
usa mejor scripts/agregar_carta.py con la foto (el cliente querrá ver el estado).
Termina con Enter en blanco cuando te pida la siguiente carta.
"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agregar_carta as ac  # noqa: E402
import csv_a_cartas as cc  # noqa: E402
import reconocer as rc  # noqa: E402


def encontrar(texto):
    """'sv07-023' o 'sv07 23' -> datos de la carta en TCGdex (None si no existe)."""
    partes = texto.strip().lower().replace("/", " ").split()
    if len(partes) == 1 and "-" in partes[0]:
        candidatos = [partes[0]]
    elif len(partes) == 2:
        set_id, numero = partes
        candidatos = [f"{set_id}-{numero.zfill(3)}", f"{set_id}-{numero}"]
    else:
        return None
    for card_id in dict.fromkeys(candidatos):
        m = ac.carta_por_id(card_id, [])
        if m:
            return m
    return None


def main():
    pendiente = " ".join(sys.argv[1:]).strip()
    fecha = cc.fecha_actual()  # agregar cartas no cambia "Precios actualizados el…"
    filas, columnas = cc.leer_catalogo()
    por_clave = {cc.clave(cc.carta_de_fila(f)): f for f in filas}
    ultimo = {"idioma": "e", "condicion": "NM", "acabado": "n"}
    agregadas = 0

    while True:
        texto = pendiente or input("\nCarta (ID como sv07-023, o 'set número'; Enter = terminar): ").strip()
        pendiente = ""
        if not texto:
            break
        m = encontrar(texto)
        if not m:
            print("  No encontré esa carta en TCGdex. Revisa el ID (reconocer.py sets lista las expansiones).")
            continue
        print(f"  {m['nombre']}  {rc.numero_coleccion(m)}  {m['expansion']}")

        idioma = ac.preguntar("Idioma (e = Español, i = Inglés, j = Japonés)", ultimo["idioma"], ac.opcion(ac.IDIOMAS))
        nombre = m["nombre"]
        if idioma != "Inglés":
            nombre = rc.nombre_en(m["id"], ac.CODIGO_IDIOMA[idioma]) or nombre
        c = {
            "nombre": nombre,
            "expansion": m["expansion"],
            "numero": rc.numero_coleccion(m),
            "idioma": idioma,
            "condicion": ac.preguntar("Condición (NM, LP, MP, HP, DMG)", ultimo["condicion"], ac.condicion),
            "acabado": ac.preguntar("Acabado (n = Normal, h = Holo, r = Reverse)", ultimo["acabado"], ac.opcion(ac.ACABADOS)),
            "precio": ac.preguntar("Precio en MXN (Enter = ponerlo después; no se publica sin precio)", "", ac.precio),
            "stock": ac.preguntar("Cantidad", 1, ac.entero_positivo),
            "nota": "",
            "nuevo": False,
            "imagen": "",
            "fotos": [],
        }
        if c["condicion"] != "NM":
            c["nota"] = ac.preguntar("Nota de condición (opcional)", "")
        ultimo = {"idioma": next(k for k, v in ac.IDIOMAS.items() if v == idioma),
                  "condicion": c["condicion"],
                  "acabado": next(k for k, v in ac.ACABADOS.items() if v == c["acabado"])}

        k = cc.clave(c)
        if k in por_clave:
            f = por_clave[k]
            f["Cantidad"] = str(int(cc.numero(f.get("Cantidad")) or 0) + c["stock"])
            if c["precio"]:
                f["Precio Venta"] = str(c["precio"])
            if c["nota"]:
                f["Nota"] = c["nota"]
            if not f.get("ID TCGdex"):
                f["ID TCGdex"] = m["id"]
            if not f.get("Imagen"):
                f["Imagen"] = ac.guardar_oficial(m["id"], idioma, ac.nombre_archivo(c, m)) or ""
            print(f"  Ya la tenías: ahora hay {f['Cantidad']}"
                  f"{', a ' + f['Precio Venta'] if f.get('Precio Venta') else ', sin precio'}.")
        else:
            c["imagen"] = ac.guardar_oficial(m["id"], idioma, ac.nombre_archivo(c, m)) or ""
            f = cc.fila_de_carta(c)
            f["ID TCGdex"] = m["id"]
            f["Agregada"] = datetime.date.today().isoformat()
            filas.append(f)
            por_clave[k] = f
        if not f.get("Imagen"):
            print("  TCGdex no tiene imagen de esta carta: se verá el marcador 🎴 hasta que le pongas una "
                  "(scripts/agregar_carta.py con tu foto).")
        if ac.necesita_foto_real(c["condicion"], c["precio"]):
            print("  Aviso: no es NM o cuesta más de "
                  f"{ac.PRECIO_FOTO_REAL} MXN; conviene agregarle tu foto con scripts/agregar_carta.py.")

        # Se guarda después de cada carta, por si cortas a la mitad
        cc.escribir_catalogo(filas, columnas)
        cc.regenerar_desde_catalogo(fecha)
        agregadas += 1
        print(f"  ✓ {c['nombre']} {c['numero']} ({c['expansion']}) · {c['condicion']} · {c['idioma']}")
        if not f.get("Precio Venta"):
            print("    Sin precio: no se muestra en la tienda hasta que se lo pongas en el catálogo.")

    print(f"\nListo: {agregadas} carta(s). Catálogo: {cc.CATALOGO.relative_to(ac.RAIZ)} · tienda: cartas.js")


if __name__ == "__main__":
    main()
