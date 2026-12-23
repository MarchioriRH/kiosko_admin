from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash, session  
from flask_login import login_required, current_user
from sqlalchemy import func
from app.models import Usuario

from app.models import db, Caja, Venta, MovimientoCaja

caja_bp = Blueprint('caja', __name__)



def calcular_resumen_caja(caja):
    """Calcula los totales discriminados por medio de pago y movimientos manuales."""
    # Total de ventas completadas agrupadas por método de pago
    ventas_por_metodo = dict(
        db.session.query(Venta.metodo_pago, func.coalesce(func.sum(Venta.total), 0))
        .filter(Venta.caja_id == caja.id, Venta.estado == 'completada')
        .group_by(Venta.metodo_pago)
        .all()
    )

    ventas_efectivo = Decimal(str(ventas_por_metodo.get('efectivo', 0)))
    ventas_transferencia = Decimal(str(ventas_por_metodo.get('transferencia', 0)))
    ventas_tarjeta = Decimal(str(ventas_por_metodo.get('tarjeta', 0)))
    total_ventas = ventas_efectivo + ventas_transferencia + ventas_tarjeta

    # Suma de ingresos y egresos manuales (ej. pago a proveedores, cambio ingresado)
    ingresos_manuales = Decimal(str(
        db.session.query(func.coalesce(func.sum(MovimientoCaja.monto), 0))
        .filter(MovimientoCaja.caja_id == caja.id, MovimientoCaja.tipo == 'ingreso')
        .scalar()
    ))

    egresos_manuales = Decimal(str(
        db.session.query(func.coalesce(func.sum(MovimientoCaja.monto), 0))
        .filter(MovimientoCaja.caja_id == caja.id, MovimientoCaja.tipo == 'egreso')
        .scalar()
    ))

    # Efectivo físico que debería haber en el cajón
    efectivo_esperado = caja.monto_inicial + ventas_efectivo + ingresos_manuales - egresos_manuales

    return {
        'ventas_efectivo': ventas_efectivo,
        'ventas_transferencia': ventas_transferencia,
        'ventas_tarjeta': ventas_tarjeta,
        'total_ventas': total_ventas,
        'ingresos_manuales': ingresos_manuales,
        'egresos_manuales': egresos_manuales,
        'efectivo_esperado': efectivo_esperado
    }


@caja_bp.route('/')
@login_required
def panel_caja():
    """Muestra la caja abierta actual (si existe) y el historial de últimos cierres."""
    caja_abierta = Caja.query.filter_by(estado='abierta').first()
    resumen = calcular_resumen_caja(caja_abierta) if caja_abierta else None

    historial = Caja.query.filter_by(estado='cerrada').order_by(Caja.fecha_cierre.desc()).limit(10).all()

    return render_template(
        'caja/panel.html',
        caja=caja_abierta,
        resumen=resumen,
        historial=historial,
        is_admin=current_user.rol == 'admin'  # Pasa la información de rol al template
    )


@caja_bp.route('/abrir', methods=['POST'])
@login_required
def abrir_caja():
    """Abre un nuevo turno de caja con el cambio inicial en el cajón."""
    numero_terminal = int(request.form.get('data-terminal', 1))
    terminal = request.form.get('terminal', None)
    caja_existente = Caja.query.filter_by(terminal=terminal, estado='abierta').first()
    if caja_existente:
        flash('Ya existe una caja abierta en este momento.', 'warning')
        return redirect(url_for('caja.panel_caja'))

    terminal = request.form.get('terminal', 'Caja 1').strip() or 'Caja 1'
    try:
        monto_inicial = Decimal(request.form.get('monto_inicial') or '0')
        if monto_inicial < 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        flash('El monto inicial debe ser un número válido mayor o igual a cero.', 'danger')
        return redirect(url_for('caja.panel_caja'))

    nueva_caja = Caja(
        terminal=terminal,
        usuario_apertura_id=current_user.id,  # Asumiendo que el ID del usuario está en la sesión
        usuario_apertura_nombre=Usuario.query.get_or_404(current_user.id).nombre,
        usuario_cierre_id=None,
        usuario_cierre_nombre=None,
        numero_terminal=numero_terminal,
        monto_inicial=monto_inicial,
        estado='abierta'
    )
    db.session.add(nueva_caja)
    db.session.commit()

    flash(f'{terminal} abierta correctamente con $ {monto_inicial}.', 'success')
    return redirect(url_for('pos.pantalla_ventas'))


@caja_bp.route('/movimiento', methods=['POST'])
@login_required
def registrar_movimiento():
    """Registra retiros de efectivo, pagos a proveedores o ingresos de cambio."""
    caja = Caja.query.filter_by(estado='abierta').first()
    if not caja:
        flash('Debes abrir la caja antes de registrar movimientos.', 'danger')
        return redirect(url_for('caja.panel_caja'))

    tipo = request.form.get('tipo')  # 'ingreso' o 'egreso'
    descripcion = request.form.get('descripcion', '').strip()

    try:
        monto = Decimal(request.form.get('monto') or '0')
    except InvalidOperation:
        monto = Decimal('0')

    if tipo not in ('ingreso', 'egreso') or monto <= 0 or not descripcion:
        flash('Completa todos los datos con un monto mayor a cero.', 'warning')
        return redirect(url_for('caja.panel_caja'))

    movimiento = MovimientoCaja(
        caja_id=caja.id,
        tipo=tipo,
        monto=monto,
        descripcion=descripcion
    )
    db.session.add(movimiento)
    db.session.commit()

    etiqueta = 'Ingreso' if tipo == 'ingreso' else 'Egreso'
    flash(f'{etiqueta} de $ {monto} registrado ({descripcion}).', 'success')
    return redirect(url_for('caja.panel_caja'))


@caja_bp.route('/cerrar', methods=['POST'])
@login_required
def cerrar_caja():
    """Cierra el turno actual guardando el arqueo físico contado por el cajero."""
    caja = Caja.query.filter_by(estado='abierta').first()
    if not caja:
        flash('No hay ninguna caja abierta para cerrar.', 'warning')
        return redirect(url_for('caja.panel_caja'))

    try:
        monto_real = Decimal(request.form.get('monto_final_real') or '0')
        if monto_real < 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        flash('Ingresa un monto contado válido.', 'danger')
        return redirect(url_for('caja.panel_caja'))

    resumen = calcular_resumen_caja(caja)
    diferencia = monto_real - resumen['efectivo_esperado']

    caja.monto_final_real = monto_real
    caja.usuario_cierre_id = current_user.id 
    caja.usuario_cierre_nombre = Usuario.query.get_or_404(current_user.id).nombre
    caja.monto_esperado = resumen['efectivo_esperado']
    caja.fecha_cierre = datetime.now(timezone.utc)
    caja.estado = 'cerrada'
    db.session.commit()

    if diferencia == 0:
        flash('Caja cerrada perfectamente cuadrada (Diferencia: $ 0.00).', 'success')
    elif diferencia > 0:
        flash(f'Caja cerrada con un SOBRANTE de $ {diferencia}.', 'info')
    else:
        flash(f'Caja cerrada con un FALTANTE de $ {abs(diferencia)}.', 'warning')

    return redirect(url_for('caja.panel_caja'))
