"use client";

import { useState } from "react";
import type { Producto } from "../lib/producto";
import ProductosTabla from "./ProductosTabla";

export default function BuscadorProductos({ productos }: { productos: Producto[] }) {
  const [texto, setTexto] = useState("");

  const filtrados = productos.filter((p) =>
    p.nombre.toLowerCase().includes(texto.toLowerCase())
  );

  return (
    <div>
      <input
        type="text"
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        placeholder="Buscar producto..."
        className="border p-2 mb-4 w-full"
      />
      <ProductosTabla productos={filtrados} />
    </div>
  );
}
