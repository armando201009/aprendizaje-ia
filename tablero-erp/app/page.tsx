import BuscadorProductos from "../components/BuscadorProductos";
import FormularioVenta from "../components/FormularioVenta";
import VentasPorSucursal from "../components/VentasPorSucursal";
import type { Producto } from "../lib/producto";
import type { Venta } from "../lib/venta";

export default async function Home() {
  const [resProductos, resVentas] = await Promise.all([
    fetch("http://127.0.0.1:8000/productos", { cache: "no-store" }),
    fetch("http://127.0.0.1:8000/ventas", { cache: "no-store" }),
  ]);
  const productos: Producto[] = await resProductos.json();
  const ventas: Venta[] = await resVentas.json();

  return (
    <main>
      <h1>Tablero ERP — Productos</h1>
      <BuscadorProductos productos={productos} />
      <FormularioVenta productos={productos} />
      <VentasPorSucursal ventas={ventas} />
    </main>
  );
}
