from decimal import Decimal
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.models import db, Producto, Venta, DetalleVenta, Caja

pos_bp = Blueprint('pos', __name__)


@pos_bp.route('/')
@login_required
def pantalla_ventas():
    # Verifica si hay una caja abierta antes de permitir cobrar
    caja_abierta = Caja.query.filter_by(estado='abierta').first()
    return render_template('pos/ventas.html', caja=caja_abierta)


@pos_bp.route('/buscar-producto', methods=['GET'])
@login_required
def buscar_producto():
    """Busca por código de barras exacto o por coincidencia en el nombre."""
    termino = request.args.get('q', '').strip()
    if not termino:
        return jsonify([])

    # Primero busca coincidencia exacta por código de barras (ideal para escáner USB)
    exacto = Producto.query.filter_by(codigo_barras=termino, activo=True).first()
    if exacto:
        return jsonify([{
            'id': exacto.id,
            'codigo': exacto.codigo_barras,
            'nombre': exacto.nombre,
            'precio': str(exacto.precio_venta),
            'stock': str(exacto.stock_actual)
        }])

    # Si no es código de barras exacto, busca por nombre (top 10 resultados)
    productos = Producto.query.filter(
        Producto.activo == True,
        Producto.nombre.ilike(f'%{termino}%')
    ).limit(10).all()

    return jsonify([{
        'id': p.id,
        'codigo': p.codigo_barras or '',
        'nombre': p.nombre,
        'precio': str(p.precio_venta),
        'stock': str(p.stock_actual)
    } for p in productos])


@pos_bp.route('/procesar-venta', methods=['POST'])
@login_required
def procesar_venta():
    """
    Recibe un JSON desde el carrito del frontend con el formato:
    {
        "caja_id": 1,
        "terminal": 1,
        "metodo_pago": "efectivo",
        "items": [
            {"producto_id": 10, "cantidad": "2"},
            {"producto_id": 15, "cantidad": "0.500"}
        ]
    }
    """
    datos = request.get_json()
    if not datos or not datos.get('items'):
        return jsonify({'ok': False, 'error': 'El carrito está vacío.'}), 400

    
    caja_id = datos.get('caja_id')
    numero_terminal = datos.get('terminal')
    metodo_pago = datos.get('metodo_pago', 'efectivo')
    items = datos['items']
    
    try:
        # 1. Bloqueo inmediato de escritura en SQLite para evitar carreras entre 2 terminales
        db.session.execute(text('BEGIN IMMEDIATE'))

        # 2. Validar que la caja exista y siga abierta
        caja = db.session.get(Caja, caja_id)


        if not caja or caja.estado != 'abierta':
            db.session.rollback()
            return jsonify({'ok': False, 'error': 'La caja seleccionada está cerrada o no existe.'}), 400

        # 3. Crear la cabecera de la venta (el total se calcula en el servidor, nunca confiar en el cliente)
        nueva_venta = Venta(
            total=Decimal('0.00'),
            metodo_pago=metodo_pago,
            usuario_id=current_user.id,
            caja_id=caja.id,
        )
        db.session.add(nueva_venta)
        db.session.flush()  # Genera el ID de la venta sin confirmar aún la transacción

        total_venta = Decimal('0.00')

        # 4. Recorrer cada producto, validar stock y descontar
        for item in items:
            prod_id = int(item['producto_id'])
            cantidad = Decimal(str(item['cantidad']))

            if cantidad <= 0:
                raise ValueError('La cantidad debe ser mayor a cero.')

            producto = db.session.get(Producto, prod_id)
            if not producto or not producto.activo:
                raise ValueError(f'El producto ID {prod_id} no existe o está inactivo.')

            # Validación de stock disponible
            if producto.stock_actual < cantidad:
                raise ValueError(
                    f'Stock insuficiente para "{producto.nombre}". '
                    f'Disponible: {producto.stock_actual}, solicitado: {cantidad}.'
                )

            # Descuento de inventario
            producto.stock_actual -= cantidad

            # Cálculo de subtotal usando el precio real de la base de datos
            precio_unitario = producto.precio_venta
            subtotal = (precio_unitario * cantidad).quantize(Decimal('0.01'))
            total_venta += subtotal

            detalle = DetalleVenta(
                venta_id=nueva_venta.id,
                producto_id=producto.id,
                cantidad=cantidad,
                precio_unitario=precio_unitario,
                subtotal=subtotal
            )
            db.session.add(detalle)

        # 5. Asignar el total calculado y confirmar toda la operación junta
        nueva_venta.total = total_venta
        db.session.commit()

        return jsonify({
            'ok': True,
            'venta_id': nueva_venta.id,
            'total': str(nueva_venta.total),
            'mensaje': 'Venta registrada correctamente.'
        }), 201

    except ValueError as e:
        # Error de negocio (ej. falta de stock): revierte todo sin dejar nada guardado a medias
        db.session.rollback()
        return jsonify({'ok': False, 'error': str(e)}), 400

    except SQLAlchemyError as e:
        # Error técnico de base de datos: revierte todo
        db.session.rollback()
        return jsonify({'ok': False, 'error': 'Error interno al guardar la venta.'}), 500

@pos_bp.route('/ventas/<int:venta_id>/ticket')
@login_required
def ver_ticket(venta_id):
    venta = Venta.query.get_or_404(venta_id)
    return render_template('pos/ticket.html', venta=venta)

@pos_bp.route('/historial_ventas', methods=['GET'])
@login_required
def historial_ventas():
    historial = Venta.query.all()

    return render_template(
        'pos/historial_ventas.html',
        historial=historial,
        is_admin=current_user.rol == 'admin'  # Pasa la información de rol al template
    )

@pos_bp.route('/anular_venta/<int:venta_id>', methods=['POST'])
@login_required
def anular_venta(venta_id):
    venta_nula = Venta.query.get_or_404(venta_id)

    detalle_venta_nula = DetalleVenta.query.get_or_404(venta_id)
    # breakpoint()
    try:
        # 1. Bloqueo inmediato de escritura en SQLite para evitar carreras entre 2 terminales
        db.session.execute(text('BEGIN IMMEDIATE'))

        # 2. Validar que la caja exista y siga abierta
        caja = Caja.query.filter_by(estado='abierta')       

        breakpoint()
        
        if not caja:
            db.session.rollback()
            return jsonify({'ok': False, 'error': 'No hay cajas abiertas.'}), 400

        # 3. Crear la cabecera de la venta (el total se calcula en el servidor, nunca confiar en el cliente)
        nota_credito = Venta(
            total=Decimal('0.00'),
            metodo_pago='efectivo',
            usuario_id=current_user.id,
            caja_id=caja.id,
        )
        db.session.add(nota_credito)
        db.session.flush()  # Genera el ID de la venta sin confirmar aún la transacción

        total_venta = Decimal('0.00')

        items = venta_nula

        # 4. Recorrer cada producto, validar stock y descontar
        for item in detalle_venta_nula:
            prod_id = int(item['producto_id'])
            cantidad = Decimal(str(item['cantidad']))           

            producto = db.session.get(Producto, prod_id)
            # if not producto or not producto.activo:
            #     raise ValueError(f'El producto ID {prod_id} no existe o está inactivo.')

            # # Validación de stock disponible
            # if producto.stock_actual < cantidad:
            #     raise ValueError(
            #         f'Stock insuficiente para "{producto.nombre}". '
            #         f'Disponible: {producto.stock_actual}, solicitado: {cantidad}.'
            #     )

            # Se agrega la devolucion al inventario
            producto.stock_actual += cantidad

            # Cálculo el subtotal a devolver usando el precio real de la base de datos
            precio_unitario = producto.precio_venta * -1
            subtotal = (precio_unitario * cantidad).quantize(Decimal('0.01'))
            total_venta += subtotal

            detalle = DetalleVenta(
                venta_id=nota_credito.id,
                producto_id=producto.id,
                cantidad=cantidad,
                precio_unitario=precio_unitario,
                subtotal=subtotal
            )
            db.session.add(detalle)

        # 5. Asignar el total calculado y confirmar toda la operación junta
        nota_credito.total = total_venta
        db.session.commit()

        return jsonify({
            'ok': True,
            'venta_id': nota_credito.id,
            'total': str(nota_credito.total),
            'mensaje': 'Nota de crédito registrada correctamente.'
        }), 201

    except ValueError as e:
        # Error de negocio (ej. falta de stock): revierte todo sin dejar nada guardado a medias
        db.session.rollback()
        return jsonify({'ok': False, 'error': str(e)}), 400

    except SQLAlchemyError as e:
        # Error técnico de base de datos: revierte todo
        db.session.rollback()
        return jsonify({'ok': False, 'error': 'Error interno al guardar la venta.'}), 500
