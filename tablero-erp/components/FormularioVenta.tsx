"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import type { Producto } from "../lib/producto";

export default function FormularioVenta({ productos }: { productos: Producto[] }) {
  const router = useRouter();
  const [usuario, setUsuario] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [productoId, setProductoId] = useState("");
  const [sucursal, setSucursal] = useState("Matriz-Ventas");
  const [cantidad, setCantidad] = useState(1);
  const [mensaje, setMensaje] = useState("");
  const [cargando, setCargando] = useState(false);

  async function entrar(e: FormEvent) {
    e.preventDefault();
    setCargando(true);
    setMensaje("");
    const res = await fetch("http://127.0.0.1:8000/login", {
      method: "POST",
      body: new URLSearchParams({ username: usuario, password }),
    });
    setCargando(false);
    if (!res.ok) {
      setMensaje("Usuario o contraseña incorrectos.");
      return;
    }
    const datos = await res.json();
    setToken(datos.access_token);
    setMensaje("Sesión iniciada.");
  }

  async function vender(e: FormEvent) {
    e.preventDefault();
    setCargando(true);
    setMensaje("");
    const res = await fetch("http://127.0.0.1:8000/ventas", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + token,
      },
      body: JSON.stringify({
        producto_id: Number(productoId),
        sucursal,
        cantidad: Number(cantidad),
      }),
    });
    const datos = await res.json();
    setCargando(false);
    if (res.status === 201) {
      setMensaje(`Venta registrada: ${datos.producto_nombre} x ${datos.cantidad} en ${datos.sucursal} - $${datos.total.toFixed(2)}`);
      setCantidad(1);
      router.refresh();
      return;
    }
    if (res.status === 401) {
      setMensaje("Tu sesión expiró o no has iniciado sesión. Entra de nuevo.");
      setToken("");
      return;
    }
    setMensaje(datos.detail ?? "Error al registrar la venta.");
  }

  if (!token) {
    return (
      <section>
        <h2>Iniciar sesión para vender</h2>
        <form onSubmit={entrar}>
          <input value={usuario} onChange={(e) => setUsuario(e.target.value)} placeholder="Usuario" />
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Contraseña" />
          <button type="submit" disabled={cargando}>Entrar</button>
        </form>
        {mensaje && <p>{mensaje}</p>}
      </section>
    );
  }

  return (
    <section>
      <h2>Registrar venta</h2>
      <form onSubmit={vender}>
        <select value={productoId} onChange={(e) => setProductoId(e.target.value)}>
          <option value="">Elige un producto</option>
          {productos.map((p) => (
            <option key={p.id} value={p.id}>
              {p.nombre} (existencia: {p.existencia})
            </option>
          ))}
        </select>
        <select value={sucursal} onChange={(e) => setSucursal(e.target.value)}>
          <option value="Matriz-Ventas">Matriz-Ventas</option>
          <option value="Matriz-Administrativo">Matriz-Administrativo</option>
        </select>
        <input type="number" min={1} value={cantidad} onChange={(e) => setCantidad(Number(e.target.value))} />
        <button type="submit" disabled={cargando || !productoId}>Vender</button>
      </form>
      {mensaje && <p>{mensaje}</p>}
    </section>
  );
}
