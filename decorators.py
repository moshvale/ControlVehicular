from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user

def rol_requerido(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Por favor inicia sesión para acceder a esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            # Verificar si el usuario tiene al menos uno de los roles requeridos
            user_roles = [rol.nombre_rol for rol in current_user.roles]
            if not any(role in user_roles for role in roles):
                flash('No tienes permisos para acceder a esta página.', 'danger')
                return redirect(url_for('dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_requerido(f):
    return rol_requerido('Super Administrador', 'Administrador')(f)

# Nuevo decorador para permisos
def permiso_requerido(nombre_permiso):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Por favor inicia sesión para acceder a esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            # Super Administrador tiene acceso completo
            if current_user.tiene_rol('Super Administrador'):
                return f(*args, **kwargs)
            
            # Verificar permiso específico
            if not current_user.tiene_permiso(nombre_permiso):
                flash('No tienes permisos para acceder a esta página.', 'danger')
                return redirect(url_for('dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator