#!/usr/bin/env python3
"""
Script de migración mejorado para agregar el campo 'observaciones'
Compatible con SQLAlchemy 2.x y múltiples motores de BD
"""

import os
import sys

# Agregar el directorio raíz al path para poder importar los módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from models import db

def get_database_type():
    """Determinar el tipo de base de datos"""
    db_url = os.environ.get('DATABASE_URL') or 'sqlite:///vehicular_control.db'
    if db_url.startswith('sqlite'):
        return 'sqlite'
    elif db_url.startswith('postgresql'):
        return 'postgresql'
    elif db_url.startswith('mysql'):
        return 'mysql'
    else:
        return 'unknown'

def upgrade():
    """Agregar columna observaciones a la tabla vehiculos"""
    app = create_app()
    with app.app_context():
        try:
            db_type = get_database_type()
            print(f"🔧 Tipo de base de datos detectado: {db_type}")
            
            with db.engine.connect() as conn:
                if db_type == 'sqlite':
                    # Para SQLite - verificar si la columna existe
                    result = conn.execute(db.text("PRAGMA table_info(vehiculos)"))
                    columnas = [col[1] for col in result.fetchall()]
                    
                    if 'observaciones' not in columnas:
                        conn.execute(db.text('ALTER TABLE vehiculos ADD COLUMN observaciones TEXT'))
                        conn.commit()
                        print("✅ Columna 'observaciones' agregada exitosamente a la tabla vehiculos")
                    else:
                        print("ℹ️ La columna 'observaciones' ya existe en la tabla vehiculos")
                        
                elif db_type in ['postgresql', 'mysql']:
                    # Para PostgreSQL/MySQL - verificar si la columna existe
                    if db_type == 'postgresql':
                        check_query = """
                            SELECT column_name 
                            FROM information_schema.columns 
                            WHERE table_name = 'vehiculos' AND column_name = 'observaciones'
                        """
                    else:  # mysql
                        check_query = """
                            SELECT column_name 
                            FROM information_schema.columns 
                            WHERE table_name = 'vehiculos' AND column_name = 'observaciones'
                            AND table_schema = DATABASE()
                        """
                    
                    result = conn.execute(db.text(check_query))
                    columna_existe = result.fetchone() is not None
                    
                    if not columna_existe:
                        conn.execute(db.text('ALTER TABLE vehiculos ADD COLUMN observaciones TEXT'))
                        conn.commit()
                        print("✅ Columna 'observaciones' agregada exitosamente a la tabla vehiculos")
                    else:
                        print("ℹ️ La columna 'observaciones' ya existe en la tabla vehiculos")
                else:
                    print("❌ Tipo de base de datos no soportado")
                    return False
                    
            return True
            
        except Exception as e:
            print(f"❌ Error al agregar columna: {e}")
            return False

def downgrade():
    """Eliminar columna observaciones de la tabla vehiculos"""
    app = create_app()
    with app.app_context():
        try:
            with db.engine.connect() as conn:
                conn.execute(db.text('ALTER TABLE vehiculos DROP COLUMN observaciones'))
                conn.commit()
                print("✅ Columna 'observaciones' eliminada exitosamente de la tabla vehiculos")
            return True
        except Exception as e:
            print(f"❌ Error al eliminar columna: {e}")
            return False

if __name__ == '__main__':
    print("🚀 Iniciando migración para agregar campo 'observaciones'...")
    if upgrade():
        print("🎉 Migración completada exitosamente!")
    else:
        print("💥 Migración falló!")
        sys.exit(1)