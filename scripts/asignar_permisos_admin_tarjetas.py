# scripts/asignar_permisos_admin_tarjetas.py

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from models import db, Permiso, Rol

def ejecutar_mantenimiento():
    app = create_app()
    
    with app.app_context():
        print("🔍 PASO 1: Verificando Roles...")
        
        # 1. Verificar y Crear Roles si faltan
        rol_super = Rol.query.filter_by(nombre_rol='Super Administrador').first()
        if not rol_super:
            print("   ⚠️ Rol 'Super Administrador' creado.")
            rol_super = Rol(nombre_rol='Super Administrador', descripcion='Acceso total')
            db.session.add(rol_super)
        
        rol_admin = Rol.query.filter_by(nombre_rol='Administrador').first()
        if not rol_admin:
            print("   ⚠️ Rol 'Administrador' creado.")
            rol_admin = Rol(nombre_rol='Administrador', descripcion='Gestión Operativa')
            db.session.add(rol_admin)
            
        db.session.commit()

        print("\n📝 PASO 2: Creando/Verificando Permisos en la Base de Datos...")
        
        # Lista de permisos requeridos para el sistema
        permisos_requeridos = [
            'tarjetas.crear',
            'tarjetas.leer',
            'tarjetas.actualizar',
            'tarjetas.eliminar',
            'tarjetas.transferir'
        ]

        for nombre_permiso in permisos_requeridos:
            # Verificamos si existe
            permiso = Permiso.query.filter_by(nombre_permiso=nombre_permiso).first()
            
            if not permiso:
                # SI NO EXISTE, LO CREAMOS AUTOMÁTICAMENTE
                modulo, accion = nombre_permiso.split('.')
                nuevo_permiso = Permiso(
                    nombre_permiso=nombre_permiso,
                    modulo=modulo,
                    accion=accion
                )
                db.session.add(nuevo_permiso)
                print(f"   ✨ Permiso '{nombre_permiso}' CREADO en la DB.")
            else:
                print(f"   ✅ Permiso '{nombre_permiso}' ya existe.")
        
        db.session.commit() # Guardamos los nuevos permisos

        print("\n🔗 PASO 3: Asignando Permisos a Roles...")
        
        # Recorremos de nuevo para asignar (ahora que ya están seguros en la DB)
        for nombre_permiso in permisos_requeridos:
            permiso = Permiso.query.filter_by(nombre_permiso=nombre_permiso).first()
            
            # Asignar a Administrador
            if permiso not in rol_admin.permisos:
                rol_admin.permisos.append(permiso)
                print(f"   🔓 Asignado a 'Administrador': {nombre_permiso}")
            
            # Asignar a Super Admin
            if permiso not in rol_super.permisos:
                rol_super.permisos.append(permiso)

        db.session.commit()
        print("\n🎉 ¡Éxito! La base de datos está sincronizada y los permisos han sido asignados.")
        print("   - Roles verificados.")
        print("   - Permisos de tarjetas creados.")
        print("   - Administradores tienen acceso completo al módulo financiero.")

if __name__ == '__main__':
    ejecutar_mantenimiento()