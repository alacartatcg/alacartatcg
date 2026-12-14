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
  // ---------- Chaos Rising ----------
  {
    nombre: "Elite Trainer Box",
    detalle: "Chaos Rising",
    categoria: "Elite Trainer Box",
    precio: 1200,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Booster Blister",
    detalle: "Chaos Rising",
    categoria: "Blisters",
    precio: 350,
    stock: 1,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Micas ETB",
    detalle: "Chaos Rising",
    categoria: "Accesorios",
    precio: 70,
    stock: 1,
    imagen: "",
    nuevo: false,
  },

  // ---------- Ascended Heroes ----------
  {
    nombre: "Booster Bundle",
    detalle: "Ascended Heroes",
    categoria: "Booster Bundle",
    precio: 1300,
    stock: 1,
    imagen: "",
    nuevo: false,
  },

  // ---------- Pitch Black ----------
  {
    nombre: "Elite Trainer Box",
    detalle: "Pitch Black",
    categoria: "Elite Trainer Box",
    precio: 1200,
    stock: 3,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Booster Bundle",
    detalle: "Pitch Black",
    categoria: "Booster Bundle",
    precio: 700,
    stock: 1,
    imagen: "",
    nuevo: false,
  },

  // ---------- 30th Anniversary ----------
  {
    nombre: "Elite Trainer Box",
    detalle: "30th Anniversary",
    categoria: "Elite Trainer Box",
    precio: 1600,
    stock: 1,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Figure Collection Mew",
    detalle: "30th Anniversary",
    categoria: "Colecciones",
    precio: 1200,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Figure Collection Mewtwo",
    detalle: "30th Anniversary",
    categoria: "Colecciones",
    precio: 1200,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Binder Collection",
    detalle: "30th Anniversary",
    categoria: "Colecciones",
    precio: 1050,
    stock: 1,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Booster Bundle",
    detalle: "30th Anniversary",
    categoria: "Booster Bundle",
    precio: 800,
    stock: 1,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Sylveon ex Box",
    detalle: "30th Anniversary",
    categoria: "Colecciones",
    precio: 650,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Poster Collection",
    detalle: "30th Anniversary",
    categoria: "Colecciones",
    precio: 500,
    stock: 1,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Tech Sticker Collection Lucario",
    detalle: "30th Anniversary",
    categoria: "Colecciones",
    precio: 450,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Mini Tin Greninja",
    detalle: "30th Anniversary",
    categoria: "Mini Tins",
    precio: 400,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
  {
    nombre: "Mini Tin Lapras",
    detalle: "30th Anniversary",
    categoria: "Mini Tins",
    precio: 350,
    stock: 2,
    imagen: "",
    nuevo: false,
  },
];
