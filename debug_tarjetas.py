# debug_tarjetas.py

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from app import create_app
from models import Tarjeta

app = create_app()

with app.app_context():
    print("--- DIAGNÓSTICO DE TARJETAS EN BASE DE DATOS ---")
    print(f"{'NÚMERO':<20} | {'ESTADO (REAL)':<25} | {'SALDO'}")
    print("-" * 60)
    
    todas = Tarjeta.query.all()
    
    if not todas:
        print("❌ ¡No hay tarjetas en la base de datos!")
    else:
        activas_encontradas = 0
        for t in todas:
            # Muestro el estado con corchetes para ver si hay espacios invisibles
            print(f"{t.numero_tarjeta:<20} | '[{t.estado}]'.center(23) | ${t.saldo_actual}")
            if t.estado == 'Activa':
                activas_encontradas += 1
        
        print("-" * 60)
        if activas_encontradas == 0:
            print("⚠️ EL PROBLEMA: Ninguna tarjeta tiene el estado exacto 'Activa'.")
            print("💡 SOLUCIÓN: Edita las tarjetas en el sistema y asegúrate de seleccionar 'Activa'.")
        else:
            print(f"✅ Hay {activas_encontradas} tarjetas activas. Si no salen en el dropdown, hay un error en el código.")