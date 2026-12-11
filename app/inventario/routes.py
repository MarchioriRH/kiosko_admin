from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError

from app.models import db, Producto

inventario_bp = Blueprint('inventario', __name__)


@inventario_bp.route('/')
@login_required
def listar_productos():
    """Muestra todos los productos activos, con filtro opcional por búsqueda o stock bajo."""
    q = request.args.get('q', '').strip()
    solo_bajo_stock = request.args.get('bajo_stock') == '1'

    query = Producto.query.filter_by(activo=True)

    if q:
        query = query.filter(
            (Producto.nombre.ilike(f'%{q}%')) |
            (Producto.codigo_barras == q) |
            (Producto.categoria.ilike(f'%{q}%'))
        )

    if solo_bajo_stock:
        query = query.filter(Producto.stock_actual <= Producto.stock_minimo)

    productos = query.order_by(Producto.nombre.asc()).all()
    
    # Obtiene categorías únicas para el filtro y el aumento masivo
    categorias = [c[0] for c in db.session.query(Producto.categoria).filter_by(activo=True).distinct().all() if c[0]]

    return render_template(
        'inventario/lista.html',
        productos=productos,
        categorias=categorias,
        q=q,
        solo_bajo_stock=solo_bajo_stock,
        is_admin=current_user.rol == 'admin'  # Pasa la información de rol al template
    )


@inventario_bp.route('/guardar', methods=['POST'])
@login_required
def guardar_producto():
    """Crea un producto nuevo o actualiza uno existente si recibe producto_id."""
    producto_id = request.form.get('producto_id')
    codigo = request.form.get('codigo_barras', '').strip() or None
    nombre = request.form.get('nombre', '').strip()
    categoria = request.form.get('categoria', 'General').strip() or 'General'

    try:
        costo = Decimal(request.form.get('precio_costo') or '0')
        venta = Decimal(request.form.get('precio_venta') or '0')
        stock = Decimal(request.form.get('stock_actual') or '0')
        minimo = Decimal(request.form.get('stock_minimo') or '5')
    except InvalidOperation:
        flash('Error: Verifica que los precios y cantidades sean números válidos.', 'danger')
        return redirect(url_for('inventario.listar_productos'))

    if not nombre or venta <= 0:
        flash('El nombre y un precio de venta mayor a cero son obligatorios.', 'warning')
        return redirect(url_for('inventario.listar_productos'))

    try:
        if producto_id:
            producto = db.session.get(Producto, int(producto_id))
            if not producto:
                flash('Producto no encontrado.', 'danger')
                return redirect(url_for('inventario.listar_productos'))
            mensaje = f'Producto "{nombre}" actualizado.'
        else:
            producto = Producto()
            db.session.add(producto)
            mensaje = f'Producto "{nombre}" creado correctamente.'

        producto.codigo_barras = codigo
        producto.nombre = nombre
        producto.categoria = categoria
        producto.precio_costo = costo
        producto.precio_venta = venta
        producto.stock_actual = stock
        producto.stock_minimo = minimo

        db.session.commit()
        flash(mensaje, 'success')

    except IntegrityError:
        db.session.rollback()
        flash(f'Ya existe otro producto con el código de barras "{codigo}".', 'danger')

    return redirect(url_for('inventario.listar_productos'))


@inventario_bp.route('/sumar-stock/<int:id>', methods=['POST'])
@login_required
def sumar_stock(id):
    """Permite sumar (o restar por rotura) stock rápidamente al recibir mercadería."""
    producto = db.session.get(Producto, id)
    if not producto:
        flash('Producto no encontrado.', 'danger')
        return redirect(url_for('inventario.listar_productos'))

    try:
        cantidad = Decimal(request.form.get('cantidad') or '0')
        producto.stock_actual += cantidad
        db.session.commit()
        flash(f'Stock de "{producto.nombre}" actualizado a {producto.stock_actual}.', 'success')
    except InvalidOperation:
        flash('Cantidad inválida.', 'danger')

    return redirect(url_for('inventario.listar_productos'))


@inventario_bp.route('/aumento-masivo', methods=['POST'])
@login_required
def aumento_masivo():
    """Aumenta precios por porcentaje a todo el catálogo o a una categoría específica."""
    categoria = request.form.get('categoria', 'TODAS')
    try:
        porcentaje = Decimal(request.form.get('porcentaje') or '0')
    except InvalidOperation:
        flash('Porcentaje inválido.', 'danger')
        return redirect(url_for('inventario.listar_productos'))

    if porcentaje == 0:
        flash('El porcentaje debe ser distinto de cero.', 'warning')
        return redirect(url_for('inventario.listar_productos'))

    factor = Decimal('1') + (porcentaje / Decimal('100'))
    query = Producto.query.filter_by(activo=True)

    if categoria != 'TODAS':
        query = query.filter_by(categoria=categoria)

    productos = query.all()
    for p in productos:
        p.precio_costo = (p.precio_costo * factor).quantize(Decimal('0.01'))
        p.precio_venta = (p.precio_venta * factor).quantize(Decimal('0.01'))

    db.session.commit()
    flash(f'Se actualizaron {len(productos)} productos en un {porcentaje}%.', 'success')
    return redirect(url_for('inventario.listar_productos'))


@inventario_bp.route('/eliminar/<int:id>', methods=['POST'])
@login_required
def eliminar_producto(id):
    """Borrado lógico para no romper historial de ventas anteriores."""
    producto = db.session.get(Producto, id)
    if producto:
        producto.activo = False
        db.session.commit()
        flash(f'Producto "{producto.nombre}" dado de baja.', 'info')
    return redirect(url_for('inventario.listar_productos'))
