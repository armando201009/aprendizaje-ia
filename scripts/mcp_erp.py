import csv
import json
import urllib.request

from mcp.server.mcpserver import MCPServer

API = "http://127.0.0.1:8000"

mcp = MCPServer("erp")


def _get(ruta: str):
    with urllib.request.urlopen(f"{API}{ruta}", timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


@mcp.tool()
def consultar_existencias(nombre: str = "") -> str:
    """Consulta productos del ERP con precio y existencia.
    Si se da un nombre, filtra por coincidencia parcial (ej. 'varilla')."""
    productos = _get("/productos")
    if nombre:
        productos = [p for p in productos if nombre.lower() in p["nombre"].lower()]
    if not productos:
        return "Sin productos que coincidan."
    return "\n".join(
        f"{p['nombre']}: ${p['precio']:.2f}, existencia {p['existencia']}"
        for p in productos
    )


@mcp.tool()
def productos_por_agotarse() -> str:
    """Lista los productos del ERP con existencia en 0."""
    productos = [p for p in _get("/productos") if p["existencia"] == 0]
    if not productos:
        return "Ningún producto en 0."
    return "\n".join(f"{p['nombre']}: existencia 0" for p in productos)


@mcp.tool()
def ventas_por_sucursal(sucursal: str = "") -> str:
    """Ventas recientes del ERP, con filtro opcional por sucursal
    (ej. 'Matriz-Ventas'). Devuelve el total y el detalle."""
    ventas = _get("/ventas")
    if sucursal:
        ventas = [v for v in ventas if v.get("sucursal", "").lower() == sucursal.lower()]
    total = sum(v.get("total", 0) for v in ventas)
    detalle = "\n".join(
        f"{v.get('sucursal', '?')}: ${v.get('total', 0):.2f}" for v in ventas
    )
    return f"Total: ${total:.2f}\n{detalle}"


@mcp.tool()
def leer_notas() -> str:
    """Lee las notas registradas en notas_agente.txt."""
    try:
        with open("notas_agente.txt", encoding="utf-8") as f:
            contenido = f.read().strip()
    except FileNotFoundError:
        return "Sin notas registradas."
    return contenido or "Sin notas registradas."


@mcp.tool()
def registrar_nota(texto: str) -> str:
    """Registra una nota en el archivo local notas_agente.txt.
    Es una herramienta de ESCRITURA: modifica un archivo."""
    with open("notas_agente.txt", "a", encoding="utf-8") as f:
        f.write(texto.strip() + "\n")
    return f"Nota registrada: {texto.strip()}"


@mcp.tool()
def generar_reporte(sucursal: str = "") -> str:
    """Genera el archivo reporte_ventas.csv con las ventas del ERP,
    con filtro opcional por sucursal (ej. 'Matriz-Ventas').
    Es una herramienta de ESCRITURA: crea un archivo."""
    ventas = _get("/ventas")
    if sucursal:
        ventas = [v for v in ventas if v.get("sucursal", "").lower() == sucursal.lower()]
    total = sum(v.get("total", 0) for v in ventas)
    with open("reporte_ventas.csv", "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.writer(f)
        escritor.writerow(["sucursal", "total"])
        for v in ventas:
            escritor.writerow([v.get("sucursal", "?"), f"{v.get('total', 0):.2f}"])
        escritor.writerow(["TOTAL", f"{total:.2f}"])
    return f"Reporte generado: reporte_ventas.csv ({len(ventas)} ventas, total ${total:.2f})"


if __name__ == "__main__":
    mcp.run()
