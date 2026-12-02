interface Producto {
  id: number;
  nombre: string;
  precio: number;
  existencia: number;
}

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
      <table className="w-full border-collapse">
        <thead>
          <tr>
            <th className="border p-2 text-left">Producto</th>
            <th className="border p-2 text-left">Precio</th>
            <th className="border p-2 text-left">Existencia</th>
          </tr>
        </thead>
        <tbody>
          {productos.map((p) => (
            <tr key={p.id}>
              <td className="border p-2">{p.nombre}</td>
              <td className="border p-2">{`$${p.precio.toFixed(2)}`}</td>
              <td className="border p-2">{p.existencia}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
