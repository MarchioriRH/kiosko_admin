from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

def hora_actual():
    return datetime.now(timezone.utc)


class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    rol = db.Column(db.String(20), default='cajero')  # 'admin' o 'cajero'
    activo = db.Column(db.Boolean, default=True)
    primer_inicio = db.Column(db.Boolean, default=True)  # Para forzar cambio de contraseña en primer inicio

    ventas = db.relationship('Venta', backref='vendedor', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Producto(db.Model):
    __tablename__ = 'productos'

    id = db.Column(db.Integer, primary_key=True)
    codigo_barras = db.Column(db.String(50), unique=True, index=True, nullable=True)
    nombre = db.Column(db.String(120), nullable=False, index=True)
    categoria = db.Column(db.String(50), default='General')
    
    # Usamos Numeric(10, 2) en lugar de Float para evitar errores de redondeo en dinero
    precio_costo = db.Column(db.Numeric(10, 2), default=0.00)
    precio_venta = db.Column(db.Numeric(10, 2), nullable=False)
    
    # Stock en Numeric(10, 3) por si venden productos sueltos por peso (ej. 0.500 kg)
    stock_actual = db.Column(db.Numeric(10, 3), default=0)
    stock_minimo = db.Column(db.Numeric(10, 3), default=5)
    activo = db.Column(db.Boolean, default=True)


class Caja(db.Model):
    __tablename__ = 'cajas'

    id = db.Column(db.Integer, primary_key=True)
    terminal = db.Column(db.String(30), default='Caja 1')  # Útil para 2 terminales
    numero_terminal = db.Column(db.Integer, nullable=False, default=1)  # 1 o 2 (fijo por mostrador)
   
    # Auditoría de cajeros del turno
    usuario_apertura_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    usuario_apertura_nombre = db.Column(db.String(50), nullable=False, default="Indefinido")
    usuario_cierre_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=True)
    usuario_cierre_nombre = db.Column(db.String(50), nullable=False, default="Indefinido")

    fecha_apertura = db.Column(db.DateTime, default=hora_actual, nullable=False)
    fecha_cierre = db.Column(db.DateTime, nullable=True)
    
    monto_inicial = db.Column(db.Numeric(10, 2), default=0.00)
    monto_esperado = db.Column(db.Numeric(10, 2), nullable=True)    # Calculado por el sistema
    monto_final_real = db.Column(db.Numeric(10, 2), nullable=True)  # Lo que contó el cajero
    diferencia = db.Column(db.Numeric(10, 2), nullable=True)        # Real - Esperado
    
    estado = db.Column(db.String(15), default='abierta')  # 'abierta' o 'cerrada'

    ventas = db.relationship('Venta', backref='caja', lazy=True)
    movimientos = db.relationship('MovimientoCaja', backref='caja', lazy=True)


class Venta(db.Model):
    __tablename__ = 'ventas'

    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, default=hora_actual, index=True)
    total = db.Column(db.Numeric(10, 2), nullable=False)
    metodo_pago = db.Column(db.String(30), default='efectivo')  # efectivo, transferencia, tarjeta
    estado = db.Column(db.String(20), default='completada')  # completada, anulada

    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    caja_id = db.Column(db.Integer, db.ForeignKey('cajas.id'), nullable=False)

    detalles = db.relationship('DetalleVenta', backref='venta', cascade='all, delete-orphan', lazy=True)


class DetalleVenta(db.Model):
    __tablename__ = 'detalles_venta'

    id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey('ventas.id'), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey('productos.id'), nullable=False)

    cantidad = db.Column(db.Numeric(10, 3), nullable=False)
    # Guardamos el precio histórico al momento de vender (si mañana sube el precio, esta venta no cambia)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    producto = db.relationship('Producto')


class MovimientoCaja(db.Model):
    __tablename__ = 'movimientos_caja'

    id = db.Column(db.Integer, primary_key=True)
    caja_id = db.Column(db.Integer, db.ForeignKey('cajas.id'), nullable=False)
    fecha = db.Column(db.DateTime, default=hora_actual)
    tipo = db.Column(db.String(15), nullable=False)  # 'ingreso' o 'egreso' (ej. pago a proveedor, retiro)
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    descripcion = db.Column(db.String(150), nullable=False)
