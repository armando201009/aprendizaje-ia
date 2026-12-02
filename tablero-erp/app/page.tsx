import type { Producto } from "../lib/producto";
import BuscadorProductos from "../components/BuscadorProductos";

async function getProductos(): Promise<Producto[]> {
  const res = await fetch("http://127.0.0.1:8000/productos", { cache: "no-store" });
  if (!res.ok) {
    throw new Error("No se pudo cargar los productos");
  }
  return res.json();
}

export default async function Home() {
  const productos = await getProductos();

  return (
    <main className="p-8">
      <h1 className="text-2xl font-bold mb-4">Tablero ERP — Productos</h1>
      <BuscadorProductos productos={productos} />
    </main>
  );
}
