# Tienda Pokémon TCG (página estática)

## Cómo editar (fácil): panel de administración
Abre **`admin.html`** (con doble clic en tu computadora, o en `https://TU-USUARIO.github.io/tienda-tcg/admin.html`).
Ahí puedes agregar, editar, duplicar, borrar y ordenar productos, subir o bajar el stock con + / −, y cambiar los datos de la tienda.
Cuando termines, pulsa **Copiar código** y pégalo en `productos.js` en GitHub (lápiz ✏️ → borrar todo → pegar → Commit changes), o usa **Descargar productos.js** y súbelo reemplazando el anterior.
Tus cambios se guardan solos en ese navegador mientras trabajas, pero la tienda no cambia hasta que subes el archivo.

## Cómo editar (a mano)
Todo lo que cambia está en **`productos.js`**:
- `CONFIG`: nombre de la tienda, eslogan y tu número de WhatsApp (con código de país, ej. `5214421234567`).
- `PRODUCTOS`: copia y pega un bloque `{ ... }` por cada producto. Ajusta nombre, precio, stock y foto.

Las fotos van en una carpeta `img/` (créala) y las referencias así: `imagen: "img/etb-1.jpg"`.

## Cómo publicarla en GitHub Pages (gratis)
1. Crea una cuenta en https://github.com si no tienes.
2. Botón **New repository** → nombre, por ejemplo `tienda-tcg` → **Public** → Create.
3. En el repositorio: **Add file → Upload files** y sube `index.html`, `styles.css`, `productos.js` (y la carpeta `img/` con tus fotos). Haz clic en **Commit changes**.
4. Ve a **Settings → Pages**. En *Source* elige **Deploy from a branch**, rama **main**, carpeta **/ (root)** y guarda.
5. En 1 o 2 minutos tu página estará en `https://TU-USUARIO.github.io/tienda-tcg/`.

## Vista previa al compartir el enlace (WhatsApp, Facebook)
1. En `index.html`, cambia `TU-USUARIO` y `tienda-tcg` por los tuyos en las 3 líneas `og:url`, `og:image` y `twitter:image` (direcciones completas con `https://`).
2. Cambia también el nombre de tu tienda en `og:site_name` y `og:title`.
3. Sube `og-image.png` junto con los demás archivos. Puedes reemplazarla por una imagen tuya de 1200x630 con el mismo nombre.
4. WhatsApp y Facebook guardan la vista previa en memoria. Si compartiste el enlace antes de este cambio, prueba en https://developers.facebook.com/tools/debug/ y pulsa "Volver a extraer" para actualizarla.

## Código QR para imprimir
1. Sube también `qr.html` y `qrcode.js`.
2. Abre `https://TU-USUARIO.github.io/tienda-tcg/qr.html`. La dirección de tu página aparece sola.
3. Pulsa **Descargar QR (PNG)** o **Imprimir tarjeta**.
4. Prueba el QR con tu celular antes de imprimir muchos. Imprímelo de al menos 3 x 3 cm.

## Para actualizar después
Abre `productos.js` en GitHub, pulsa el lápiz ✏️, cambia stock o precios y haz **Commit changes**. La página se actualiza sola en uno o dos minutos.

## Nota
En el plan gratuito de GitHub, Pages requiere que el repositorio sea público.
