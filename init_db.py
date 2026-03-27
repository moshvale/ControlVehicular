from app import create_app
from models import db, Usuario, Rol

def init_database():
    app = create_app()
    
    with app.app_context():
        # Crear todas las tablas
        db.create_all()
        
        # Verificar si ya existe el usuario administrador
        admin_exists = Usuario.query.filter_by(username='admin').first()
        
        if not admin_exists:
            print("Creando usuario administrador inicial...")
            
            # Crear rol de Super Administrador
            super_admin_rol = Rol(nombre_rol='Super Administrador', 
                                descripcion='Acceso completo al sistema')
            db.session.add(super_admin_rol)
            
            # Crear usuario administrador
            admin = Usuario(
                username='admin',
                email='admin@sistema.com',
                nombre_completo='Administrador del Sistema'
            )
            admin.set_password('admin123')  # Contraseña temporal
            admin.roles.append(super_admin_rol)
            
            db.session.add(admin)
            db.session.commit()
            
            print("✅ Usuario administrador creado:")
            print("   Usuario: admin")
            print("   Email: admin@sistema.com")
            print("   Contraseña: admin123")
            print("")
            print("⚠️  IMPORTANTE: Cambia la contraseña después del primer acceso!")
        else:
            print("✅ La base de datos ya está inicializada")
        
        print("🎉 Base de datos inicializada correctamente")

if __name__ == '__main__':
    init_database()