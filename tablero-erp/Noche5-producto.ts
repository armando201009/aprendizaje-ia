// Noche 5 — Bloque 1: TypeScript desde cero (21:00–21:50, lunes 30-nov-2026)
// Archivo de arranque para la clase. NO es la solución terminada:
// tiene huecos (TODO) para que Armando los complete tecleando en la clase.
// Basado en su API real de la Fase 1: GET/POST /productos devuelve
// id, nombre, precio, existencia (ver Noche3-Pytest-Alembic.md).

// 1. El tipo Producto: igual que el modelo de su API (models.py).
//    id es number, nombre es string, precio y existencia son number.
interface Producto {
  id: number;
  nombre: string;
  precio: number;
  existencia: number;
}

// 2. Para crear un producto (POST /productos) todavía no hay id:
//    es el mismo tipo sin el campo id.
type ProductoCrear = Omit<Producto, "id">;

// 3. Genérico: la API envuelve sus respuestas. ApiRespuesta<T> sirve
//    para Producto, para Producto[] o para lo que venga después.
interface ApiRespuesta<T> {
  datos: T;
  total: number;
}

// 4. Ejercicio A — completar: una función que recibe un Producto y
//    devuelve true si hay que avisar que se va a acabar (existencia < 5).
//    TODO: escribir el cuerpo (comparar p.existencia con 5).
function porAgotarse(p: Producto): boolean {
  return p.existencia < 5;
}

// 5. Ejercicio B — completar: tipar la lista que devuelve GET /productos.
//    TODO: agregar la anotación de tipo a `lista` (pista: arreglo de Producto).
const lista: Producto[] = [
  { id: 1, nombre: "Cemento", precio: 185, existencia: 40 },
  { id: 2, nombre: "Tubo PVC", precio: 150, existencia: 10 },
];

// 6. Para verificar en la clase: este archivo se revisa dentro del
//    proyecto Next.js del Bloque 2 (ahí ya viene TypeScript).
//    `npx tsc --noEmit` desde la carpeta del proyecto.
//    No correr `npx tsc` solo: sin TypeScript instalado pide descargarlo.
