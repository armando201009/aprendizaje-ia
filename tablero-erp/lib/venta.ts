export interface Venta {
  id: number;
  producto_id: number;
  producto_nombre: string;
  sucursal: string;
  cantidad: number;
  precio_unitario: number;
  total: number;
  fecha: string;
}
