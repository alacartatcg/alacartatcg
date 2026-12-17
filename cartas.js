// ============================================================
//  CARTAS SUELTAS (singles)
//  Se ven en la pestaña "Cartas sueltas" de la tienda.
//  Lo normal es generar este archivo desde tu hoja de Google Sheets con:
//      python3 scripts/csv_a_cartas.py cartas.csv
//  pero también lo puedes editar a mano.
// ============================================================

// Fecha en que revisaste los precios (año-mes-día). Se muestra como "Precios actualizados el…".
const CARTAS_ACTUALIZADO = "2026-12-17";

// Cada carta es un bloque entre llaves { }.
//  - numero: el número de colección impreso en la carta, por ejemplo "057/165"
//  - idioma: Español, Inglés, Japonés…
//  - condicion: NM (casi perfecta), LP (poco uso), MP (uso moderado), HP (mucho uso), DMG (dañada)
//  - acabado: Normal, Holo o Reverse
//  - stock: cuántas tienes de esa misma carta en esa condición e idioma (0 = "Agotado")
//  - imagen: foto del frente, por ejemplo "img/cartas/cr-057-pikachu.webp"
//  - fotos: fotos extra para el detalle (por ejemplo el reverso)
//  - nota: comentario de la condición, por ejemplo "Marca ligera en la esquina". Opcional.
//  - nuevo: true muestra la etiqueta "¡Nuevo!"
//  EJEMPLOS: reemplázalos por tus cartas antes de publicar.
const CARTAS = [
  {
    nombre: "Pikachu ex",
    expansion: "Ejemplo",
    numero: "057/165",
    idioma: "Español",
    condicion: "NM",
    acabado: "Holo",
    precio: 450,
    stock: 1,
    imagen: "",
    fotos: [],
    nota: "",
    nuevo: true,
  },
  {
    nombre: "Charmander",
    expansion: "Ejemplo",
    numero: "004/165",
    idioma: "Inglés",
    condicion: "LP",
    acabado: "Reverse",
    precio: 25,
    stock: 3,
    imagen: "",
    fotos: [],
    nota: "Ligero desgaste en las orillas.",
    nuevo: false,
  },
  {
    nombre: "Bulbasaur",
    expansion: "Ejemplo",
    numero: "001/165",
    idioma: "Español",
    condicion: "NM",
    acabado: "Normal",
    precio: 5,
    stock: 0,
    imagen: "",
    fotos: [],
    nota: "",
    nuevo: false,
  },
];
