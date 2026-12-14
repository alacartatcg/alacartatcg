// ============================================================
//  AQUÍ EDITAS TODO LO QUE CAMBIA: datos de la tienda y productos
//  No necesitas tocar index.html ni styles.css
//  Tip: también puedes editarlo con admin.html sin tocar código
// ============================================================

const CONFIG = {
  tienda: "Mi Tienda TCG",
  eslogan: "Producto sellado y cartas Pokémon TCG disponibles para entrega inmediata",
  // Número de WhatsApp con código de país, sin + ni espacios (México: 52 + 10 dígitos)
  whatsapp: "5214411004314",
  moneda: "MXN",
  notaEntrega: "Envíos a todo México · Entrega personal por acuerdo",
};

// Cada producto es un bloque entre llaves { }.
//  - categoria: usa el mismo texto en varios productos para que se agrupen en los filtros
//  - stock: cuántas piezas tienes (0 = "Agotado", el botón se desactiva)
//  - imagen: ruta a tu foto, por ejemplo "img/etb-1.jpg". Si la dejas vacía se muestra un recuadro genérico.
//  - nuevo: true muestra una etiqueta "Nuevo"
const PRODUCTOS = [
  {
    nombre: "Elite Trainer Box 30th",
    detalle: "Nombre de la colección aquí · Español",
    categoria: "Elite Trainer Box",
    precio: 1600,
    stock: 1,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Booster Bundle (6 sobres)",
    detalle: "Nombre de la colección aquí · Español",
    categoria: "Booster Bundle",
    precio: 550,
    stock: 5,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Sobre individual",
    detalle: "Nombre de la colección aquí · Español",
    categoria: "Sobres",
    precio: 99,
    stock: 20,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Caja de refuerzos (36 sobres)",
    detalle: "Nombre de la colección aquí · Español",
    categoria: "Booster Box",
    precio: 3400,
    stock: 0,
    imagen: "",
    nuevo: false,
  },
];
