from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from models import db, Servicio, Vehiculo
from decorators import rol_requerido

servicios_bp = Blueprint('servicios', __name__)

@servicios_bp.route('/servicios')
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def listar_servicios():
    """Listar todos los servicios con paginación"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')
    vehiculo_id = request.args.get('vehiculo_id', type=int)
    tipo_servicio = request.args.get('tipo_servicio', '')
    
    # Construir query con filtros
    query = Servicio.query.join(Vehiculo)
    
    if busqueda:
        query = query.filter(
            Vehiculo.placa_nueva.ilike(f'%{busqueda}%') |
            Vehiculo.placa_anterior.ilike(f'%{busqueda}%') |
            Vehiculo.vehiculo.ilike(f'%{busqueda}%') |
            Servicio.tipo_servicio.ilike(f'%{busqueda}%') |
            Servicio.observaciones.ilike(f'%{busqueda}%')
        )
    
    if vehiculo_id:
        query = query.filter(Servicio.vehiculo_id == vehiculo_id)
    
    if tipo_servicio:
        query = query.filter(Servicio.tipo_servicio == tipo_servicio)
    
    servicios_paginados = query.order_by(Servicio.fecha.desc()).paginate(
        page=pagina, per_page=10, error_out=False
    )
    
    # Obtener vehículos para el filtro
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    # Obtener tipos de servicio únicos para el filtro
    tipos_servicio = db.session.query(Servicio.tipo_servicio).distinct().all()
    tipos_servicio = [tipo[0] for tipo in tipos_servicio if tipo[0]]
    
    return render_template('servicios/listar.html', 
                         servicios=servicios_paginados,
                         busqueda=busqueda,
                         vehiculo_id=vehiculo_id,
                         tipo_servicio=tipo_servicio,
                         vehiculos=vehiculos,
                         tipos_servicio=tipos_servicio)

@servicios_bp.route('/servicios/crear', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def crear_servicio():
    """Crear un nuevo servicio"""
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            vehiculo_id = request.form.get('vehiculo_id', type=int)
            fecha_str = request.form.get('fecha', '').strip()
            tipo_servicio = request.form.get('tipo_servicio', '').strip()
            cantidad_dispersada = request.form.get('cantidad_dispersada', type=float)
            observaciones = request.form.get('observaciones', '').strip()
            url_documento_soporte = request.form.get('url_documento_soporte', '').strip()
            
            # Validaciones básicas
            if not vehiculo_id:
                flash('Debe seleccionar un vehículo.', 'danger')
                return render_template('servicios/crear.html', 
                                     vehiculos=vehiculos, 
                                     now=datetime.now())
            
            if not fecha_str:
                flash('La fecha es obligatoria.', 'danger')
                return render_template('servicios/crear.html', 
                                     vehiculos=vehiculos, 
                                     now=datetime.now())
            
            if not tipo_servicio:
                flash('El tipo de servicio es obligatorio.', 'danger')
                return render_template('servicios/crear.html', 
                                     vehiculos=vehiculos, 
                                     now=datetime.now())
            
            # Convertir fecha
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            
            if fecha > date.today():
                flash('La fecha no puede ser futura.', 'danger')
                return render_template('servicios/crear.html', 
                                     vehiculos=vehiculos, 
                                     now=datetime.now())
            
            # Crear nuevo servicio
            nuevo_servicio = Servicio(
                vehiculo_id=vehiculo_id,
                fecha=fecha,
                tipo_servicio=tipo_servicio,
                cantidad_dispersada=cantidad_dispersada,
                observaciones=observaciones or None,
                usuario_creacion_id=current_user.id,
                url_documento_soporte=url_documento_soporte or None
            )
            
            db.session.add(nuevo_servicio)
            db.session.commit()
            
            flash(f'Servicio "{tipo_servicio}" creado exitosamente.', 'success')
            return redirect(url_for('servicios.listar_servicios'))
            
        except ValueError:
            flash('Error en el formato de los datos. Verifique los campos numéricos.', 'danger')
            return render_template('servicios/crear.html', 
                                 vehiculos=vehiculos, 
                                 now=datetime.now())
        except Exception as e:
            db.session.rollback()
            flash('Error al crear el servicio. Por favor intenta nuevamente.', 'danger')
            return render_template('servicios/crear.html', 
                                 vehiculos=vehiculos, 
                                 now=datetime.now())
    
    # GET request - mostrar formulario
    return render_template('servicios/crear.html', 
                         vehiculos=vehiculos, 
                         now=datetime.now())

@servicios_bp.route('/servicios/<int:id>')
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def ver_servicio(id):
    """Ver detalles de un servicio específico"""
    servicio = Servicio.query.get_or_404(id)
    return render_template('servicios/ver.html', servicio=servicio)

@servicios_bp.route('/servicios/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def editar_servicio(id):
    """Editar un servicio existente"""
    servicio = Servicio.query.get_or_404(id)
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            vehiculo_id = request.form.get('vehiculo_id', type=int)
            fecha_str = request.form.get('fecha', '').strip()
            tipo_servicio = request.form.get('tipo_servicio', '').strip()
            cantidad_dispersada = request.form.get('cantidad_dispersada', type=float)
            observaciones = request.form.get('observaciones', '').strip()
            url_documento_soporte = request.form.get('url_documento_soporte', '').strip()
            
            # Validaciones básicas
            if not vehiculo_id:
                flash('Debe seleccionar un vehículo.', 'danger')
                return render_template('servicios/editar.html', servicio=servicio, vehiculos=vehiculos)
            
            if not fecha_str:
                flash('La fecha es obligatoria.', 'danger')
                return render_template('servicios/editar.html', servicio=servicio, vehiculos=vehiculos)
            
            if not tipo_servicio:
                flash('El tipo de servicio es obligatorio.', 'danger')
                return render_template('servicios/editar.html', servicio=servicio, vehiculos=vehiculos)
            
            # Convertir fecha
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            
            if fecha > date.today():
                flash('La fecha no puede ser futura.', 'danger')
                return render_template('servicios/editar.html', servicio=servicio, vehiculos=vehiculos)
            
            # Actualizar servicio
            servicio.vehiculo_id = vehiculo_id
            servicio.fecha = fecha
            servicio.tipo_servicio = tipo_servicio
            servicio.cantidad_dispersada = cantidad_dispersada
            servicio.observaciones = observaciones or None
            servicio.url_documento_soporte = url_documento_soporte or None
            
            db.session.commit()
            flash(f'Servicio "{tipo_servicio}" actualizado exitosamente.', 'success')
            return redirect(url_for('servicios.listar_servicios'))
            
        except ValueError:
            flash('Error en el formato de los datos. Verifique los campos numéricos.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el servicio. Por favor intenta nuevamente.', 'danger')
    
    return render_template('servicios/editar.html', servicio=servicio, vehiculos=vehiculos)

@servicios_bp.route('/servicios/<int:id>/eliminar', methods=['POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador')
def eliminar_servicio(id):
    """Eliminar un servicio"""
    servicio = Servicio.query.get_or_404(id)
    
    try:
        tipo_servicio = servicio.tipo_servicio
        db.session.delete(servicio)
        db.session.commit()
        flash(f'Servicio "{tipo_servicio}" eliminado exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al eliminar el servicio.', 'danger')
    
    return redirect(url_for('servicios.listar_servicios'))

@servicios_bp.route('/api/servicios/estadisticas')
@login_required
def api_estadisticas():
    """API para estadísticas de servicios"""
    # Servicios por tipo (últimos 6 meses)
    seis_meses_atras = date.today().replace(month=date.today().month-6)
    
    servicios_por_tipo = db.session.query(
        Servicio.tipo_servicio,
        db.func.count(Servicio.id)
    ).filter(Servicio.fecha >= seis_meses_atras)\
     .group_by(Servicio.tipo_servicio).all()
    
    return jsonify({
        'servicios_por_tipo': dict(servicios_por_tipo)
    })