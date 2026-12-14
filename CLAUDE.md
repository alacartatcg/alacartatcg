# Tienda Pokémon TCG (sitio estático)

Catálogo de producto Pokémon TCG en venta, pensado para publicarse en **GitHub Pages**. Sin build, sin dependencias, sin backend: HTML + CSS + JS puro. Los pedidos se hacen por **WhatsApp**: el cliente arma un pedido con varios productos y se manda en un solo mensaje prellenado.

El dueño es de México: idioma español (es-MX), moneda MXN, textos en español.

## Archivos
- `index.html`: página principal. Renderiza el catálogo leyendo `productos.js`. Incluye buscador, filtros por categoría, orden (destacados, precio ↑/↓, novedades), casilla "Solo disponibles", carrito por WhatsApp, ventana de detalle por producto, metaetiquetas Open Graph/Twitter, `canonical` y datos estructurados schema.org (JSON-LD `Store` + `ItemList` de `Product`, generados en JS desde `PRODUCTOS`).
- `robots.txt` y `sitemap.xml`: para buscadores; usan la URL de marcador `TU-USUARIO`/`tienda-tcg`. `robots.txt` no bloquea `admin.html`/`qr.html` a propósito: tienen `noindex` y Google necesita poder leerlas para respetarlo.
- `styles.css`: estilo "cuaderno de coleccionista" (ver Decisiones). Variables en `:root` (los nombres `--bg`, `--card`, `--text`, `--accent`, etc. también los usan `admin.html` y `qr.html`). Responsive, rejilla `auto-fill`. Las tres páginas envuelven encabezado y contenido en `<div class="hoja">`.
- `productos.js`: **única fuente de datos**. `CONFIG` (tienda, eslogan, whatsapp, moneda, notaEntrega) y `PRODUCTOS` (nombre, detalle, categoria, precio, stock, imagen, nuevo y, opcionales para el detalle, descripcion, contenido, fotos). El dueño edita solo este archivo para cambiar precios/stock.
- `admin.html`: panel para editar CONFIG y PRODUCTOS sin código (`noindex`). Lee `productos.js`, guarda un borrador en `localStorage` (`tcg-admin-borrador`) y genera un `productos.js` nuevo para descargar o copiar; no escribe en GitHub. Si se agregan campos a los productos, actualizar también `generarArchivo()`, el formulario del panel y `scripts/csv_a_productos.py`.
- `qr.html`: herramienta para generar e imprimir el QR de la tienda (descarga PNG o imprime tarjeta). Usa `qrcode.js`. Tiene `noindex`.
- `qrcode.js`: librería `qrcode-generator` 2.0.4 (MIT, Kazuhiko Arase), copiada localmente a propósito para no depender de CDN.
- `og-image.png`: imagen 1200x630 para la vista previa al compartir en WhatsApp/Facebook. Generada con HTML + Playwright en el mismo estilo de cuaderno; es un diseño genérico con marcador de nombre.
- `scripts/csv_a_productos.py`: convierte el CSV del inventario (Google Sheets) en `productos.js`; conserva `CONFIG` y, por producto (nombre + expansión), la imagen, la descripción, el contenido y las fotos ya escritas. Agrupa el resultado con comentarios por expansión. Columnas opcionales: Imagen, Nuevo (solo los marcados con "si" salen como nuevos; no se conserva la marca anterior), Filtro, Descripción, Contenido, Fotos (listas separadas con `|`).
- `NICE-TO-HAVES.md`: ideas pendientes y descartadas, con notas de qué archivos tocaría cada una.
- `README.md`: instrucciones para el dueño (editar, publicar en Pages, vista previa, QR).

## Decisiones tomadas
- Estilo visual: "cuaderno de coleccionista", tomado de `reference/visual_style_reference.pdf` (panel "Poncho-wearing Pikachu"). Hoja de papel crema cuadriculada (`#f4f0e6`) sobre marco verde oscuro (`#1e2b23`), tinta `#1b2a1f`, etiquetas en óxido `#a24f3f`. Fuentes de Google Fonts (el dueño lo aprobó): Fraunces (títulos en cursiva gruesa y texto), IBM Plex Mono (etiquetas en mayúsculas, botones), Caveat (notas a mano: nota de entrega, "¡Nuevo!", "Últimas N piezas"). Cada producto es una ficha con "No. 001", foto enmarcada y filas etiqueta ——— valor (Precio, Stock). Sin texto decorativo en japonés (el dueño lo rechazó). Antes era claro y limpio con acento rojo.
- Contacto: solo WhatsApp. Sin pagos en línea.
- Carrito ("Tu pedido"): cada ficha tiene "Agregar al pedido" y luego un control − N + con tope en `stock`. Se guarda en `localStorage` (`tcg-carrito`) con clave `nombre|detalle` (no la posición), y al cargar se limpian productos que ya no existen y cantidades mayores al stock. Barra fija abajo + `<dialog>` con lista, subtotal y "Pedir por WhatsApp", que manda un solo mensaje con todas las líneas, el subtotal y "Envío: por cotizar". Flujo explicado en la página: bloque "Cómo pedir" (3 pasos) bajo el encabezado, aviso de que se abre WhatsApp y nota en el panel. Pagos aceptados: transferencia, efectivo en entrega personal y Mercado Pago (comisión si es con tarjeta de crédito). El envío se cotiza por WhatsApp; el total de la página no lo incluye. En la ficha, al llegar al tope de stock se lee "En tu pedido · máximo disponible".
- Detalle de producto: ventana (`<dialog id="detalle">`) en la misma página, no una página aparte (se descartaron `producto.html` y páginas generadas por script para no añadir archivos ni paso de build). Se abre al tocar la ficha (título, foto o cualquier parte que no sea un botón) y cambia la URL a `#no-012` (el mismo número de la ficha), así se puede compartir una pieza y el botón "atrás" la cierra; abrir un enlace `#no-012` la abre directo. Muestra galería (`imagen` + `fotos`), `descripcion`, `contenido` ("Incluye"), precio/stock, "Agregar al pedido" y "Copiar enlace". Los textos de `descripcion` que terminan en "aquí." son marcadores: se ven en la tienda, pero no se mandan a Google (JSON-LD). Sin SEO por producto (no hay páginas separadas); si algún día se quiere, la opción es generar páginas con un script.
- Imágenes: carpeta `img/` con fotos en WebP (~800 px de ancho, <150 KB, con transparencia) y nombres cortos en minúsculas (`30th-upc-night.webp`). La foto oficial va en `imagen` y las reales en `fotos`. Los PNG originales (pesados, ~85 MB) están en `reference/originales/`, ignorada en `.gitignore`: no se suben. Para optimizar fotos nuevas se usa Pillow (`im.thumbnail((800, 1100))` y guardar WebP calidad 82). En `styles.css` las fotos usan `object-fit: contain` con `position: absolute; inset: 0` dentro del marco; con `height: 100%` el navegador recortaba las verticales. Varios productos aún no tienen foto (se ve 🎴).
- Orden: "Destacados" (por defecto) pone primero los productos con `nuevo: true`, luego el orden de `productos.js`; las otras opciones son precio ↑/↓ (se quitó "Novedades primero" por ser igual). Los agotados siempre van al final, con cualquier orden. El "No. 001" es la posición en `productos.js` y no cambia al ordenar.
- Catálogo: lista editable en `productos.js` (no HTML fijo).
- Stock: `stock <= 0` muestra "Agotado" y deshabilita el botón; `stock === 1` muestra "Última pieza"; cualquier otra cantidad disponible muestra "Disponible" (ya no hay "Últimas N piezas").
- Logo (en prueba): el encabezado usa el símbolo `img/logo/logo2.webp` (carta con campana, recortada con fondo transparente desde `reference/originales/logo/logo2.jpeg`) junto al `<h1>` en texto, dentro de `<div class="marca">`. La versión anterior con el nombre incluido es `img/logo/logo.webp` (desde `reference/originales/logo/logo.jpeg`).
- Sin imagen de producto se muestra un marcador 🎴; si una imagen falla al cargar, vuelve al marcador.
- Mantener todo estático y simple: no introducir frameworks ni paso de build salvo que el dueño lo pida.
- No usar logos oficiales ni imágenes con derechos de autor de Pokémon. El pie de página aclara que la tienda es independiente.

## Publicación
Publicado el 2026-12-13 en GitHub Pages: repo público `alacartatcg/alacartatcg` (rama `main`, carpeta raíz), URL `https://alacartatcg.github.io/alacartatcg/`. `canonical`, Open Graph, `robots.txt` y `sitemap.xml` ya usan esa URL (en `README.md` y `qr.html` quedan `TU-USUARIO/tienda-tcg` como texto de ejemplo, a propósito). El WhatsApp ya está en `productos.js` (`5214411004314`) y se probó que abre el chat. Para subir cambios: `git push` (los cambios aparecen en 1 o 2 minutos).

Git: este repo usa la cuenta `alacartatcg` y el correo noreply de GitHub (`368756686+alacartatcg@users.noreply.github.com`), configurados solo en este repo. No usar el correo del trabajo. Antes de hacer push, revisar con `gh auth status` que la cuenta activa sea `alacartatcg` (`gh auth switch --user alacartatcg`).

## Pendientes / placeholders que el dueño debe llenar
1. `productos.js`: quedan textos "Nombre de la colección aquí". Usuario de redes sugerido `alacartatcg.mx` (falta confirmar en IMPI).
2. Fotos: el ETB Español de Delta Reign usa la foto en inglés; si consigues la española, cámbiala en `productos.js`.
3. Abrir `/qr.html` en la URL real, descargar el QR y probarlo con un celular antes de imprimir (mínimo 3x3 cm).
4. Forzar la vista previa de WhatsApp/Facebook en https://developers.facebook.com/tools/debug/ ("Volver a extraer").
5. Registrar el sitio en Google Search Console, enviar `sitemap.xml` y revisar los datos de producto con https://search.google.com/test/rich-results.

## Ideas pendientes
Las ideas que se discutieron y no se implementaron (enlaces a redes, dominio propio, enlace directo por producto, CSV en `admin.html`, banner de promociones, varias fotos, pulido visual) están en [`NICE-TO-HAVES.md`](NICE-TO-HAVES.md), junto con lo que se descartó (anuncios de terceros) y por qué. Al implementar una, quitarla de ese archivo.

## Verificación hecha
- Página probada con Playwright en escritorio (1100 px) y móvil (390 px), sin errores de consola.
- Carrito, orden, "Solo disponibles" y JSON-LD probados con Playwright (incluye tope de stock, persistencia al recargar, limpieza de carrito viejo, agotados al final y mensaje de WhatsApp decodificado).
- Detalle probado con Playwright en escritorio y móvil: abrir por título/foto, `#no-003` directo, atrás/adelante/Esc/fondo, galería con foto rota, agregar al pedido desde el detalle y copiar enlace. `scripts/csv_a_productos.py` probado conservando imagen, descripción, contenido y fotos. Fotos completas (sin recorte) probadas con Playwright en el detalle; Playwright está en `~/.venvs/playwright` (usar `~/.venvs/playwright/bin/python`).
- QR probado: se decodificó con OpenCV y coincidió con la URL de entrada.
- No se pudo probar la vista previa real en WhatsApp/Facebook (requiere el sitio ya publicado).

## Notas para trabajar en el repo
- Para ver el sitio localmente: `python3 -m http.server 8000` en la carpeta y abrir `http://localhost:8000`. Abrir `index.html` con doble clic también funciona.
- Si se cambian precios o stock, solo se toca `productos.js`.
- Al editar copy en español, mantener tono cercano y claro, sin tecnicismos.
