#!/usr/bin/env python3
"""Foto real con fondo de la tienda: la carta en su toploader y base, sobre el marco con el logo.

Uso para probar una foto (agregar_lote.py lo usa solo):
    ~/.venvs/escaner/bin/python scripts/montaje.py foto.HEIC oficial.webp salida.jpg

Cómo funciona:
  1. Ubica la carta en la foto empatando puntos con su imagen oficial (SIFT + homografía), así
     sale el borde exacto aunque la carta tenga borde negro sobre la mesa negra.
  2. Ubica el toploader: parte de las medidas típicas alrededor de la carta (~76 x 100 mm) y
     ajusta cada orilla a la línea brillante del plástico.
  3. Detecta la base de acrílico debajo del toploader (más clara que la mesa).
  4. Pega todo sobre scripts/montaje/fondo.webp: la carta opaca, el plástico gris semitransparente
     según su brillo (el fondo viejo casi no se ve a través) y una sombra suave en la mesa.
Fotos: carta en toploader parada en su base, de frente, sobre una mesa oscura.
"""
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconocer as rc  # noqa: E402

CARPETA = Path(__file__).resolve().parent / "montaje"
FONDO = CARPETA / "fondo.webp"  # 1200 x 1600; se regenera con montaje/generar_fondo.py
MIN_PUNTOS = 80                # puntos buenos para confiar en la homografía
ALTO_TOPLOADER = 905           # px del toploader en el montaje
PISO = 1525                    # y donde apoya la base (la mesa empieza en 1400)

# Toploader en "mm de carta" (la carta mide 63 x 88): izquierda, arriba, derecha, abajo.
# Medido en 9 fotos del dueño; cada orilla se ajusta después a la foto.
TOPLOADER_MM = (-6.2, -8.8, 69.3, 90.6)
_PX_MM = 10                        # resolución de la vista enderezada
_MARCO_MM = (-14, -17, 77, 99)     # zona enderezada alrededor de la carta
_CARTA_MM = np.float32([[0, 0], [63, 0], [63, 88], [0, 88]])


def a_cv(img: Image.Image):
    return cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def abrir_foto(ruta) -> Image.Image:
    """La foto con la orientación del celular (HEIC se convierte a JPG junto al original)."""
    with Image.open(rc.a_jpg(Path(ruta))) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


# ---------- Ubicar ----------

def ubicar_carta(foto: Image.Image, oficial: Image.Image):
    """Esquinas de la carta en la foto (arriba-izq, arriba-der, abajo-der, abajo-izq) o None
    si no hay suficientes puntos en común con la oficial."""
    of = oficial.convert("RGBA")
    plano = Image.new("RGB", of.size, (128, 128, 128))
    plano.paste(of, mask=of.getchannel("A"))
    g1 = cv2.cvtColor(a_cv(plano), cv2.COLOR_BGR2GRAY)
    k = min(1.0, 1600 / max(foto.size))  # SIFT sobre la foto reducida: igual de preciso y más rápido
    g2 = cv2.cvtColor(a_cv(foto.resize((round(foto.width * k), round(foto.height * k)))), cv2.COLOR_BGR2GRAY)
    sift = cv2.SIFT_create(6000)
    k1, d1 = sift.detectAndCompute(g1, None)
    k2, d2 = sift.detectAndCompute(g2, None)
    if d1 is None or d2 is None or len(k1) < 2 or len(k2) < 2:
        return None
    buenos = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.75 * b.distance]
    if len(buenos) < MIN_PUNTOS:
        return None
    src = np.float32([k1[a.queryIdx].pt for a in buenos])
    dst = np.float32([k2[a.trainIdx].pt for a in buenos])
    H, dentro = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
    if H is None or int(dentro.sum()) < MIN_PUNTOS:
        return None
    h, w = g1.shape
    esq = cv2.perspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]])[None], H)[0] / k
    return esq


def _recta(puntos):
    return cv2.fitLine(np.float32(puntos), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()


def _cruce(l1, l2):
    (vx1, vy1, x1, y1), (vx2, vy2, x2, y2) = l1, l2
    t = np.linalg.solve(np.array([[vx1, -vx2], [vy1, -vy2]]), [x2 - x1, y2 - y1])
    return x1 + vx1 * t[0], y1 + vy1 * t[0]


def ubicar_toploader(foto: Image.Image, carta):
    """Esquinas del toploader en la foto, a partir de las de la carta."""
    x0, y0, x1, y1 = _MARCO_MM
    destino = ((_CARTA_MM - [x0, y0]) * _PX_MM).astype(np.float32)
    H = cv2.getPerspectiveTransform(np.float32(carta), destino)
    recta = cv2.warpPerspective(a_cv(foto), H, ((x1 - x0) * _PX_MM, (y1 - y0) * _PX_MM))
    g = cv2.cvtColor(recta, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # Solo las líneas delgadas y brillantes (orillas del plástico)
    lineas = g - cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8)).astype(np.float32)
    lineas = cv2.GaussianBlur(lineas, (3, 3), 0)

    def px(x, y):
        return (x - x0) * _PX_MM, (y - y0) * _PX_MM

    L, T, R, B = TOPLOADER_MM
    ventana = int(4.5 * _PX_MM)
    orillas = {}
    for lado in "LTRB":
        puntos = []
        for t in np.linspace(0.15, 0.85, 8):
            vertical = lado in "LR"
            if vertical:
                cx, cy = px(L if lado == "L" else R, T + (B - T) * t)
                eje = np.arange(int(cx - ventana), int(cx + ventana))
                perfil = lineas[int(cy - 40):int(cy + 40), eje[0]:eje[-1] + 1].mean(0)
            else:
                cx, cy = px(L + (R - L) * t, T if lado == "T" else B)
                eje = np.arange(int(cy - ventana), int(cy + ventana))
                perfil = lineas[eje[0]:eje[-1] + 1, int(cx - 40):int(cx + 40)].mean(1)
            if lado in "LT":  # de afuera hacia adentro
                eje, perfil = eje[::-1], perfil[::-1]
            if perfil.max() < 4:
                continue
            # La línea brillante más de afuera con al menos 45 % de la más fuerte
            pos = eje[np.where(perfil >= 0.45 * perfil.max())[0].max()]
            puntos.append((pos, cy) if vertical else (cx, pos))
        if len(puntos) >= 3:
            orillas[lado] = _recta(puntos)
        else:  # sin líneas claras: la medida típica
            a, b = {"L": (px(L, T), px(L, B)), "R": (px(R, T), px(R, B)),
                    "T": (px(L, T), px(R, T)), "B": (px(L, B), px(R, B))}[lado]
            d = np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))
            orillas[lado] = np.array([d[0], d[1], a[0], a[1]], np.float32)
    esq = np.float32([_cruce(orillas["L"], orillas["T"]), _cruce(orillas["T"], orillas["R"]),
                      _cruce(orillas["R"], orillas["B"]), _cruce(orillas["B"], orillas["L"])])
    return cv2.perspectiveTransform(esq[None], np.linalg.inv(H))[0]


def base_acrilico(rgb: np.ndarray, toploader) -> np.ndarray:
    """Máscara (0/255) de la base de acrílico: lo claro, debajo del toploader, pegado a su orilla."""
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    t = np.asarray(toploader, float)
    bl, br = t[3], t[2]
    cx, ancho = (bl[0] + br[0]) / 2, br[0] - bl[0]
    x0, x1 = int(cx - 0.3 * ancho), int(cx + 0.3 * ancho)
    y0 = int(min(bl[1], br[1]) - 60)
    y1 = min(lum.shape[0], int(max(bl[1], br[1]) + 600))
    mascara = np.zeros(lum.shape, np.uint8)
    if y1 - y0 < 120:
        return mascara
    zona = lum[y0:y1, x0:x1]
    mesa = np.median(lum[y1 - 60:y1, x0:x1])
    m = (zona > mesa + 22).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, etiquetas, datos, _ = cv2.connectedComponentsWithStats(m)
    for i in range(1, n):
        _, y, _, _, area = datos[i]
        if area > 4000 and y < 180:  # pedazos grandes que empiezan junto al toploader
            mascara[y0:y1, x0:x1][etiquetas == i] = 255
    return mascara


def poligono_redondeado(tamano, puntos, radio) -> Image.Image:
    """Máscara de un cuadrilátero con esquinas redondeadas."""
    m = Image.new("L", tamano, 0)
    d = ImageDraw.Draw(m)
    pts = np.asarray(puntos, float)
    centro = pts.mean(0)
    dentro = []
    for i in range(len(pts)):
        p, a, b = pts[i], pts[i - 1], pts[(i + 1) % len(pts)]
        u, v = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p)
        bis = (u + v) / np.linalg.norm(u + v)
        c = p + bis * radio / math.sin(math.acos(np.clip(np.dot(u, v), -1, 1)) / 2)
        dentro.append(c)
        d.ellipse([c[0] - radio, c[1] - radio, c[0] + radio, c[1] + radio], fill=255)
    d.polygon([tuple(c) for c in dentro], fill=255)
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        c1, c2 = dentro[i], dentro[(i + 1) % len(pts)]
        e = (q - p) / np.linalg.norm(q - p)
        n = np.array([e[1], -e[0]])
        if np.dot(n, (p + q) / 2 - centro) < 0:
            n = -n
        d.polygon([tuple(c1), tuple(c2), tuple(c2 + n * radio), tuple(c1 + n * radio)], fill=255)
    return m


# ---------- Montar ----------

def recortar_objeto(foto: Image.Image, carta, toploader) -> Image.Image:
    """Carta + toploader + base, con transparencia (RGBA), recortado a su caja."""
    a = np.asarray(foto.convert("RGB")).astype(np.float32)
    ancho_carta = np.linalg.norm(np.subtract(carta[1], carta[0]))
    m_carta = poligono_redondeado(foto.size, carta, ancho_carta * 0.045)
    m_top = poligono_redondeado(foto.size, toploader, ancho_carta * 0.058)
    m_base = Image.fromarray(base_acrilico(a, toploader))
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    alfa_plastico = np.clip((lum - 70) / 140, 0, 1) * 0.75 + 0.12  # lo oscuro casi transparente
    c = np.asarray(m_carta.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    t = np.asarray(m_top.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    b = np.asarray(m_base.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    alfa = np.maximum(c, np.maximum(t, b) * alfa_plastico)
    gris = np.clip(np.repeat(lum[..., None], 3, 2) * 0.9 + 40, 0, 255)  # plástico gris claro
    rgb = a * c[..., None] + gris * (1 - c[..., None])
    obj = Image.fromarray(np.dstack([rgb, alfa * 255]).astype(np.uint8), "RGBA")
    return obj.crop(obj.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())


def componer(obj: Image.Image, alto_toploader_px: float, fondo: Image.Image = None) -> Image.Image:
    """Pega el objeto sobre el fondo, escalado a ALTO_TOPLOADER y apoyado en la mesa."""
    fondo = (fondo or Image.open(FONDO)).convert("RGBA")
    k = ALTO_TOPLOADER / alto_toploader_px
    obj = obj.resize((round(obj.width * k), round(obj.height * k)), Image.LANCZOS)
    x, y = (fondo.width - obj.width) // 2, PISO - obj.height
    sombra = Image.new("RGBA", fondo.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).ellipse([x + obj.width * 0.25, PISO - 31, x + obj.width * 0.75, PISO + 7],
                                   fill=(70, 45, 20, 90))
    sombra.paste((60, 45, 30, 255), (x + 10, y + 14), obj.getchannel("A").point(lambda v: v * 0.35))
    lienzo = Image.alpha_composite(fondo, sombra.filter(ImageFilter.GaussianBlur(14)))
    lienzo.alpha_composite(obj, (x, y))
    return lienzo.convert("RGB")


def orientar(oficial: Image.Image, carta):
    """Gira la oficial (de 90 en 90 grados) para que quede como se ve la carta en la foto, p. ej.
    una mitad de LEGEND escaneada acostada. Regresa (oficial girada, esquinas en su nuevo orden)."""
    dx, dy = np.subtract(carta[1], carta[0])  # orilla de arriba de la oficial, vista en la foto
    vueltas = int(round(math.atan2(dy, dx) / (math.pi / 2))) % 4  # cuartos de vuelta a la derecha
    if vueltas == 0:
        return oficial, carta
    return oficial.rotate(-90 * vueltas, expand=True), np.roll(np.asarray(carta), vueltas, axis=0)


def montar(foto: Image.Image, oficial: Image.Image, regresar_oficial=False):
    """Montaje listo (RGB 1200 x 1600) o None si no se pudo ubicar la carta.
    Con regresar_oficial, regresa (montaje, oficial orientada como en la foto)."""
    carta = ubicar_carta(foto, oficial)
    if carta is None:
        return (None, oficial) if regresar_oficial else None
    oficial, carta = orientar(oficial, carta)
    top = ubicar_toploader(foto, carta)
    alto = max(top[2][1], top[3][1]) - min(top[0][1], top[1][1])
    res = componer(recortar_objeto(foto, carta, top), alto)
    return (res, oficial) if regresar_oficial else res


def hoja_revision(imagenes, ruta, por_fila=5):
    """Hoja con miniaturas de varios montajes, para revisarlos de un vistazo."""
    if not imagenes:
        return
    w, h = 300, 400
    filas = math.ceil(len(imagenes) / por_fila)
    hoja = Image.new("RGB", (w * min(por_fila, len(imagenes)), h * filas), "white")
    for i, im in enumerate(imagenes):
        hoja.paste(im.resize((w, h)), ((i % por_fila) * w, (i // por_fila) * h))
    hoja.save(ruta, quality=85)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    foto, oficial, salida = sys.argv[1:]
    res = montar(abrir_foto(foto), Image.open(oficial))
    if res is None:
        sys.exit("No pude ubicar la carta: revisa que la oficial sea de esa misma carta.")
    res.save(salida, quality=92)
    print(f"Listo: {salida}")


if __name__ == "__main__":
    main()
