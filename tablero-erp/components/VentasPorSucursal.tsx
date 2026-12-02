import type { Venta } from "../lib/venta";

export default function VentasPorSucursal({ ventas }: { ventas: Venta[] }) {
  const porSucursal = ventas.reduce<Record<string, number>>((acc, v) => {
    acc[v.sucursal] = (acc[v.sucursal] ?? 0) + v.total;
    return acc;
  }, {});

  return (
    <section>
      <h2>Ventas por sucursal</h2>
      <table>
        <thead>
          <tr>
            <th>Sucursal</th>
            <th>Total vendido</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(porSucursal).map(([sucursal, total]) => (
            <tr key={sucursal}>
              <td>{sucursal}</td>
              <td>${total.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Ventas recientes</h3>
      <table>
        <thead>
          <tr>
            <th>Producto</th>
            <th>Sucursal</th>
            <th>Cantidad</th>
            <th>Total</th>
            <th>Fecha</th>
          </tr>
        </thead>
        <tbody>
          {ventas.map((v) => (
            <tr key={v.id}>
              <td>{v.producto_nombre}</td>
              <td>{v.sucursal}</td>
              <td>{v.cantidad}</td>
              <td>${v.total.toFixed(2)}</td>
              <td>{new Date(v.fecha).toLocaleString("es-MX")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
