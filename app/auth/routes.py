from flask import Blueprint, render_template, request, redirect, url_for, flash, session 
from flask_login import login_user, logout_user, login_required, current_user

from app.models import Usuario, db

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Si ya inició sesión, lo manda directo al Punto de Venta
    if current_user.is_authenticated:
        return redirect(url_for('pos.pantalla_ventas'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        usuario = Usuario.query.filter_by(username=username).first()

        if usuario and usuario.primer_inicio:
            flash('Debe cambiar su contraseña en el primer inicio de sesión.', 'warning')
            return redirect(url_for('auth.cambiar_contraseña', usuario_id=usuario.id))

        if usuario and usuario.activo and usuario.check_password(password):
            login_user(usuario)
            # Si intentaba entrar a una pantalla protegida antes del login, lo redirige allí
            siguiente = request.args.get('next')
            return redirect(siguiente or url_for('pos.pantalla_ventas'))

        if usuario and not usuario.activo:
            flash('Su cuenta está desactivada. Contacte al administrador.', 'danger')
            return redirect(url_for('auth.login'))

        flash('Usuario o contraseña incorrectos.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/cambiar_contraseña/<int:usuario_id>', methods=['GET', 'POST'])
def cambiar_contraseña(usuario_id):
    usuario = Usuario.query.get_or_404(usuario_id)

    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if new_password != confirm_password:
            flash('Las contraseñas no coinciden.', 'danger')
            return redirect(url_for('auth.cambiar_contraseña', usuario_id=usuario.id))

        usuario.set_password(new_password)
        usuario.primer_inicio = False
        db.session.commit()

        flash('Contraseña cambiada exitosamente. Ahora puede iniciar sesión.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/cambiar_contraseña.html', usuario=usuario)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()  # Limpiar la sesión para eliminar cualquier dato almacenado
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('auth.login'))
