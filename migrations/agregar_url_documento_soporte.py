import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
from models import db
from sqlalchemy import text

def create_app():
    """Crear aplicación Flask para la migración"""
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vehicular_control.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'migration-temporary-key'
    
    # Inicializar la base de datos
    db.init_app(app)
    
    return app

def agregar_campo_url_documento_soporte():
    """Agregar el campo url_documento_soporte a todas las tablas"""
    app = create_app()
    
    with app.app_context():
        try:
            # Tablas a modificar
            tablas = ['vehiculos', 'gasolina', 'servicios', 'impuestos']
            
            for tabla in tablas:
                # Verificar si la columna ya existe
                resultado = db.session.execute(text(f"PRAGMA table_info({tabla})"))
                columnas = [col[1] for col in resultado]
                
                if 'url_documento_soporte' in columnas:
                    print(f"✅ La columna 'url_documento_soporte' ya existe en la tabla {tabla}")
                    continue
                
                print(f"🔄 Agregando columna 'url_documento_soporte' a la tabla {tabla}...")
                
                # Agregar la columna
                db.session.execute(text(f'ALTER TABLE {tabla} ADD COLUMN url_documento_soporte VARCHAR(500)'))
                db.session.commit()
                print(f"✅ Columna 'url_documento_soporte' agregada correctamente a la tabla {tabla}")
                
            print("🎉 Migración completada exitosamente")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error durante la migración: {e}")
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    print("🚀 Iniciando migración: agregar campo url_documento_soporte...")
    agregar_campo_url_documento_soporte()
    print("🎉 Proceso de migración finalizado")