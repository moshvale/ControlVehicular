from functools import wraps
from flask import flash, redirect, url_for, request, jsonify
from flask_login import current_user

def permiso_requerido(nombre_permiso):
    """
    Decorador para verificar si el usuario tiene un permiso específico
    """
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

def permisos_requeridos(*nombres_permisos):
    """
    Decorador para verificar si el usuario tiene al menos uno de los permisos especificados
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Por favor inicia sesión para acceder a esta página.', 'warning')
                return redirect(url_for('auth.login'))
            
            # Super Administrador tiene acceso completo
            if current_user.tiene_rol('Super Administrador'):
                return f(*args, **kwargs)
            
            # Verificar si tiene al menos uno de los permisos
            tiene_permiso = any(current_user.tiene_permiso(permiso) for permiso in nombres_permisos)
            
            if not tiene_permiso:
                flash('No tienes permisos para acceder a esta página.', 'danger')
                return redirect(url_for('dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Decoradores específicos por módulo

def vehiculos_requerido(accion):
    """Decorador para permisos de vehículos"""
    return permiso_requerido(f'vehiculos.{accion}')

def gasolina_requerido(accion):
    """Decorador para permisos de gasolina"""
    return permiso_requerido(f'gasolina.{accion}')

def servicios_requerido(accion):
    """Decorador para permisos de servicios"""
    return permiso_requerido(f'servicios.{accion}')

def impuestos_requerido(accion):
    """Decorador para permisos de impuestos"""
    return permiso_requerido(f'impuestos.{accion}')

def usuarios_requerido(accion):
    """Decorador para permisos de usuarios"""
    return permiso_requerido(f'usuarios.{accion}')

def roles_requerido(accion):
    """Decorador para permisos de roles"""
    return permiso_requerido(f'roles.{accion}')

def reportes_requerido(accion):
    """Decorador para permisos de reportes"""
    return permiso_requerido(f'reportes.{accion}')

# Funciones helper para templates

def tiene_permiso_template(nombre_permiso):
    """Función para usar en templates para verificar permisos"""
    if not current_user.is_authenticated:
        return False
    
    if current_user.tiene_rol('Super Administrador'):
        return True
    
    return current_user.tiene_permiso(nombre_permiso)

def puede_crear_vehiculos():
    return tiene_permiso_template('vehiculos.crear')

def puede_editar_vehiculos():
    return tiene_permiso_template('vehiculos.actualizar')

def puede_eliminar_vehiculos():
    return tiene_permiso_template('vehiculos.eliminar')

def puede_crear_gasolina():
    return tiene_permiso_template('gasolina.crear')

def puede_editar_gasolina():
    return tiene_permiso_template('gasolina.actualizar')

def puede_eliminar_gasolina():
    return tiene_permiso_template('gasolina.eliminar')

def puede_crear_servicios():
    return tiene_permiso_template('servicios.crear')

def puede_editar_servicios():
    return tiene_permiso_template('servicios.actualizar')

def puede_eliminar_servicios():
    return tiene_permiso_template('servicios.eliminar')

def puede_crear_impuestos():
    return tiene_permiso_template('impuestos.crear')

def puede_editar_impuestos():
    return tiene_permiso_template('impuestos.actualizar')

def puede_eliminar_impuestos():
    return tiene_permiso_template('impuestos.eliminar')

def puede_administrar_usuarios():
    return tiene_permiso_template('usuarios.administrar')

def puede_administrar_roles():
    return tiene_permiso_template('roles.administrar')

# Funciones para permisos de reportes
def puede_generar_reportes():
    return tiene_permiso_template('reportes.generar')

def puede_exportar_reportes():
    return tiene_permiso_template('reportes.exportar')

def puede_leer_reportes():
    return tiene_permiso_template('reportes.leer')

def puede_administrar_reportes():
    return tiene_permiso_template('reportes.administrar')

# Registrar funciones en el contexto de la aplicación
def register_permisos_context(app):
    @app.context_processor
    def inject_permisos():
        return {
            'tiene_permiso': tiene_permiso_template,
            'puede_crear_vehiculos': puede_crear_vehiculos,
            'puede_editar_vehiculos': puede_editar_vehiculos,
            'puede_eliminar_vehiculos': puede_eliminar_vehiculos,
            'puede_crear_gasolina': puede_crear_gasolina,
            'puede_editar_gasolina': puede_editar_gasolina,
            'puede_eliminar_gasolina': puede_eliminar_gasolina,
            'puede_crear_servicios': puede_crear_servicios,
            'puede_editar_servicios': puede_editar_servicios,
            'puede_eliminar_servicios': puede_eliminar_servicios,
            'puede_crear_impuestos': puede_crear_impuestos,
            'puede_editar_impuestos': puede_editar_impuestos,
            'puede_eliminar_impuestos': puede_eliminar_impuestos,
            'puede_administrar_usuarios': puede_administrar_usuarios,
            'puede_administrar_roles': puede_administrar_roles,
            'puede_generar_reportes': puede_generar_reportes,
            'puede_exportar_reportes': puede_exportar_reportes,
            'puede_leer_reportes': puede_leer_reportes,
            'puede_administrar_reportes': puede_administrar_reportes,
        }