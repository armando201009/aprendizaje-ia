from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import engine, get_db
from models import Producto, Venta, Cliente
from auth import USUARIO_DEMO, verificar_password, crear_token_acceso, obtener_usuario_actual

app = FastAPI(title="ERP Satélite API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProductoCrear(BaseModel):
    nombre: str
    precio: float
    existencia: int = 0

class ProductoRespuesta(ProductoCrear):
    id: int

class VentaCrear(BaseModel):
    producto_id: int
    sucursal: str
    cantidad: int

class VentaRespuesta(BaseModel):
    id: int
    producto_id: int
    producto_nombre: str
    sucursal: str
    cantidad: int
    precio_unitario: float
    total: float
    fecha: datetime

class ClienteCrear(BaseModel):
    nombre: str
    rfc: str | None = None
    email: str | None = None
    telefono: str | None = None
    limite_credito: float = 0

class ClienteRespuesta(ClienteCrear):
    id: int
    activo: bool

@app.get("/")
def root():
    return {"mensaje": "API ERP Satélite funcionando"}

@app.get("/salud")
def salud():
    return {"estado": "ok", "base_datos": "erp_demo"}

@app.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    if form_data.username != USUARIO_DEMO["username"] or not verificar_password(form_data.password, USUARIO_DEMO["hashed_password"]):
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    token = crear_token_acceso({"sub": form_data.username})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/productos")
def listar_productos(db: Session = Depends(get_db)):
    return db.query(Producto).all()

@app.get("/productos/{producto_id}", response_model=ProductoRespuesta)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto

@app.put("/productos/{producto_id}", response_model=ProductoRespuesta)
def actualizar_producto(producto_id: int, datos: ProductoCrear, db: Session = Depends(get_db), usuario: str = Depends(obtener_usuario_actual)):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    producto.nombre = datos.nombre
    producto.precio = datos.precio
    producto.existencia = datos.existencia
    db.commit()
    db.refresh(producto)
    return producto

@app.delete("/productos/{producto_id}", status_code=204)
def eliminar_producto(producto_id: int, db: Session = Depends(get_db), usuario: str = Depends(obtener_usuario_actual)):
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    db.delete(producto)
    db.commit()
    return None

@app.post("/productos", status_code=201, response_model=ProductoRespuesta)
def crear_producto(datos: ProductoCrear, db: Session = Depends(get_db), usuario: str = Depends(obtener_usuario_actual)):
    nuevo = Producto(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo

@app.post("/ventas", status_code=201, response_model=VentaRespuesta)
def crear_venta(datos: VentaCrear, db: Session = Depends(get_db), usuario: str = Depends(obtener_usuario_actual)):
    producto = db.query(Producto).filter(Producto.id == datos.producto_id).first()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if datos.cantidad <= 0:
        raise HTTPException(status_code=400, detail="La cantidad debe ser mayor a 0")
    if producto.existencia < datos.cantidad:
        raise HTTPException(status_code=400, detail="Existencia insuficiente")
    nueva = Venta(
        producto_id=producto.id,
        sucursal=datos.sucursal,
        cantidad=datos.cantidad,
        precio_unitario=producto.precio,
        total=producto.precio * datos.cantidad,
    )
    producto.existencia -= datos.cantidad
    db.add(nueva)
    db.commit()
    db.refresh(nueva)
    return VentaRespuesta(
        id=nueva.id,
        producto_id=nueva.producto_id,
        producto_nombre=producto.nombre,
        sucursal=nueva.sucursal,
        cantidad=nueva.cantidad,
        precio_unitario=nueva.precio_unitario,
        total=nueva.total,
        fecha=nueva.fecha,
    )

@app.get("/ventas", response_model=list[VentaRespuesta])
def listar_ventas(sucursal: str | None = None, db: Session = Depends(get_db)):
    consulta = db.query(Venta, Producto.nombre).join(Producto, Venta.producto_id == Producto.id)
    if sucursal:
        consulta = consulta.filter(Venta.sucursal == sucursal)
    filas = consulta.order_by(Venta.id.desc()).all()
    return [
        VentaRespuesta(
            id=v.id,
            producto_id=v.producto_id,
            producto_nombre=nombre,
            sucursal=v.sucursal,
            cantidad=v.cantidad,
            precio_unitario=v.precio_unitario,
            total=v.total,
            fecha=v.fecha,
        )
        for v, nombre in filas
    ]


@app.get("/clientes", response_model=list[ClienteRespuesta])
def listar_clientes(db: Session = Depends(get_db)):
    return db.query(Cliente).all()


@app.post("/clientes", status_code=201, response_model=ClienteRespuesta)
def crear_cliente(datos: ClienteCrear, db: Session = Depends(get_db), usuario: str = Depends(obtener_usuario_actual)):
    if datos.rfc:
        existe = db.query(Cliente).filter(Cliente.rfc == datos.rfc).first()
        if existe:
            raise HTTPException(status_code=400, detail="Ya existe un cliente con ese RFC")
    nuevo = Cliente(**datos.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo

