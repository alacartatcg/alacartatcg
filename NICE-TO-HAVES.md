# Nice to haves (ideas pendientes, no implementadas)

Ideas que se discutieron y quedaron fuera por ahora. Ya están hechos: carrito por WhatsApp, ordenar por precio y nuevos primero, "Solo disponibles", SEO básico y detalle de producto con enlace directo y varias fotos (ver `CLAUDE.md`).
Reglas que se mantienen: todo estático (HTML + CSS + JS, sin build ni backend), estilo "cuaderno de coleccionista", textos en español de México.

## Para que te encuentren
- **Páginas HTML reales por producto** (generadas con un script), para que cada producto salga en Google. Hoy el detalle es una ventana con `#no-012`, que Google no indexa por separado. Implica un paso de build, contrario a la regla de "solo editar `productos.js`".
- **Enlaces a Instagram/TikTok** en el pie de página (probablemente como campos nuevos en `CONFIG`).
- **Explicar el servicio de buzón en la página** (acumular compras y pagar un solo envío; 30 días de guarda): hoy solo está en el post de Instagram. Podría ser un bloque junto a "Cómo pedir" en `index.html` o una línea en la nota de entrega de `CONFIG`. Antes hay que actualizar `notaEntrega` ("solo Querétaro") y decidir si el plazo corre desde la primera o la última compra.
- **Registrar el sitio en Google Search Console**: se hace después de publicar (también está en los pendientes de `CLAUDE.md`).
- **Dominio propio**: en proceso. Elegido `alacartatcg.com` en Porkbun ($11.81 USD/año, renueva igual); falta confirmar la compra. Pasos para conectarlo y archivos a tocar en `CLAUDE.md` (sección "Dominio propio"). Al terminar, quitar esta línea.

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

## Ventas tipo "claim" (apartado de cartas)
Idea tomada de otra tienda (Dojo Vault): ventas de un día donde la carta pasa a "en tratos" al darle "Pedir", nadie más puede comprarla, y si no se paga en un plazo (ej. hasta el día siguiente) se libera sola. Al pagar, el dueño la marca como "agotado" y le llega un aviso por WhatsApp con los datos.
- **Viabilidad**: técnicamente alta, pero necesita estado compartido en tiempo real, o sea un backend. GitHub Pages no lo permite y hoy el estado vive en `localStorage` y en `productos.js`/`cartas.js`.
- **Opción 1 (manual, sin backend)**: el pedido ya llega por WhatsApp; el dueño pone `stock: 0` y hace push. Mejora mínima: un campo `apartada` en `cartas.js` que muestre "En tratos" en la ficha (tocaría `index.html`, `scripts/csv_a_cartas.py` y `agregar_carta.py`). Riesgo: dos personas pueden pedir la misma carta.
- **Opción 2 (backend gratuito ligero)**: Firebase/Firestore o Supabase guardando por carta `disponible`, `en tratos`, `pagada` y `vence`. Requiere reserva atómica, expiración revisada al leer, validar el carrito al pedir y un panel protegido para marcar "pagado". Rompe "sin backend"; el repo es público, así que las llaves quedarían visibles y hay que proteger con reglas de seguridad y un límite por dispositivo.
- **Opción 3 (réplica completa)**: cuentas, historial, concepto de transferencia y aviso automático. No se recomienda para el tamaño actual.
- **Pendiente de decidir**: volumen esperado de pedidos simultáneos; con eso se elige entre la opción 1 y la 2.

## Fotos
- **Mover la optimización de fotos a un script** (`scripts/`) para convertir los PNG de `reference/originales/` a WebP; hoy se hace a mano con Pillow.
- **Fotos que faltan** de varios productos (ver `CLAUDE.md`).

## Pulido visual
- Tarjetas más grandes.
- Vista ampliada de la foto al tocarla.
- Color de botón distinto.

## Contenido para Instagram (ideas de posts)
Estilo cuaderno, 1080x1350, texto del post en español de México; se arman en `reference/instagram/` (ver `CLAUDE.md`). Ya hecho: carrusel de presentación y post del servicio de buzón (aún sin publicar).
- **Para vender**: "Carta de la semana" (pieza única, sin precio en la imagen); **"Nuevo en la tienda"** (carrusel de 4 a 6 piezas, el más fácil de repetir cada semana; se apoya en `nuevo: true`); abrir un ETB y mostrar lo que trae (reel); "Cartas desde $10" para quien empieza.
- **Para generar confianza**: **cómo leemos la condición de una carta** (NM/LP/MP/HP/DMG con ejemplos, carrusel educativo); foto oficial vs. foto real; "ETB vs. Booster Bundle: ¿cuál conviene?"; detrás de la tienda (cómo se escanea, protege y empaca).
- **Servicio de buzón**: post ya hecho; antes de publicarlo, actualizar `notaEntrega` ("solo Querétaro").
- **Reel "Cómo pedir en 30 segundos"**: pantalla grabada del flujo de pedido (opciones y límites en `CLAUDE.md`). Falta decidir si se simula con Playwright o lo graba el dueño.
- **Interacción**: encuesta de historias ("¿cuál prefieres?"), "Pídenos lo que buscas" (indica demanda y lleva a WhatsApp), repostear el "mejor pull" de clientes.
- **Orden sugerido para empezar**: (1) Nuevo en la tienda, (2) Cómo leemos la condición, (3) Servicio de buzón.

## Descartado
- **Anuncios de terceros (AdSense u otros)**: dan muy poco ingreso con poco tráfico, sacan al cliente de la tienda, rompen el diseño, restan confianza y piden aprobación, política de privacidad y aviso de cookies. Solo tendría sentido con miles de visitas al mes por contenido, que es otro negocio.
  Si se quiere más alcance: anuncios pagados en Facebook/Instagram que lleven a la tienda, o promociones propias con el banner.
