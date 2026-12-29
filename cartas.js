// ============================================================
//  CARTAS SUELTAS (singles)
//  Se ven en la pestaña "Cartas sueltas" de la tienda.
//  Lo normal es generar este archivo desde tu hoja de Google Sheets con:
//      python3 scripts/csv_a_cartas.py cartas.csv
//  pero también lo puedes editar a mano.
// ============================================================

// Fecha en que revisaste los precios (año-mes-día). Se muestra como "Precios actualizados el…".
const CARTAS_ACTUALIZADO = "2026-12-27";

// Cada carta es un bloque entre llaves { }.
//  - numero: el número de colección impreso en la carta, por ejemplo "057/165"
//  - idioma: Español, Inglés, Japonés…
//  - condicion: NM (casi perfecta), LP (poco uso), MP (uso moderado), HP (mucho uso), DMG (dañada)
//  - acabado: Normal, Holo o Reverse
//  - precio: en pesos. Si es 0 (sin precio todavía), la carta NO se muestra en la tienda.
//  - stock: cuántas tienes de esa misma carta en esa condición e idioma (0 = "Agotado")
//  - imagen: foto del frente, por ejemplo "img/cartas/cr-057-pikachu.webp"
//  - fotos: fotos extra para el detalle (por ejemplo el reverso)
//  - nota: comentario de la condición, por ejemplo "Marca ligera en la esquina". Opcional.
//  - nuevo: true muestra la etiqueta "¡Nuevo!"
const CARTAS = [
  // ---------- Ascended Heroes ----------
  {
    nombre: "Mega Froslass ex",
    expansion: "Ascended Heroes",
    numero: "265/217",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 100,
    stock: 1,
    imagen: "img/cartas/me02-5-265-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },
  {
    nombre: "Mega Lucario ex",
    expansion: "Ascended Heroes",
    numero: "113/217",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 25,
    stock: 1,
    imagen: "img/cartas/me02-5-113-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },
  {
    nombre: "Mega Scrafty ex",
    expansion: "Ascended Heroes",
    numero: "270/217",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 55,
    stock: 1,
    imagen: "img/cartas/me02-5-270-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },

  // ---------- SVP Black Star Promos ----------
  {
    nombre: "Kyogre ex",
    expansion: "SVP Black Star Promos",
    numero: "178/225",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 25,
    stock: 1,
    imagen: "img/cartas/svp-178-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },

  // ---------- 30th Celebration ----------
  {
    nombre: "Chandelure",
    expansion: "30th Celebration",
    numero: "137/128",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 30,
    stock: 1,
    imagen: "img/cartas/30th-137-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: true,
  },
  {
    nombre: "Drifloon",
    expansion: "30th Celebration",
    numero: "136/128",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 30,
    stock: 1,
    imagen: "img/cartas/30th-136-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },
  {
    nombre: "Scraggy",
    expansion: "30th Celebration",
    numero: "140/128",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 20,
    stock: 1,
    imagen: "img/cartas/30th-140-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },
  {
    nombre: "Toxtricity",
    expansion: "30th Celebration",
    numero: "134/128",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 25,
    stock: 2,
    imagen: "img/cartas/30th-134-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },
  {
    nombre: "Moltres",
    expansion: "30th Celebration",
    numero: "130/128",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 45,
    stock: 1,
    imagen: "img/cartas/30th-130-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },

  // ---------- Mega Evolution ----------
  {
    nombre: "Mega Manectric ex",
    expansion: "Mega Evolution",
    numero: "158/132",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 50,
    stock: 1,
    imagen: "img/cartas/mega-evolution-158-132-en-nm-holo-oficial.webp",
    fotos: [],
    nota: "",
    nuevo: false,
  },

  // ---------- MEP Black Star Promos ----------
  {
    nombre: "Umbreon ex",
    expansion: "MEP Black Star Promos",
    numero: "110",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 1050,
    stock: 1,
    imagen: "img/cartas/mep-110-en-nm-holo-oficial.webp",
    fotos: ["img/cartas/mep-110-en-nm-holo.webp"],
    nota: "",
    nuevo: true,
  },
  {
    nombre: "Squirtle",
    expansion: "MEP Black Star Promos",
    numero: "039",
    idioma: "Inglés",
    condicion: "NM",
    acabado: "Holo",
    precio: 450,
    stock: 1,
    imagen: "img/cartas/mep-039-en-nm-holo-oficial.webp",
    fotos: ["img/cartas/mep-039-en-nm-holo.webp"],
    nota: "Se guarda en toploader.",
    nuevo: false,
  },
];
