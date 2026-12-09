from waitress import serve
from app import create_app, db

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    print('Servidor POS iniciado en http://0.0.0')
    # host='0.0.0.0' permite que la segunda terminal entre usando la IP de esta PC
    serve(app, host='0.0.0.0', port=5000, threads=4)
