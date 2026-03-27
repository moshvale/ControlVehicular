from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_

from models import db, Rol, Permiso, RolPermiso, Usuario
from decorators import admin_requerido, rol_requerido, permiso_requerido
from utils.permisos import roles_requerido

roles_permisos_bp = Blueprint('roles_permisos', __name__)

# Lista de módulos y acciones predefinidas
MODULOS_PERMISOS = {
    'vehiculos': ['crear', 'leer', 'actualizar', 'eliminar', 'administrar'],
    'gasolina': ['crear', 'leer', 'actualizar', 'eliminar', 'administrar'],
    'servicios': ['crear', 'leer', 'actualizar', 'eliminar', 'administrar'],
    'impuestos': ['crear', 'leer', 'actualizar', 'eliminar', 'administrar'],
    'usuarios': ['crear', 'leer', 'actualizar', 'eliminar', 'administrar'],
    'roles': ['crear', 'leer', 'actualizar', 'eliminar', 'administrar'],
    'reportes': ['generar', 'exportar', 'administrar', 'leer'],
    'tarjetas': ['crear', 'leer', 'actualizar', 'eliminar', 'transferir']
}

@roles_permisos_bp.route('/roles')
@login_required
@admin_requerido
def listar_roles():
    """Listar todos los roles con paginación"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')
    
    # Construir query con filtros
    query = Rol.query
    
    if busqueda:
        query = query.filter(
            or_(
                Rol.nombre_rol.ilike(f'%{busqueda}%'),
                Rol.descripcion.ilike(f'%{busqueda}%')
            )
        )
    
    roles_paginados = query.order_by(Rol.nombre_rol).paginate(
        page=pagina, per_page=10, error_out=False
    )
    
    # Precargar el conteo de usuarios para cada rol
    roles_con_conteo = []
    for rol in roles_paginados.items:
        conteo_usuarios = rol.usuarios.count()
        roles_con_conteo.append({
            'rol': rol,
            'conteo_usuarios': conteo_usuarios
        })
    
    return render_template('roles/listar.html',
                         roles=roles_paginados,
                         roles_con_conteo=roles_con_conteo,
                         busqueda=busqueda)

@roles_permisos_bp.route('/roles/crear', methods=['GET', 'POST'])
@login_required
@admin_requerido
def crear_rol():
    """Crear un nuevo rol"""
    if request.method == 'POST':
        try:
            nombre_rol = request.form.get('nombre_rol', '').strip()
            descripcion = request.form.get('descripcion', '').strip()
            
            # Validaciones básicas
            if not nombre_rol:
                flash('El nombre del rol es obligatorio.', 'danger')
                return render_template('roles/crear.html')
            
            # Verificar unicidad
            if Rol.query.filter_by(nombre_rol=nombre_rol).first():
                flash('Ya existe un rol con este nombre.', 'danger')
                return render_template('roles/crear.html')
            
            # Crear nuevo rol
            nuevo_rol = Rol(
                nombre_rol=nombre_rol,
                descripcion=descripcion or None
            )
            
            db.session.add(nuevo_rol)
            db.session.commit()
            
            flash(f'Rol "{nombre_rol}" creado exitosamente.', 'success')
            return redirect(url_for('roles_permisos.gestionar_permisos', id=nuevo_rol.id))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al crear el rol. Por favor intenta nuevamente.', 'danger')
    
    return render_template('roles/crear.html')

@roles_permisos_bp.route('/roles/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@admin_requerido
def editar_rol(id):
    """Editar un rol existente"""
    rol = Rol.query.get_or_404(id)
    
    # No permitir editar roles del sistema
    if rol.nombre_rol in ['Super Administrador']:
        flash('No se puede editar este rol del sistema.', 'danger')
        return redirect(url_for('roles_permisos.listar_roles'))
    
    if request.method == 'POST':
        try:
            nombre_rol = request.form.get('nombre_rol', '').strip()
            descripcion = request.form.get('descripcion', '').strip()
            
            # Validaciones básicas
            if not nombre_rol:
                flash('El nombre del rol es obligatorio.', 'danger')
                return render_template('roles/editar.html', rol=rol)
            
            # Verificar unicidad (excluyendo el rol actual)
            rol_existente = Rol.query.filter(
                Rol.nombre_rol == nombre_rol,
                Rol.id != id
            ).first()
            if rol_existente:
                flash('Ya existe otro rol con este nombre.', 'danger')
                return render_template('roles/editar.html', rol=rol)
            
            # Actualizar rol
            rol.nombre_rol = nombre_rol
            rol.descripcion = descripcion or None
            
            db.session.commit()
            
            flash(f'Rol "{nombre_rol}" actualizado exitosamente.', 'success')
            return redirect(url_for('roles_permisos.listar_roles'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el rol. Por favor intenta nuevamente.', 'danger')
    
    return render_template('roles/editar.html', rol=rol)

@roles_permisos_bp.route('/roles/<int:id>/eliminar', methods=['POST'])
@login_required
@admin_requerido
def eliminar_rol(id):
    """Eliminar un rol"""
    rol = Rol.query.get_or_404(id)
    
    # No permitir eliminar roles del sistema
    if rol.nombre_rol in ['Super Administrador']:
        flash('No se puede eliminar este rol del sistema.', 'danger')
        return redirect(url_for('roles_permisos.listar_roles'))
    
    # Verificar si hay usuarios con este rol
    usuarios_con_rol = Usuario.query.filter(Usuario.roles.any(id=id)).count()
    if usuarios_con_rol > 0:
        flash(f'No se puede eliminar el rol "{rol.nombre_rol}" porque tiene {usuarios_con_rol} usuario(s) asignado(s).', 'danger')
        return redirect(url_for('roles_permisos.listar_roles'))
    
    try:
        # Eliminar permisos asociados
        RolPermiso.query.filter_by(rol_id=id).delete()
        
        # Eliminar rol
        db.session.delete(rol)
        db.session.commit()
        
        flash(f'Rol "{rol.nombre_rol}" eliminado exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al eliminar el rol.', 'danger')
    
    return redirect(url_for('roles_permisos.listar_roles'))

@roles_permisos_bp.route('/roles/<int:id>/gestionar-permisos', methods=['GET', 'POST'])
@login_required
@admin_requerido
def gestionar_permisos(id):
    """Gestionar permisos de un rol"""
    rol = Rol.query.get_or_404(id)
    
    # Inicializar permisos si es la primera vez
    if request.method == 'GET':
        inicializar_permisos_sistema()
    
    if request.method == 'POST':
        try:
            # Obtener permisos seleccionados
            permisos_seleccionados = request.form.getlist('permisos')
            
            # Limpiar permisos actuales
            RolPermiso.query.filter_by(rol_id=id).delete()
            
            # Asignar nuevos permisos
            for permiso_id in permisos_seleccionados:
                rol_permiso = RolPermiso(rol_id=id, permiso_id=int(permiso_id))
                db.session.add(rol_permiso)
            
            db.session.commit()
            
            flash(f'Permisos del rol "{rol.nombre_rol}" actualizados exitosamente.', 'success')
            return redirect(url_for('roles_permisos.listar_roles'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar los permisos. Por favor intenta nuevamente.', 'danger')
    
    # Obtener todos los permisos disponibles
    permisos = Permiso.query.order_by(Permiso.modulo, Permiso.accion).all()
    
    # Obtener permisos actuales del rol
    permisos_actuales = [rp.permiso_id for rp in RolPermiso.query.filter_by(rol_id=id).all()]
    
    # Agrupar permisos por módulo
    permisos_por_modulo = {}
    for permiso in permisos:
        if permiso.modulo not in permisos_por_modulo:
            permisos_por_modulo[permiso.modulo] = []
        permisos_por_modulo[permiso.modulo].append(permiso)
    
    return render_template('roles/gestionar_permisos.html',
                         rol=rol,
                         permisos_por_modulo=permisos_por_modulo,
                         permisos_actuales=permisos_actuales)

@roles_permisos_bp.route('/roles/<int:id>/clonar', methods=['POST'])
@login_required
@admin_requerido
def clonar_rol(id):
    """Clonar un rol existente"""
    rol_original = Rol.query.get_or_404(id)
    
    try:
        # Crear nuevo rol
        nuevo_rol = Rol(
            nombre_rol=f"{rol_original.nombre_rol} (Copia)",
            descripcion=f"Copia de {rol_original.descripcion}" if rol_original.descripcion else None
        )
        
        db.session.add(nuevo_rol)
        db.session.flush()  # Para obtener el ID del nuevo rol
        
        # Clonar permisos
        permisos_original = RolPermiso.query.filter_by(rol_id=id).all()
        for permiso_orig in permisos_original:
            nuevo_permiso = RolPermiso(
                rol_id=nuevo_rol.id,
                permiso_id=permiso_orig.permiso_id
            )
            db.session.add(nuevo_permiso)
        
        db.session.commit()
        
        flash(f'Rol "{rol_original.nombre_rol}" clonado exitosamente.', 'success')
        return redirect(url_for('roles_permisos.gestionar_permisos', id=nuevo_rol.id))
        
    except Exception as e:
        db.session.rollback()
        flash('Error al clonar el rol. Por favor intenta nuevamente.', 'danger')
    
    return redirect(url_for('roles_permisos.listar_roles'))

@roles_permisos_bp.route('/api/permisos/verificar')
@login_required
def api_verificar_permiso():
    """API para verificar si el usuario actual tiene un permiso específico"""
    modulo = request.args.get('modulo')
    accion = request.args.get('accion')
    
    if not modulo or not accion:
        return jsonify({'error': 'Módulo y acción son requeridos'}), 400
    
    tiene_permiso = current_user.tiene_permiso(f'{modulo}.{accion}')
    
    return jsonify({
        'modulo': modulo,
        'accion': accion,
        'tiene_permiso': tiene_permiso
    })

@roles_permisos_bp.route('/permisos')
@login_required
@admin_requerido
def listar_permisos():
    """Listar todos los permisos del sistema"""
    permisos = Permiso.query.order_by(Permiso.modulo, Permiso.accion).all()
    
    # Agrupar permisos por módulo
    permisos_por_modulo = {}
    for permiso in permisos:
        if permiso.modulo not in permisos_por_modulo:
            permisos_por_modulo[permiso.modulo] = []
        permisos_por_modulo[permiso.modulo].append(permiso)
    
    # Obtener conteo de roles por permiso
    permisos_con_conteo = []
    for permiso in permisos:
        conteo_roles = RolPermiso.query.filter_by(permiso_id=permiso.id).count()
        permisos_con_conteo.append({
            'permiso': permiso,
            'conteo_roles': conteo_roles
        })
    
    return render_template('roles/permisos.html',
                         permisos_por_modulo=permisos_por_modulo,
                         permisos_con_conteo=permisos_con_conteo)

def inicializar_permisos_sistema():
    """Inicializar los permisos del sistema"""
    try:
        # Verificar si ya existen permisos
        if Permiso.query.count() > 0:
            return
        
        # Crear permisos para cada módulo y acción
        for modulo, acciones in MODULOS_PERMISOS.items():
            for accion in acciones:
                nombre_permiso = f'{modulo}.{accion}'
                
                # Verificar si ya existe
                if not Permiso.query.filter_by(nombre_permiso=nombre_permiso).first():
                    permiso = Permiso(
                        nombre_permiso=nombre_permiso,
                        modulo=modulo,
                        accion=accion
                    )
                    db.session.add(permiso)
        
        db.session.commit()
        print("✅ Permisos del sistema inicializados correctamente")
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Error al inicializar permisos: {e}")

# Función para inicializar permisos al iniciar la aplicación
def inicializar_permisos_al_inicio(app):
    """Inicializar permisos cuando se inicia la aplicación"""
    with app.app_context():
        inicializar_permisos_sistema()