from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError

from app.models import db, Usuario

usuarios_bp = Blueprint('usuarios', __name__)

ROLES = ['admin', 'cajero', 'vendedor']  # Define los roles permitidos en el sistema

@usuarios_bp.route('/usuarios', methods=['GET'])
@login_required
def obtener_usuarios():
    """Obtiene la lista de usuarios registrados en el sistema."""
    usuarios = Usuario.query.all()
    usuarios_data = [
        {
            'id': usuario.id,
            'nombre': usuario.nombre,
            'username': usuario.username,
            'email': usuario.email,
            'rol': usuario.rol,
            'activo': usuario.activo
        }
        for usuario in usuarios
    ]
    return jsonify(usuarios_data), 200

@usuarios_bp.route('/usuarios/<int:usuario_id>', methods=['GET'])
@login_required
def obtener_usuario(usuario_id):
    """Obtiene los detalles de un usuario específico por su ID."""
    usuario = Usuario.query.get_or_404(usuario_id)
    usuario_data = {
        'id': usuario.id,
        'nombre': usuario.nombre,
        'username': usuario.username,
        'email': usuario.email,
        'rol': usuario.rol,
        'activo': usuario.activo
    }
    return jsonify(usuario_data), 200

@usuarios_bp.route('/usuarios', methods=['POST'])
@login_required
def guardar_usuario():
    """Crea un nuevo usuario en el sistema."""
    nombre = request.form.get('nombre')
    username = request.form.get('username')
    email = request.form.get('email')
    rol = request.form.get('rol')
    activo = request.form.get('activo')

    if not nombre or not username or not email or not rol:
        return jsonify({'error': 'Todos los campos son obligatorios.'}), 400

    if rol not in ROLES:
        return jsonify({'error': 'Rol no válido.'}), 400
    if Usuario.query.filter_by(username=username).first():
        return jsonify({'error': 'El nombre de usuario ya existe.'}), 400
    nuevo_usuario = Usuario(nombre=nombre, username=username, email=email, rol=rol, activo=activo)
    nuevo_usuario.set_password('1234')  # Establece una contraseña por defecto
    db.session.add(nuevo_usuario)
    db.session.commit()

    flash('Usuario creado exitosamente.', 'succes')
    return render_template('usuarios/lista.html', usuarios=Usuario.query.all(), roles=ROLES, is_admin=current_user.rol == 'admin')  # Pasa la información de rol al template

@usuarios_bp.route('/usuarios/<int:usuario_id>', methods=['PUT'])
@login_required
def actualizar_usuario(usuario_id):
    """Actualiza los detalles de un usuario existente."""
    usuario = Usuario.query.get_or_404(usuario_id)
    data = request.get_json()
    usuario.nombre = data.get('nombre', usuario.nombre)
    usuario.username = data.get('username', usuario.username)
    usuario.email = data.get('email', usuario.email)
    usuario.rol = data.get('rol', usuario.rol)
    usuario.activo = data.get('activo', usuario.activo) 

    db.session.commit()
    return jsonify({'message': 'Usuario actualizado exitosamente.'}), 200  

@usuarios_bp.route('/desactivar_usuario/<int:usuario_id>', methods=['POST'])
@login_required
def desactivar_usuario(usuario_id):
    """Desactiva un usuario del sistema."""
    usuario = Usuario.query.get_or_404(usuario_id)
    usuario.activo = False  # Cambia el estado a inactivo en lugar de eliminarlo físicamente
    db.session.commit()
    flash('Usuario desactivado exitosamente.', 'succes' ), 200
    return render_template('usuarios/lista.html', usuarios=Usuario.query.all(), roles=ROLES, is_admin=current_user.rol == 'admin')  # Pasa la información de rol al template


@usuarios_bp.route('/activar_usuario/<int:usuario_id>', methods=['POST'])
@login_required
def activar_usuario(usuario_id):
    """Desactiva un usuario del sistema."""
    usuario = Usuario.query.get_or_404(usuario_id)
    usuario.activo = True  # Cambia el estado a inactivo en lugar de eliminarlo físicamente
    db.session.commit()
    flash('Usuario activado exitosamente.', 'succes' ), 200
    return render_template('usuarios/lista.html', usuarios=Usuario.query.all(), roles=ROLES, is_admin=current_user.rol == 'admin')  # Pasa la información de rol al template

@usuarios_bp.route('/', methods=['GET'])
@login_required
def listar_usuarios():
    """Muestra todos los usuarios, con filtro opcional por búsqueda o stock bajo."""
    q = request.args.get('q', '').strip()             
    
    query = Usuario.query

    if q:
        query = query.filter(
            (Usuario.nombre.ilike(f'%{q}%')) |
            (Usuario.username == q) |
            (Usuario.email.ilike(f'%{q}%'))
        )
    
    usuarios = query.order_by(Usuario.nombre.asc()).all()
    
    return render_template(
        'usuarios/lista.html',
        usuarios=usuarios,
        q=q,
        is_admin=current_user.rol == 'admin',  # Pasa la información de rol al template
        roles=ROLES  # Pasa la lista de roles al template para el modal de creación/edición
    )

@login_required
def is_admin():
    """Verifica si el usuario actual tiene rol de administrador."""
    return current_user.rol == 'admin'
