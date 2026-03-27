from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_
from datetime import datetime

# Importaciones desde la raíz
from models import db, Usuario, Rol, UsuarioRol
from decorators import rol_requerido, admin_requerido, permiso_requerido
from utils.permisos import usuarios_requerido

usuarios_bp = Blueprint('usuarios', __name__)

@usuarios_bp.route('/usuarios')
@login_required
@usuarios_requerido('leer')
def listar_usuarios():
    """Listar todos los usuarios con paginación y búsqueda"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')
    estado = request.args.get('estado', 'todos')
    
    # Construir query con filtros
    query = Usuario.query
    
    if busqueda:
        query = query.filter(
            or_(
                Usuario.username.ilike(f'%{busqueda}%'),
                Usuario.email.ilike(f'%{busqueda}%'),
                Usuario.nombre_completo.ilike(f'%{busqueda}%')
            )
        )
    
    # Filtro por estado
    if estado == 'activos':
        query = query.filter(Usuario.activo == True)
    elif estado == 'inactivos':
        query = query.filter(Usuario.activo == False)
    
    usuarios_paginados = query.order_by(Usuario.fecha_creacion.desc()).paginate(
        page=pagina, per_page=10, error_out=False
    )
    
    return render_template('usuarios/listar.html',
                         usuarios=usuarios_paginados,
                         busqueda=busqueda,
                         estado=estado)

@usuarios_bp.route('/usuarios/crear', methods=['GET', 'POST'])
@login_required
@usuarios_requerido('crear')
def crear_usuario():
    """Crear un nuevo usuario"""
    roles = Rol.query.order_by(Rol.nombre_rol).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip()
            nombre_completo = request.form.get('nombre_completo', '').strip()
            password = request.form.get('password', '')
            confirmar_password = request.form.get('confirmar_password', '')
            roles_seleccionados = request.form.getlist('roles')
            activo = 'activo' in request.form
            
            # Validaciones básicas
            if not all([username, email, nombre_completo, password]):
                flash('Todos los campos obligatorios deben ser completados.', 'danger')
                return render_template('usuarios/crear.html', roles=roles)
            
            if password != confirmar_password:
                flash('Las contraseñas no coinciden.', 'danger')
                return render_template('usuarios/crear.html', roles=roles)
            
            if len(password) < 6:
                flash('La contraseña debe tener al menos 6 caracteres.', 'danger')
                return render_template('usuarios/crear.html', roles=roles)
            
            # Verificar unicidad
            if Usuario.query.filter_by(username=username).first():
                flash('Ya existe un usuario con este nombre de usuario.', 'danger')
                return render_template('usuarios/crear.html', roles=roles)
            
            if Usuario.query.filter_by(email=email).first():
                flash('Ya existe un usuario con este email.', 'danger')
                return render_template('usuarios/crear.html', roles=roles)
            
            if not roles_seleccionados:
                flash('Debe asignar al menos un rol al usuario.', 'danger')
                return render_template('usuarios/crear.html', roles=roles)
            
            # Crear nuevo usuario
            nuevo_usuario = Usuario(
                username=username,
                email=email,
                nombre_completo=nombre_completo,
                activo=activo
            )
            nuevo_usuario.set_password(password)
            
            # Asignar roles
            for rol_id in roles_seleccionados:
                rol = Rol.query.get(rol_id)
                if rol:
                    nuevo_usuario.roles.append(rol)
            
            db.session.add(nuevo_usuario)
            db.session.commit()
            
            flash(f'Usuario "{username}" creado exitosamente.', 'success')
            return redirect(url_for('usuarios.listar_usuarios'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al crear el usuario. Por favor intenta nuevamente.', 'danger')
    
    return render_template('usuarios/crear.html', roles=roles)

@usuarios_bp.route('/usuarios/<int:id>')
@login_required
@usuarios_requerido('leer')
def ver_usuario(id):
    """Ver detalles de un usuario específico"""
    usuario = Usuario.query.get_or_404(id)
    return render_template('usuarios/ver.html', usuario=usuario)

@usuarios_bp.route('/usuarios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@usuarios_requerido('actualizar')
def editar_usuario(id):
    """Editar un usuario existente"""
    usuario = Usuario.query.get_or_404(id)
    roles = Rol.query.order_by(Rol.nombre_rol).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip()
            nombre_completo = request.form.get('nombre_completo', '').strip()
            roles_seleccionados = request.form.getlist('roles')
            activo = 'activo' in request.form
            
            # Validaciones básicas
            if not all([username, email, nombre_completo]):
                flash('Todos los campos obligatorios deben ser completados.', 'danger')
                return render_template('usuarios/editar.html', usuario=usuario, roles=roles)
            
            # Verificar unicidad (excluyendo el usuario actual)
            usuario_existente = Usuario.query.filter(
                Usuario.username == username,
                Usuario.id != id
            ).first()
            if usuario_existente:
                flash('Ya existe otro usuario con este nombre de usuario.', 'danger')
                return render_template('usuarios/editar.html', usuario=usuario, roles=roles)
            
            usuario_existente = Usuario.query.filter(
                Usuario.email == email,
                Usuario.id != id
            ).first()
            if usuario_existente:
                flash('Ya existe otro usuario con este email.', 'danger')
                return render_template('usuarios/editar.html', usuario=usuario, roles=roles)
            
            if not roles_seleccionados:
                flash('Debe asignar al menos un rol al usuario.', 'danger')
                return render_template('usuarios/editar.html', usuario=usuario, roles=roles)
            
            # Actualizar usuario
            usuario.username = username
            usuario.email = email
            usuario.nombre_completo = nombre_completo
            usuario.activo = activo
            
            # Actualizar roles
            usuario.roles.clear()
            for rol_id in roles_seleccionados:
                rol = Rol.query.get(rol_id)
                if rol:
                    usuario.roles.append(rol)
            
            db.session.commit()
            
            flash(f'Usuario "{username}" actualizado exitosamente.', 'success')
            return redirect(url_for('usuarios.listar_usuarios'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el usuario. Por favor intenta nuevamente.', 'danger')
    
    return render_template('usuarios/editar.html', usuario=usuario, roles=roles)

@usuarios_bp.route('/usuarios/<int:id>/cambiar-password', methods=['GET', 'POST'])
@login_required
@usuarios_requerido('actualizar')
def cambiar_password(id):
    """Cambiar contraseña de un usuario (admin)"""
    usuario = Usuario.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            nueva_password = request.form.get('nueva_password', '')
            confirmar_password = request.form.get('confirmar_password', '')
            
            # Validaciones
            if not nueva_password:
                flash('La nueva contraseña es obligatoria.', 'danger')
                return render_template('usuarios/cambiar_password.html', usuario=usuario)
            
            if nueva_password != confirmar_password:
                flash('Las contraseñas no coinciden.', 'danger')
                return render_template('usuarios/cambiar_password.html', usuario=usuario)
            
            if len(nueva_password) < 6:
                flash('La contraseña debe tener al menos 6 caracteres.', 'danger')
                return render_template('usuarios/cambiar_password.html', usuario=usuario)
            
            # Cambiar contraseña
            usuario.set_password(nueva_password)
            db.session.commit()
            
            flash(f'Contraseña de "{usuario.username}" cambiada exitosamente.', 'success')
            return redirect(url_for('usuarios.listar_usuarios'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al cambiar la contraseña. Por favor intenta nuevamente.', 'danger')
    
    return render_template('usuarios/cambiar_password.html', usuario=usuario)

@usuarios_bp.route('/usuarios/<int:id>/toggle-activo', methods=['POST'])
@login_required
@usuarios_requerido('actualizar')
def toggle_activo(id):
    """Activar/desactivar usuario"""
    if id == current_user.id:
        flash('No puedes desactivar tu propio usuario.', 'danger')
        return redirect(url_for('usuarios.listar_usuarios'))
    
    usuario = Usuario.query.get_or_404(id)
    
    try:
        usuario.activo = not usuario.activo
        estado = "activado" if usuario.activo else "desactivado"
        db.session.commit()
        
        flash(f'Usuario "{usuario.username}" {estado} exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al cambiar el estado del usuario.', 'danger')
    
    return redirect(url_for('usuarios.listar_usuarios'))

@usuarios_bp.route('/perfil')
@login_required
def perfil():
    """Ver perfil del usuario actual"""
    return render_template('usuarios/perfil.html')

@usuarios_bp.route('/perfil/editar', methods=['GET', 'POST'])
@login_required
def editar_perfil():
    """Editar perfil del usuario actual"""
    if request.method == 'POST':
        try:
            email = request.form.get('email', '').strip()
            nombre_completo = request.form.get('nombre_completo', '').strip()
            
            # Validaciones
            if not all([email, nombre_completo]):
                flash('Todos los campos obligatorios deben ser completados.', 'danger')
                return render_template('usuarios/editar_perfil.html')
            
            # Verificar unicidad de email
            usuario_existente = Usuario.query.filter(
                Usuario.email == email,
                Usuario.id != current_user.id
            ).first()
            if usuario_existente:
                flash('Ya existe otro usuario con este email.', 'danger')
                return render_template('usuarios/editar_perfil.html')
            
            # Actualizar perfil
            current_user.email = email
            current_user.nombre_completo = nombre_completo
            db.session.commit()
            
            flash('Perfil actualizado exitosamente.', 'success')
            return redirect(url_for('usuarios.perfil'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el perfil. Por favor intenta nuevamente.', 'danger')
    
    return render_template('usuarios/editar_perfil.html')

@usuarios_bp.route('/perfil/cambiar-password', methods=['GET', 'POST'])
@login_required
def cambiar_password_perfil():
    """Cambiar contraseña del usuario actual"""
    if request.method == 'POST':
        try:
            password_actual = request.form.get('password_actual', '')
            nueva_password = request.form.get('nueva_password', '')
            confirmar_password = request.form.get('confirmar_password', '')
            
            # Validaciones
            if not all([password_actual, nueva_password, confirmar_password]):
                flash('Todos los campos son obligatorios.', 'danger')
                return render_template('usuarios/cambiar_password_perfil.html')
            
            if not current_user.check_password(password_actual):
                flash('La contraseña actual es incorrecta.', 'danger')
                return render_template('usuarios/cambiar_password_perfil.html')
            
            if nueva_password != confirmar_password:
                flash('Las nuevas contraseñas no coinciden.', 'danger')
                return render_template('usuarios/cambiar_password_perfil.html')
            
            if len(nueva_password) < 6:
                flash('La nueva contraseña debe tener al menos 6 caracteres.', 'danger')
                return render_template('usuarios/cambiar_password_perfil.html')
            
            # Cambiar contraseña
            current_user.set_password(nueva_password)
            db.session.commit()
            
            flash('Contraseña cambiada exitosamente.', 'success')
            return redirect(url_for('usuarios.perfil'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al cambiar la contraseña. Por favor intenta nuevamente.', 'danger')
    
    return render_template('usuarios/cambiar_password_perfil.html')