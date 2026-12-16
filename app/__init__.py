import os
from flask import Flask, redirect, url_for
from sqlalchemy import event
from sqlalchemy.engine import Engine
from flask_migrate import Migrate
from flask_login import LoginManager

from config import Config
from app.models import db, Usuario

migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'  # Ruta a la que redirige si no inició sesión
login_manager.login_message = 'Por favor, inicia sesión para acceder al sistema.'

# --- CONFIGURACIÓN CRÍTICA DE SQLITE PARA 2 TERMINALES ---
@event.listens_for(Engine, 'connect')
def set_sqlite_pragma(dbapi_connection, connection_record):
    # Verifica que estemos usando SQLite (por si luego migras a PostgreSQL)
    if 'sqlite' in str(type(dbapi_connection)):
        cursor = dbapi_connection.cursor()
        # Activa lectura y escritura simultánea
        cursor.execute('PRAGMA journal_mode=WAL;')
        # Mejora velocidad de escritura manteniendo seguridad ante cortes de luz
        cursor.execute('PRAGMA synchronous=NORMAL;')
        # Obliga a SQLite a respetar las relaciones (Foreign Keys)
        cursor.execute('PRAGMA foreign_keys=ON;')
        cursor.close()


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Asegura que la carpeta 'instance' exista antes de crear la base de datos
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Inicializa extensiones con la app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(Usuario, int(user_id))

    # Registro de Blueprints (módulos del sistema)
    
    from app.auth.routes import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.pos.routes import pos_bp
    app.register_blueprint(pos_bp, url_prefix='/pos')

    from app.inventario.routes import inventario_bp
    app.register_blueprint(inventario_bp, url_prefix='/inventario')

    from app.caja.routes import caja_bp
    app.register_blueprint(caja_bp, url_prefix='/caja')

    from app.usuarios.routes import usuarios_bp
    app.register_blueprint(usuarios_bp, url_prefix='/usuarios')

    @app.route('/')
    def index():
        return redirect(url_for('pos.pantalla_ventas'))

    return app

