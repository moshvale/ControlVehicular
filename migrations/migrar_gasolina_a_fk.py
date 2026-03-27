# migrations/migrar_gasolina_a_fk.py

import sys
import os
# --- FIX DE RUTA ---
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from models import db, Tarjeta
import sqlite3

def restaurar_si_es_necesario():
    """
    Detecta si una migración anterior falló y restauró el estado original.
    Si existe 'gasolina_backup', borra la 'gasolina' parcial y renombra la backup.
    """
    conn = sqlite3.connect('instance/vehicular_control.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='gasolina_backup'")
    
    if cursor.fetchone():
        print("🚨 Se detectó una migración fallida anterior.")
        print("🔧 Restaurando el estado original de la base de datos...")
        
        try:
            # 1. Borrar la tabla nueva (incompleta) si existe
            cursor.execute("DROP TABLE IF EXISTS gasolina")
            
            # 2. Renombrar la backup a gasolina
            cursor.execute("ALTER TABLE gasolina_backup RENAME TO gasolina")
            
            conn.commit()
            print("✅ Estado restaurado exitosamente. Procediendo con la migración limpia...")
        except Exception as e:
            print(f"❌ Error al restaurar: {e}")
            conn.close()
            raise
            
    conn.close()

def run_migration():
    # EJECUTAR LIMPIEZA PREVIA
    restaurar_si_es_necesario()
    
    app = create_app()
    
    with app.app_context():
        # PASO 1: Sincronizar tarjetas existentes
        print("🔍 Paso 1: Sincronizando tarjetas existentes con la tabla maestra...")
        
        conn = sqlite3.connect('instance/vehicular_control.db')
        cursor = conn.cursor()
        
        # Verificar que la tabla gasolina existe
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='gasolina'")
        if not cursor.fetchone():
            print("⚠️ La tabla 'gasolina' no existe. Saliendo.")
            conn.close()
            return

        # Intentamos buscar tarjetas viejas
        try:
            cursor.execute("SELECT DISTINCT tarjeta_gasolina FROM gasolina WHERE tarjeta_gasolina IS NOT NULL AND tarjeta_gasolina != ''")
            tarjetas_viejas = cursor.fetchall()
        except sqlite3.OperationalError:
            print("⚠️ No se encontró la columna tarjeta_gasolina. Se creará la tabla nueva sin datos históricos.")
            tarjetas_viejas = []
        
        if not tarjetas_viejas:
            print("ℹ️ No se encontraron tarjetas históricas para crear.")
        else:
            for (numero,) in tarjetas_viejas:
                tarjeta_obj = Tarjeta.query.filter_by(numero_tarjeta=numero).first()
                if not tarjeta_obj:
                    tarjeta_obj = Tarjeta(numero_tarjeta=numero, saldo_actual=0.0, estado='Activa')
                    db.session.add(tarjeta_obj)
                    db.session.commit()
                    print(f"   ✅ Tarjeta '{numero}' creada y sincronizada.")
        
        conn.close()
        
        # PASO 2: Reconstrucción de la tabla Gasolina
        print("\n🔨 Paso 2: Reconstruyendo tabla gasolina con nueva columna...")
        
        sql_script = """
        PRAGMA foreign_keys=OFF;
        
        -- 1. Renombrar tabla actual
        ALTER TABLE gasolina RENAME TO gasolina_backup;
        
        -- 2. Crear nueva tabla con estructura actualizada (tarjeta_id en lugar de tarjeta_gasolina)
        CREATE TABLE gasolina (
            id INTEGER PRIMARY KEY,
            vehiculo_id INTEGER NOT NULL,
            tarjeta_id INTEGER,
            fecha DATE NOT NULL,
            soporte_documental VARCHAR(255),
            cantidad_dispersada FLOAT,
            destino VARCHAR(200),
            kilometraje_inicial INTEGER,
            kilometraje_final INTEGER,
            nivel_gasolina_inicial VARCHAR(50),
            nivel_gasolina_final VARCHAR(50),
            observaciones TEXT,
            usuario_creacion_id INTEGER,
            ticket_cliente VARCHAR(100),
            url_documento_soporte VARCHAR(500),
            FOREIGN KEY(vehiculo_id) REFERENCES vehiculos (id),
            FOREIGN KEY(tarjeta_id) REFERENCES tarjetas (id),
            FOREIGN KEY(usuario_creacion_id) REFERENCES usuarios (id)
        );
        
        -- 3. Copiar datos usando Subconsulta
        INSERT INTO gasolina (id, vehiculo_id, tarjeta_id, fecha, soporte_documental, cantidad_dispersada, destino, kilometraje_inicial, kilometraje_final, nivel_gasolina_inicial, nivel_gasolina_final, observaciones, usuario_creacion_id, ticket_cliente, url_documento_soporte)
        SELECT 
            id, 
            vehiculo_id, 
            (SELECT id FROM tarjetas WHERE numero_tarjeta = gasolina_backup.tarjeta_gasolina LIMIT 1),
            fecha, 
            soporte_documental, 
            cantidad_dispersada, 
            destino, 
            kilometraje_inicial, 
            kilometraje_final, 
            nivel_gasolina_inicial, 
            nivel_gasolina_final, 
            observaciones, 
            usuario_creacion_id, 
            ticket_cliente, 
            url_documento_soporte
        FROM gasolina_backup;
        
        -- 4. Eliminar tabla vieja
        DROP TABLE gasolina_backup;
        
        PRAGMA foreign_keys=ON;
        """

        # Conexión cruda para ejecutar el script
        conn = sqlite3.connect('instance/vehicular_control.db')
        cursor = conn.cursor()
        cursor.executescript(sql_script)
        conn.commit()
        conn.close()
        
        print("✅ Migración completada exitosamente.")
        print("📊 La tabla gasolina ha sido actualizada.")

if __name__ == '__main__':
    run_migration()