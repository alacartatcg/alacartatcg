# Tienda Pokémon TCG (página estática)

## Cómo compran tus clientes
1. Pulsan **Agregar al pedido** en cada producto que quieren (con − / + cambian la cantidad; no deja pedir más de tu stock).
2. Abajo aparece **Tu pedido** con el total. Ahí pulsan **Pedir por WhatsApp**.
3. Te llega un solo mensaje con la lista, las cantidades y el subtotal (el envío va como "por cotizar"). Tú confirmas disponibilidad, envío y pago.

También pueden ordenar por precio o novedades y marcar **Solo disponibles**. Los agotados siempre salen al final.

## Detalle de cada producto
Al tocar un producto se abre una ventana con foto grande, descripción, lo que incluye, precio y stock. Cada producto tiene su enlace, por ejemplo `https://TU-USUARIO.github.io/tienda-tcg/#no-012` (el número es el "No." de la ficha). Dentro de la ventana está el botón **Copiar enlace de este producto** para compartirlo.

Para llenarlo, en `admin.html` (o en `productos.js`) cada producto tiene:
- **Descripción**: el texto de la ventana. Los que dicen "…aquí." son marcadores: cámbialos por el tuyo.
- **Incluye**: una lista, por ejemplo `["9 sobres", "65 micas"]`. Si la dejas vacía no se muestra.
- **Fotos extra**: tus fotos reales (`["img/etb-real-1.jpg", "img/etb-real-2.jpg"]`). La foto principal (`imagen`) sale primero y las demás aparecen como miniaturas.

Ojo: si cambias el orden de los productos en `productos.js`, los enlaces `#no-012` apuntarán a otro producto.

## Cómo editar (fácil): panel de administración
Abre **`admin.html`** (con doble clic en tu computadora, o en `https://TU-USUARIO.github.io/tienda-tcg/admin.html`).
Ahí puedes agregar, editar, duplicar, borrar y ordenar productos, subir o bajar el stock con + / −, y cambiar los datos de la tienda.
Cuando termines, pulsa **Copiar código** y pégalo en `productos.js` en GitHub (lápiz ✏️ → borrar todo → pegar → Commit changes), o usa **Descargar productos.js** y súbelo reemplazando el anterior. Al guardar, GitHub te pide hacerlo en una rama con PR: sigue los pasos de [Para actualizar después](#para-actualizar-después).
Tus cambios se guardan solos en ese navegador mientras trabajas, pero la tienda no cambia hasta que subes el archivo.

## Cómo editar (a mano)
Todo lo que cambia está en **`productos.js`**:
- `CONFIG`: nombre de la tienda, eslogan y tu número de WhatsApp (con código de país, ej. `5214421234567`).
- `PRODUCTOS`: copia y pega un bloque `{ ... }` por cada producto. Ajusta nombre, precio, stock y foto.

Las fotos van en una carpeta `img/` (créala) y las referencias así: `imagen: "img/etb-1.jpg"`.

## Cartas sueltas (singles)
Las cartas sueltas salen en la pestaña **Cartas sueltas** y están en **`cartas.js`** (si está vacío, la pestaña no aparece). El pedido es uno solo: el cliente puede juntar producto sellado y cartas en el mismo mensaje.

Lo más fácil es llevarlas en una hoja aparte de tu Google Sheet con estas columnas:
`Carta`, `Expansión`, `Número`, `Idioma`, `Condición`, `Acabado`, `Cantidad`, `Precio Venta`
y, opcionales, `Imagen`, `Fotos` (separadas con `|`, por ejemplo el reverso), `Nota` y `Nuevo`.
- Condición: `NM`, `LP`, `MP`, `HP` o `DMG`. Acabado: `Normal`, `Holo` o `Reverse`.
- `Costo` (lo que te costó cada pieza) y otras columnas tuyas, como ubicación, no se publican.
- Una carta sin precio se guarda, pero **no se muestra en la tienda** hasta que le pongas precio.

### Catálogo de cartas (`inventario/cartas.csv`)
Es la lista maestra de tus cartas, y `cartas.js` (lo que ve la tienda) se genera desde ella.
- El escáner (`agregar_carta.py`) lo actualiza solo: agrega la carta o suma la cantidad si ya la tenías.
- Para cambiar precios o cantidades, edita el CSV (con Excel, Numbers o importándolo en Google Sheets) y corre:
  `python3 scripts/csv_a_cartas.py`
  Eso reescribe `cartas.js` y pone la fecha de hoy en "Precios actualizados el…".
- `Costo`: lo que te costó cada pieza. Los scripts de carga lo preguntan (Enter lo deja vacío); si sumas piezas a una carta que ya tenías, guarda el promedio. **No se publica**.
- Puedes agregarle tus propias columnas (ubicación, dónde la compraste…): se conservan y **no se publican**.
- Columnas extra que llena el escáner: `ID TCGdex` (por ejemplo `me04-091`) y `Agregada` (fecha).
- **No se sube a GitHub** (está en `.gitignore`, porque el repo es público), así que respáldalo: súbelo a Google Drive o impórtalo en tu Google Sheet.

Si prefieres trabajar en Google Sheets: **Archivo → Importar** el CSV, edita ahí y, para regresar, **Archivo → Descargar → CSV** y guárdalo como `inventario/cartas.csv` (o corre `python3 scripts/csv_a_cartas.py ruta/al/archivo.csv`).
Si una fila no trae foto o nota, se conserva la que ya tenía en `cartas.js`.

Fotos de cartas: guárdalas en `img/cartas/` en WebP (~800 px), con nombres cortos, por ejemplo `img/cartas/cr-057-pikachu.webp`. Usa fotos tuyas de la carta real.

El enlace de cada carta (`#carta-…`) se arma con expansión, número, idioma, condición y acabado, así que no cambia si reordenas la hoja.

### Agregar cartas con foto (escáner)
Con una foto de la carta, el escáner la recorta, la endereza, la reconoce y te pregunta solo lo que no se ve en la foto (idioma, condición, acabado, precio, costo y cantidad).

Una sola vez, instala el entorno:
```
python3 -m venv ~/.venvs/escaner
~/.venvs/escaner/bin/pip install -r scripts/requirements-escaner.txt
```
Y descarga el índice de las expansiones que vendes (una vez por expansión, tarda un par de minutos):
```
~/.venvs/escaner/bin/python scripts/reconocer.py sets            # lista de expansiones y su id (me04 = Chaos Rising)
~/.venvs/escaner/bin/python scripts/reconocer.py indexar me04 me06
```
Para agregar cartas:
```
~/.venvs/escaner/bin/python scripts/agregar_carta.py carpeta-de-fotos/
```
- Por cada foto te muestra las 3 cartas más parecidas; eliges con Enter (la primera), 2, 3, `m` (la escribes a mano) o `s` (saltar).
- El nombre sale en el idioma de la carta cuando TCGdex lo tiene (por ejemplo "Nido Ball" en español).
- Si hay `pika.jpg` y `pika-reverso.jpg`, el reverso se agrega como segunda foto.
- Guarda tu foto en `img/cartas/` (WebP, ~800 px), anota la carta en el catálogo `inventario/cartas.csv` (si ya la tenías, suma la cantidad) y regenera `cartas.js`.
- **Cartas baratas, una por una y sin foto:** `~/.venvs/escaner/bin/python scripts/agregar_barata.py sv07-023` (o `sv07 23`). Baja la imagen oficial, pregunta idioma, condición, acabado, precio, costo y cantidad, y repite tus respuestas en la siguiente carta (Enter en blanco termina).
- **Foto con fondo decorado o en toploader** (el recorte automático se confunde): `--sin-recorte` guarda tu foto completa como foto real y te pide el ID de la carta en TCGdex (por ejemplo `mep-039`; si la foto se llama `mep-039.jpg`, lo toma de ahí). Si la carta ya está en el catálogo, cambia sus fotos y conserva precio y cantidad (te pregunta si quieres sumar piezas).
- **Imagen oficial propia**, para cartas que TCGdex no trae con imagen (varias promos `mep`): `--oficial oficial.png`, una foto a la vez. Se le quita el margen transparente.
```
~/.venvs/escaner/bin/python scripts/agregar_carta.py foto.jpg --sin-recorte --oficial oficial.png
```
- Las fotos nuevas se guardan con nombre nuevo (`-2`, `-3`), así el navegador no muestra la versión vieja en caché. Las anteriores quedan sin usar y el script te dice cuáles puedes borrar.
- El precio lo puedes dejar vacío (Enter) y ponerlo después en el catálogo; sin precio la carta no se muestra.

### Lote de cartas en toploader, con foto de fondo de la tienda
Para cargar varias cartas de una vez, sin preguntas, con la foto real "bonita" (la carta en su toploader sobre el marco con el logo):
1. Junta en una carpeta las fotos (carta en toploader parada en su base, de frente, sobre la mesa oscura).
2. Crea ahí `lote.csv`:
   ```
   Foto,ID TCGdex,Idioma,Condición,Acabado,Precio,Cantidad
   IMG_8937.HEIC,30th-c-008,Inglés,NM,Holo,400,1
   ,sv07-023,es,NM,Normal,15,3
   ```
   Columnas opcionales: `Costo` (por pieza, privado), `Nota` y `Nuevo`. Sin `Foto` se carga solo con la imagen oficial.
3. Si TCGdex no tiene la imagen oficial de alguna, ponla en `oficiales/` dentro de la carpeta, con el ID como nombre (`oficiales/svp-175.webp`). Se guarda una copia en `reference/singles_oficiales/` y en lotes futuros ya no hace falta.
4. Corre:
   ```
   ~/.venvs/escaner/bin/python scripts/agregar_lote.py reference/singles/batch3/
   ```
   Al final revisa `montajes-revision.jpg` en la carpeta. Para ver los montajes antes de cargar nada, agrega `--solo-montajes`.
   Si una carta ya estaba en la tienda, suma la cantidad y cambia su foto (la anterior se borra).

Consejos de foto: frente de la carta sobre un fondo liso que contraste (mesa oscura), toda la carta dentro de la foto, sin reflejos fuertes. Las fotos HEIC del iPhone se convierten solas a JPG (junto al original, que se conserva). Las cartas japonesas de expansiones solo de Japón no están en el índice: usa `m`.

Las imágenes oficiales solo se usan en tu computadora para comparar (`scripts/indice/`, no se sube); en la tienda solo se ven tus fotos.

La fecha "Precios actualizados el…" del producto sellado está en `CONFIG.actualizado` de `productos.js` (también en `admin.html`).

## Cómo publicarla en GitHub Pages (gratis)
1. Crea una cuenta en https://github.com si no tienes.
2. Botón **New repository** → nombre, por ejemplo `tienda-tcg` → **Public** → Create.
3. En el repositorio: **Add file → Upload files** y sube `index.html`, `styles.css`, `productos.js`, `cartas.js`, `robots.txt`, `sitemap.xml` (y la carpeta `img/` con tus fotos). Haz clic en **Commit changes**.
4. Ve a **Settings → Pages**. En *Source* elige **Deploy from a branch**, rama **main**, carpeta **/ (root)** y guarda.
5. En 1 o 2 minutos tu página estará en `https://TU-USUARIO.github.io/tienda-tcg/`.

## Vista previa al compartir el enlace (WhatsApp, Facebook)
1. En `index.html`, cambia `TU-USUARIO` y `tienda-tcg` por los tuyos en las líneas `canonical`, `og:url`, `og:image` y `twitter:image` (direcciones completas con `https://`). Haz lo mismo en `robots.txt` y `sitemap.xml`.
2. Cambia también el nombre de tu tienda en `<title>`, `og:site_name` y `og:title`.
3. Sube `og-image.png` junto con los demás archivos. Puedes reemplazarla por una imagen tuya de 1200x630 con el mismo nombre.
4. WhatsApp y Facebook guardan la vista previa en memoria. Si compartiste el enlace antes de este cambio, prueba en https://developers.facebook.com/tools/debug/ y pulsa "Volver a extraer" para actualizarla.

## Código QR para imprimir
1. Sube también `qr.html` y `qrcode.js`.
2. Abre `https://TU-USUARIO.github.io/tienda-tcg/qr.html`. La dirección de tu página aparece sola.
3. Pulsa **Descargar QR (PNG)** o **Imprimir tarjeta**.
4. Prueba el QR con tu celular antes de imprimir muchos. Imprímelo de al menos 3 x 3 cm.

## Aparecer en Google
1. Ya publicada, entra a https://search.google.com/search-console y agrega tu página (opción **Prefijo de la URL**).
2. En **Sitemaps** escribe `sitemap.xml` y envía.
3. Opcional: prueba tu página en https://search.google.com/test/rich-results para ver que Google lee tus productos, precios y stock.
Google tarda de unos días a unas semanas en mostrarla.

## Para actualizar después
`main` está protegida: ningún cambio llega a la página sin pasar por un PR con las revisiones en verde. Para cambiar stock o precios desde GitHub:
1. Abre `productos.js` en GitHub, pulsa el lápiz ✏️ y haz tus cambios.
2. Pulsa **Commit changes…**, elige **Create a new branch for this commit and start a pull request** y confirma con **Propose changes**, luego **Create pull request**.
3. Espera el ✅ de la revisión `tests` (menos de un minuto). Si sale ❌, abre **Details**: el mensaje dice qué producto o campo corregir. Corrígelo en la misma rama y se vuelve a revisar solo.
4. Pulsa **Merge pull request** → **Confirm merge**. La página se actualiza sola en uno o dos minutos.

## Revisiones automáticas (tests)
Cada vez que abres un PR, GitHub corre las revisiones de la carpeta `tests/` (pestaña **Checks** del PR: ✅ todo bien, ❌ algo se rompió). Revisan que `productos.js` y `cartas.js` estén bien escritos (precios, stock, fotos que sí existen, sin productos repetidos), que los scripts de CSV funcionen y que la tienda siga funcionando en un navegador: filtros, orden, pedido, mensaje de WhatsApp, detalle y panel de administración.

Para correrlas en tu computadora antes de subir cambios:
```
python3 -m unittest discover tests                        # datos y scripts (rápido)
~/.venvs/playwright/bin/python -m unittest discover tests # todo, incluido el navegador
~/.venvs/escaner/bin/python -m unittest tests.test_agregar_carta tests.test_montaje  # escáner y montajes
```
Si una revisión falla, el mensaje dice qué producto o qué archivo revisar.

## Nota
En el plan gratuito de GitHub, Pages requiere que el repositorio sea público.
