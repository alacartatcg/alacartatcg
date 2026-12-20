#!/usr/bin/env python3
"""Reconoce cartas Pokémon TCG a partir de una foto, comparándola con un índice local.

Necesita el entorno del escáner (ver README, sección "Agregar cartas con foto"):
    ~/.venvs/escaner/bin/python scripts/reconocer.py sets            # lista expansiones y su id
    ~/.venvs/escaner/bin/python scripts/reconocer.py indexar me04 sv01
    ~/.venvs/escaner/bin/python scripts/reconocer.py buscar foto.jpg

Cómo funciona:
- "indexar" descarga de TCGdex los datos y las imágenes oficiales de cada expansión y guarda en
  scripts/indice/ un vector por carta (MobileNetV3, en CPU). Se hace una vez por expansión.
  Las imágenes oficiales solo se usan aquí para comparar; no se guardan ni se publican.
- "buscar" recorta la carta de tu foto (OpenCV), la endereza, prueba las 4 rotaciones
  y regresa las cartas más parecidas del índice.
"""
import json
import sys
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
import requests
from PIL import Image

API = "https://api.tcgdex.net/v2"
INDICE = Path(__file__).resolve().parent / "indice"
# Tamaño de la carta recortada: proporción real 63 x 88 mm, suficiente para la foto de la tienda
ANCHO, ALTO = 630, 880

_modelo = None


def _cargar_modelo():
    """MobileNetV3-Small, ligero y en CPU. Se carga solo cuando hace falta."""
    global _modelo
    if _modelo is None:
        import timm
        import torch
        modelo = timm.create_model("mobilenetv3_small_100", pretrained=True, num_classes=0).eval()
        config = timm.data.resolve_model_data_config(modelo)
        transformar = timm.data.create_transform(**config, is_training=False)
        _modelo = (torch, modelo, transformar)
    return _modelo


def vector(img: Image.Image) -> np.ndarray:
    """Vector visual normalizado (para comparar con producto punto = similitud coseno)."""
    torch, modelo, transformar = _cargar_modelo()
    tensor = transformar(img.convert("RGB")).unsqueeze(0)
    with torch.no_grad():
        v = modelo(tensor).squeeze(0).numpy()
    return v / (np.linalg.norm(v) + 1e-8)


# ---------- Recorte ----------

def _ordenar_puntos(pts):
    """Arriba-izquierda, arriba-derecha, abajo-derecha, abajo-izquierda."""
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0], rect[2] = pts[np.argmin(s)], pts[np.argmax(s)]
    d = np.diff(pts, axis=1).ravel()
    rect[1], rect[3] = pts[np.argmin(d)], pts[np.argmax(d)]
    return rect


def recortar_carta(ruta) -> tuple[Image.Image, bool]:
    """Busca el contorno de 4 lados más grande y lo endereza a 630 x 880.

    Regresa (imagen, se_encontro_la_carta). Si no encuentra la carta (foto ya recortada
    o fondo confuso) regresa la foto completa.
    """
    img = cv2.imread(str(ruta))
    if img is None:
        raise FileNotFoundError(f"No pude leer la imagen: {ruta}")
    original = img.copy()
    escala = img.shape[0] / 500.0
    chica = cv2.resize(img, (int(img.shape[1] / escala), 500))

    gris = cv2.GaussianBlur(cv2.cvtColor(chica, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    bordes = cv2.Canny(gris, 50, 150)
    # Cierra huecos del borde (esquinas redondeadas, reflejos de la funda)
    bordes = cv2.dilate(bordes, np.ones((3, 3), np.uint8), iterations=1)
    contornos, _ = cv2.findContours(bordes, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:5]
    area_foto = chica.shape[0] * chica.shape[1]

    puntos = None
    for c in contornos:
        if cv2.contourArea(c) < 0.15 * area_foto:  # muy chico: no es la carta
            break
        aprox = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(aprox) == 4:
            puntos = aprox.reshape(4, 2) * escala
            break

    if puntos is None:
        return Image.fromarray(cv2.cvtColor(original, cv2.COLOR_BGR2RGB)), False

    rect = _ordenar_puntos(puntos.astype("float32"))
    # Si la carta está acostada, gira los puntos para que salga vertical
    ancho = np.linalg.norm(rect[1] - rect[0])
    alto = np.linalg.norm(rect[3] - rect[0])
    if ancho > alto:
        rect = np.roll(rect, -1, axis=0)
    destino = np.array([[0, 0], [ANCHO, 0], [ANCHO, ALTO], [0, ALTO]], dtype="float32")
    M = cv2.getPerspectiveTransform(rect, destino)
    plana = cv2.warpPerspective(original, M, (ANCHO, ALTO))
    return Image.fromarray(cv2.cvtColor(plana, cv2.COLOR_BGR2RGB)), True


# ---------- Índice ----------

def _get(url):
    r = requests.get(url, timeout=20, headers={"User-Agent": "tienda-tcg-escaner/1.0"})
    r.raise_for_status()
    return r.json()


def listar_sets(idioma="en"):
    return _get(f"{API}/{idioma}/sets")


def indexar(set_id):
    """Descarga la expansión de TCGdex y guarda scripts/indice/<set>.npz y <set>.json."""
    datos = _get(f"{API}/en/sets/{set_id}")
    total = (datos.get("cardCount") or {}).get("official") or 0
    cartas = datos.get("cards", [])
    print(f"{datos['name']} ({set_id}): indexando {len(cartas)} cartas…")
    vectores, meta = [], []
    for k, c in enumerate(cartas, 1):
        if not c.get("image"):
            continue
        try:
            r = requests.get(c["image"] + "/low.webp", timeout=15)
            if r.status_code != 200:
                continue
            vectores.append(vector(Image.open(BytesIO(r.content))))
            meta.append({
                "id": c["id"], "localId": c["localId"], "nombre": c["name"],
                "set": set_id, "expansion": datos["name"], "total": total,
            })
        except Exception as e:  # una carta que falla no detiene el índice
            print(f"  Me salté {c.get('id')}: {e}")
        if k % 25 == 0:
            print(f"  {k}/{len(cartas)}")
    if not meta:
        sys.exit(f"No pude indexar ninguna carta de {set_id}.")
    INDICE.mkdir(exist_ok=True)
    np.savez_compressed(INDICE / f"{set_id}.npz", vectores=np.array(vectores, dtype=np.float32))
    (INDICE / f"{set_id}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Listo: {len(meta)} cartas de {datos['name']} en scripts/indice/{set_id}.npz")


def cargar_indice():
    vectores, meta = [], []
    for npz in sorted(INDICE.glob("*.npz")):
        js = npz.with_suffix(".json")
        if js.is_file():
            vectores.append(np.load(npz)["vectores"])
            meta.extend(json.loads(js.read_text(encoding="utf-8")))
    if not meta:
        sys.exit("El índice está vacío. Primero corre: reconocer.py indexar <id de expansión>  (ver: reconocer.py sets)")
    return np.vstack(vectores), meta


def buscar(ruta, top=3, indice=None):
    """Regresa (carta_recortada_en_la_mejor_rotación, se_recortó, [coincidencias])."""
    vectores, meta = indice or cargar_indice()
    carta, recortada = recortar_carta(ruta)
    mejor = None
    for giro in (0, 180, 90, 270):
        img = carta.rotate(giro, expand=True)
        puntajes = vectores @ vector(img)
        if mejor is None or puntajes.max() > mejor[1].max():
            mejor = (img, puntajes)
    img, puntajes = mejor
    orden = np.argsort(puntajes)[::-1][:top]
    return img, recortada, [{**meta[i], "parecido": round(float(puntajes[i]), 3)} for i in orden]


def numero_coleccion(m):
    """'57' + 198 -> '057/198'. Si no es número (TG05, SV001), se deja como viene."""
    local = m["localId"]
    if local.isdigit():
        local = local.zfill(3)
    return f"{local}/{m['total']:03d}" if m.get("total") else local


def nombre_en(card_id, idioma):
    """Nombre de la carta en otro idioma de TCGdex (es, ja…). None si no existe."""
    try:
        return _get(f"{API}/{idioma}/cards/{card_id}").get("name")
    except Exception:
        return None


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in {"sets", "indexar", "buscar"}:
        sys.exit(__doc__)
    orden, args = sys.argv[1], sys.argv[2:]
    if orden == "sets":
        for s in listar_sets():
            print(f"{s['id']:>10}  {s['name']}")
    elif orden == "indexar":
        if not args:
            sys.exit("Indica una o más expansiones, por ejemplo: indexar me04 sv01")
        for set_id in args:
            indexar(set_id)
    else:
        for ruta in args:
            _, recortada, res = buscar(ruta)
            print(f"\n{ruta}{'' if recortada else '  (no encontré el borde; usé la foto completa)'}")
            for m in res:
                print(f"  {m['parecido']:.3f}  {m['nombre']}  {numero_coleccion(m)}  {m['expansion']}  [{m['id']}]")


if __name__ == "__main__":
    main()
