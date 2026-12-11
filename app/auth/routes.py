from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from app.models import Usuario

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

        if usuario and usuario.activo and usuario.check_password(password):
            login_user(usuario)
            # Si intentaba entrar a una pantalla protegida antes del login, lo redirige allí
            siguiente = request.args.get('next')
            return redirect(siguiente or url_for('pos.pantalla_ventas'))

        flash('Usuario o contraseña incorrectos.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('auth.login'))
