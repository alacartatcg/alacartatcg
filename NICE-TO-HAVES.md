# Nice to haves (ideas pendientes, no implementadas)

Ideas que se discutieron y quedaron fuera por ahora. Ya están hechos: carrito por WhatsApp, ordenar por precio/novedades, "Solo disponibles" y SEO básico (ver `CLAUDE.md`).
Reglas que se mantienen: todo estático (HTML + CSS + JS, sin build ni backend), estilo "cuaderno de coleccionista", textos en español de México.

## Para vender más
- **Enlace directo por producto** (`#no-012`): compartir una carta o sobre específico por WhatsApp o Instagram.

## Para que te encuentren
- **Enlaces a Instagram/TikTok** en el pie de página (probablemente como campos nuevos en `CONFIG`).
- **Registrar el sitio en Google Search Console**: se hace después de publicar (también está en los pendientes de `CLAUDE.md`).
- **Dominio propio**.

## Para el dueño
- **Importar y exportar CSV desde `admin.html`**: complementa `scripts/csv_a_productos.py`.
- **Banner de aviso o promociones**, configurable en `CONFIG` (ej. "Envíos los viernes", "2 sobres por $X"). Es la alternativa recomendada a poner anuncios.
- **Fecha de "actualizado el…"**, para que el cliente sepa que el stock está al día.
- **Varias fotos por producto**: útil para cartas graduadas o con detalles. Implica cambiar `imagen` por una lista, y actualizar `generarArchivo()`, el formulario de `admin.html` y `scripts/csv_a_productos.py`.

## Pulido visual
- Tarjetas más grandes.
- Vista ampliada de la foto al tocarla.
- Color de botón distinto.

## Descartado
- **Anuncios de terceros (AdSense u otros)**: dan muy poco ingreso con poco tráfico, sacan al cliente de la tienda, rompen el diseño, restan confianza y piden aprobación, política de privacidad y aviso de cookies. Solo tendría sentido con miles de visitas al mes por contenido, que es otro negocio.
  Si se quiere más alcance: anuncios pagados en Facebook/Instagram que lleven a la tienda, o promociones propias con el banner.
