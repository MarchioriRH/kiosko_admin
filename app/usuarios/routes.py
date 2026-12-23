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
    nombre = request.form.get('nombre').strip().lower()
    username = request.form.get('username').strip().lower()
    email = request.form.get('email').strip().lower()
    rol = request.form.get('rol')
    activo =  'activo' in request.form
    
    error = verificar_errores(nombre, username, email, rol)
    if error:
        return jsonify({'ok': False, 'error': error}), 409
    
    nuevo_usuario = Usuario(nombre=nombre, username=username, email=email, rol=rol, activo=activo)
    nuevo_usuario.set_password('1234')  # Establece una contraseña por defecto
    db.session.add(nuevo_usuario)
    db.session.commit()

    flash('Usuario creado exitosamente.', 'success')
    
    return jsonify({'ok': True}), 200
    # return render_template('usuarios/lista.html', usuarios=Usuario.query.all(), roles=ROLES, is_admin=current_user.rol == 'admin')  # Pasa la información de rol al template

@usuarios_bp.route('/actualizar_usuario/<int:usuario_id>', methods=['POST'])
@login_required
def actualizar_usuario(usuario_id):
    """Actualiza los detalles de un usuario existente."""
    
    usuario = Usuario.query.get_or_404(usuario_id)
    nuevo_nombre = request.form.get('nombre').strip().lower()
    nuevo_username = request.form.get('username').strip().lower()
    nuevo_email = request.form.get('email').strip().lower()
    nuevo_rol = request.form.get('rol')
    nuevo_activo = 'activo' in request.form
  
    error = verificar_errores(nuevo_nombre, nuevo_username, nuevo_email, nuevo_rol, usuario_id=usuario_id)
    if error:
            return jsonify({'ok': False, 'error': error}), 409
         
    usuario.nombre = nuevo_nombre
    usuario.username = nuevo_username
    usuario.email = nuevo_email
    usuario.rol = nuevo_rol
    usuario.activo = nuevo_activo
    db.session.commit()

    flash('Usuario editado exitosamente.', 'success')

    return jsonify({'ok': True}), 200

@usuarios_bp.route('/cambiar_estado/<int:usuario_id>', methods=['POST'])
@login_required
def cambiar_estado(usuario_id):
    """Desactiva o activa un usuario del sistema."""
    usuario = Usuario.query.get_or_404(usuario_id)
    if usuario.activo == True:
        usuario.activo = False
        flash('Usuario desactivado exitosamente.', 'success' ), 200
    else:
        usuario.activo = True  # Cambia el estado a inactivo en lugar de eliminarlo físicamente
        flash('Usuario activado exitosamente.', 'success' ), 200
    db.session.commit()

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

def is_admin():
    """Verifica si el usuario actual tiene rol de administrador."""
    return current_user.rol == 'admin'

def verificar_errores(nombre, username, email, rol, usuario_id=None):
    if not nombre or not username or not email or not rol:
        return 'Todos los campos deben estar completos.'

    if rol not in ROLES:
        return 'Rol no encontrado.'

    query_username = Usuario.query.filter(Usuario.username == username)
    if usuario_id is not None:
        query_username = query_username.filter(Usuario.id != usuario_id)
    if query_username.first():
        return 'Ese nombre de usuario ya está en uso.'

    query_email = Usuario.query.filter(Usuario.email == email)
    if usuario_id is not None:
        query_email = query_email.filter(Usuario.id != usuario_id)
    if query_email.first():
        return 'Ese email ya está en uso por otro usuario.'

    return None