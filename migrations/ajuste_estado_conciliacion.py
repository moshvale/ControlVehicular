# migrations/ajuste_estado_conciliacion.py

import sys
import os
# --- FIX DE RUTA ---
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from models import db, Tarjeta, Gasolina
from datetime import datetime

def run_ajuste():
    """
    Este script ajusta el estado de las tarjetas que fueron migradas automáticamente
    en el paso anterior. Las marca como 'Por Conciliar' para indicar que su saldo
    es cero y requiere ajuste manual según el estado real de la tarjeta física.
    """
    app = create_app()
    
    with app.app_context():
        print("🔍 Paso 1: Identificando tarjetas migradas para ajuste de estado...")
        
        # Buscamos tarjetas que tengan saldo 0.0 y estado 'Activa'.
        # Asumimos que las tarjetas que se crearon automáticamente en la migración
        # tienen saldo 0 y están activas. Si el usuario ya puso saldo, no la tocamos.
        tarjetas_candidatas = Tarjeta.query.filter_by(
            saldo_actual=0.0
        ).filter_by(
            estado='Activa'
        ).all()
        
        if not tarjetas_candidatas:
            print("ℹ️ No se encontraron tarjetas recién migradas con saldo 0 para ajustar.")
            print("   (Probablemente ya fueron procesadas o tienen saldo asignado).")
        else:
            print(f"📋 Se encontraron {len(tarjetas_candidatas)} tarjetas para ajustar.")
            print("   Pasando estado a 'Por Conciliar' (Auditoría)...")
            
            for tarjeta in tarjetas_candidatas:
                tarjeta.estado = 'Por Conciliar'
                # Opcional: Agregar observación de auditoría si tuviera campo notas
            
            db.session.commit()
            print("✅ Ajuste completado. Las tarjetas ahora están marcadas para conciliación.")
            print("   📝 RECUERDE: Verifique los saldos reales físicos y actualícelos en el módulo de Tarjetas.")

        # VERIFICACIÓN FINAL
        print("\n📊 REPORTE ACTUAL DE TARJETAS:")
        print(f"{'NÚMERO':<20} | {'ESTADO':<15} | {'SALDO':<10}")
        print("-" * 50)
        todas = Tarjeta.query.all()
        if not todas:
            print("   (No hay tarjetas registradas)")
        else:
            for t in todas:
                print(f"{t.numero_tarjeta:<20} | {t.estado:<15} | ${t.saldo_actual:<10.2f}")

if __name__ == '__main__':
    run_ajuste()