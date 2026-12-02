import type { Producto } from "../lib/producto";

export default function ProductosTabla({ productos }: { productos: Producto[] }) {
  return (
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
  );
}
