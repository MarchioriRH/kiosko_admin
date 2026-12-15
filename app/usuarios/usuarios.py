from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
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
            'estado': usuario.estado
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
        'estado': usuario.estado
    }
    return jsonify(usuario_data), 200

@usuarios_bp.route('/usuarios', methods=['POST'])
@login_required
def crear_usuario():
    """Crea un nuevo usuario en el sistema."""
    data = request.get_json()
    nombre = data.get('nombre')
    username = data.get('username')
    email = data.get('email')
    rol = data.get('rol')
    estado = data.get('estado', 'activo')

    if not nombre or not username or not email or not rol:
        return jsonify({'error': 'Todos los campos son obligatorios.'}), 400

    if rol not in ROLES:
        return jsonify({'error': 'Rol no válido.'}), 400
    if Usuario.query.filter_by(username=username).first():
        return jsonify({'error': 'El nombre de usuario ya existe.'}), 400
    nuevo_usuario = Usuario(nombre=nombre, username=username, email=email, rol=rol, estado=estado, primer_inicio=True)
    nuevo_usuario.set_password('1234')  # Contraseña inicial por defecto, se recomienda cambiarla en el primer inicio
    db.session.add(nuevo_usuario)
    db.session.commit()

    return jsonify({'message': 'Usuario creado exitosamente.', 'id': nuevo_usuario.id}), 201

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
    usuario.estado = data.get('estado', usuario.estado)

    db.session.commit()
    return jsonify({'message': 'Usuario actualizado exitosamente.'}), 200  

@login_required
def is_admin():
    """Verifica si el usuario actual tiene rol de administrador."""
    return current_user.rol == 'admin'
