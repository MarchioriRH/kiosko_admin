import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models import Usuario, Producto, Caja

app = create_app()

def cargar_datos_iniciales():
    with app.app_context():
        db.create_all()

        # 1. Crear usuario administrador si no existe
        if not Usuario.query.filter_by(username='admin').first():
            admin = Usuario(nombre='Administrador', username='admin', email="admin@gmail.com", rol='admin', primer_inicio=False)
            admin.set_password('1234')
            db.session.add(admin)

        # 2. Cargar productos de ejemplo
        if Producto.query.count() == 0:
            productos = [
                Producto(codigo_barras='7790001001', nombre='Yerba Mate 1kg', precio_costo=Decimal('2500.00'), precio_venta=Decimal('3600.00'), stock_actual=Decimal('20')),
                Producto(codigo_barras='7790001002', nombre='Galletitas Dulces 300g', precio_costo=Decimal('800.00'), precio_venta=Decimal('1250.00'), stock_actual=Decimal('35')),
                Producto(codigo_barras='7790001003', nombre='Gaseosa Cola 2.25L', precio_costo=Decimal('1800.00'), precio_venta=Decimal('2700.00'), stock_actual=Decimal('15')),
                Producto(codigo_barras='2001', nombre='Pan Francés (por kg)', precio_costo=Decimal('1100.00'), precio_venta=Decimal('1900.00'), stock_actual=Decimal('10.500')),
            ]
            db.session.add_all(productos)

        # 3. Abrir una caja inicial de prueba
        if not Caja.query.filter_by(estado='abierta').first():
            caja = Caja(terminal='Caja 1', numero_terminal=1, monto_inicial=Decimal('10000.00'), estado='abierta', usuario_apertura_id=1)
            db.session.add(caja)

        db.session.commit()
        print('Datos de prueba cargados correctamente (Usuario: admin / Clave: 1234).')

if __name__ == '__main__':
    cargar_datos_iniciales()
