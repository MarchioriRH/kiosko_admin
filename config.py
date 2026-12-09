import os

# Obtiene la ruta absoluta de la carpeta raíz del proyecto
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # Clave secreta para firmar sesiones y cookies (cámbiala en producción)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'clave-secreta-desarrollo-cambiar-123'
    
    # Ruta segura dentro de la carpeta instance/
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'negocio.db')
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Tiempo de espera (15 seg) si las 2 terminales escriben en el mismo milisegundo
    SQLALCHEMY_ENGINE_OPTIONS = {
        'connect_args': {'timeout': 15}
    }
