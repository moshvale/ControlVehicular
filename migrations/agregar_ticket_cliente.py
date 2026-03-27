import sys
import os

# Agregar el directorio raíz del proyecto al path de Python
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
from models import db, Gasolina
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

def agregar_campo_ticket_cliente():
    """Agregar el campo ticket_cliente a la tabla gasolina"""
    app = create_app()
    
    with app.app_context():
        try:
            # Verificar si la columna ya existe usando text() para SQL explícito
            resultado = db.session.execute(text("PRAGMA table_info(gasolina)"))
            columnas = [col[1] for col in resultado]
            
            if 'ticket_cliente' in columnas:
                print("✅ La columna 'ticket_cliente' ya existe en la tabla gasolina")
                return
            
            print("🔄 Agregando columna 'ticket_cliente'...")
            
            # Agregar la columna si no existe usando text() para SQL explícito
            db.session.execute(text('ALTER TABLE gasolina ADD COLUMN ticket_cliente VARCHAR(100)'))
            db.session.commit()
            print("✅ Columna 'ticket_cliente' agregada correctamente a la tabla gasolina")
            
            # Verificar que se agregó correctamente
            resultado = db.session.execute(text("PRAGMA table_info(gasolina)"))
            columnas_actualizadas = [col[1] for col in resultado]
            
            if 'ticket_cliente' in columnas_actualizadas:
                print("✅ Verificación exitosa: la columna está presente en la tabla")
            else:
                print("❌ Error: la columna no se agregó correctamente")
                
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error al agregar la columna: {e}")
            # Mostrar más detalles del error
            import traceback
            traceback.print_exc()

if __name__ == '__main__':
    print("🚀 Iniciando migración: agregar campo ticket_cliente...")
    agregar_campo_ticket_cliente()
    print("🎉 Proceso de migración finalizado")