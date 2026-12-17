# Nice to haves (ideas pendientes, no implementadas)

Ideas que se discutieron y quedaron fuera por ahora. Ya están hechos: carrito por WhatsApp, ordenar por precio y nuevos primero, "Solo disponibles", SEO básico y detalle de producto con enlace directo y varias fotos (ver `CLAUDE.md`).
Reglas que se mantienen: todo estático (HTML + CSS + JS, sin build ni backend), estilo "cuaderno de coleccionista", textos en español de México.

## Para que te encuentren
- **Páginas HTML reales por producto** (generadas con un script), para que cada producto salga en Google. Hoy el detalle es una ventana con `#no-012`, que Google no indexa por separado. Implica un paso de build, contrario a la regla de "solo editar `productos.js`".
- **Enlaces a Instagram/TikTok** en el pie de página (probablemente como campos nuevos en `CONFIG`).
- **Registrar el sitio en Google Search Console**: se hace después de publicar (también está en los pendientes de `CLAUDE.md`).
- **Dominio propio**.

## Para el dueño
- **Importar y exportar CSV desde `admin.html`**: complementa `scripts/csv_a_productos.py`.
- **Banner de aviso o promociones**, configurable en `CONFIG` (ej. "Envíos los viernes", "2 sobres por $X"). Es la alternativa recomendada a poner anuncios.
- **Fecha de "actualizado el…"**, para que el cliente sepa que el stock está al día.

## Cartas sueltas
- **Paginar o "Ver más"** en la pestaña de cartas si pasan de unos cientos (hoy se pintan todas, con fotos en carga diferida). Toca `pintar()` en `index.html`.
- **Editar cartas en `admin.html`**: hoy solo se generan desde la hoja con `scripts/csv_a_cartas.py`.
- **Base de datos** para el inventario de cartas (el dueño lo mencionó para después). Rompería la regla de "todo estático" salvo que se siga exportando a `cartas.js`.
- **Gradeadas** (PSA/CGC/Beckett + calificación): campos nuevos en `cartas.js`, el script y la ficha.
- **Rareza** como filtro (campo opcional `rareza`), si se empieza a llevar en la hoja.

## Fotos
- **Mover la optimización de fotos a un script** (`scripts/`) para convertir los PNG de `reference/originales/` a WebP; hoy se hace a mano con Pillow.
- **Fotos que faltan** de varios productos (ver `CLAUDE.md`).

## Pulido visual
- Tarjetas más grandes.
- Vista ampliada de la foto al tocarla.
- Color de botón distinto.

## Descartado
- **Anuncios de terceros (AdSense u otros)**: dan muy poco ingreso con poco tráfico, sacan al cliente de la tienda, rompen el diseño, restan confianza y piden aprobación, política de privacidad y aviso de cookies. Solo tendría sentido con miles de visitas al mes por contenido, que es otro negocio.
  Si se quiere más alcance: anuncios pagados en Facebook/Instagram que lleven a la tienda, o promociones propias con el banner.
