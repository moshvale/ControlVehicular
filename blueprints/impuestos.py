from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
from models import db, Impuesto, Vehiculo
from decorators import rol_requerido

impuestos_bp = Blueprint('impuestos', __name__)

@impuestos_bp.route('/impuestos')
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def listar_impuestos():
    """Listar todos los impuestos con paginación"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')
    vehiculo_id = request.args.get('vehiculo_id', type=int)
    tipo_impuesto = request.args.get('tipo_impuesto', '')
    estado = request.args.get('estado', '')
    
    # Construir query con filtros
    query = Impuesto.query.join(Vehiculo)
    
    if busqueda:
        query = query.filter(
            Vehiculo.placa_nueva.ilike(f'%{busqueda}%') |
            Vehiculo.placa_anterior.ilike(f'%{busqueda}%') |
            Vehiculo.vehiculo.ilike(f'%{busqueda}%') |
            Impuesto.tipo_impuesto.ilike(f'%{busqueda}%') |
            Impuesto.observaciones.ilike(f'%{busqueda}%')
        )
    
    if vehiculo_id:
        query = query.filter(Impuesto.vehiculo_id == vehiculo_id)
    
    if tipo_impuesto:
        query = query.filter(Impuesto.tipo_impuesto == tipo_impuesto)
    
    # Filtro por estado (vigente, proximo_vencer, vencido)
    hoy = date.today()
    if estado == 'vigente':
        query = query.filter(Impuesto.fecha >= hoy)
    elif estado == 'proximo_vencer':
        proxima_semana = hoy + timedelta(days=7)
        query = query.filter(Impuesto.fecha >= hoy, Impuesto.fecha <= proxima_semana)
    elif estado == 'vencido':
        query = query.filter(Impuesto.fecha < hoy)
    
    impuestos_paginados = query.order_by(Impuesto.fecha.asc()).paginate(
        page=pagina, per_page=10, error_out=False
    )
    
    # Obtener vehículos para el filtro
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    # Obtener tipos de impuesto únicos para el filtro
    tipos_impuesto = db.session.query(Impuesto.tipo_impuesto).distinct().all()
    tipos_impuesto = [tipo[0] for tipo in tipos_impuesto if tipo[0]]
    
    # Funciones helper para el template
    def obtener_estado_impuesto_template(fecha_impuesto):
        hoy = date.today()
        dias_restantes = (fecha_impuesto - hoy).days
        
        if dias_restantes < 0:
            return 'vencido'
        elif dias_restantes <= 7:
            return 'proximo_vencer'
        else:
            return 'vigente'
    
    def obtener_clase_estado_template(estado):
        if estado == 'vencido':
            return 'danger'
        elif estado == 'proximo_vencer':
            return 'warning'
        else:
            return 'success'
    
    return render_template('impuestos/listar.html', 
                         impuestos=impuestos_paginados,
                         busqueda=busqueda,
                         vehiculo_id=vehiculo_id,
                         tipo_impuesto=tipo_impuesto,
                         estado=estado,
                         vehiculos=vehiculos,
                         tipos_impuesto=tipos_impuesto,
                         hoy=hoy,
                         obtener_estado_impuesto=obtener_estado_impuesto_template,  # NUEVO
                         obtener_clase_estado=obtener_clase_estado_template)        # NUEVO

@impuestos_bp.route('/impuestos/crear', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def crear_impuesto():
    """Crear un nuevo impuesto"""
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            vehiculo_id = request.form.get('vehiculo_id', type=int)
            fecha_str = request.form.get('fecha', '').strip()
            tipo_impuesto = request.form.get('tipo_impuesto', '').strip()
            cantidad_dispersada = request.form.get('cantidad_dispersada', type=float)
            observaciones = request.form.get('observaciones', '').strip()
            url_documento_soporte=url_documento_soporte or None  # NUEVO CAMPO
            
            # Validaciones básicas
            if not vehiculo_id:
                flash('Debe seleccionar un vehículo.', 'danger')
                return render_template('impuestos/crear.html', vehiculos=vehiculos)
            
            if not fecha_str:
                flash('La fecha de vencimiento es obligatoria.', 'danger')
                return render_template('impuestos/crear.html', vehiculos=vehiculos)
            
            if not tipo_impuesto:
                flash('El tipo de impuesto es obligatorio.', 'danger')
                return render_template('impuestos/crear.html', vehiculos=vehiculos)
            
            # Convertir fecha
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            
            # Crear nuevo impuesto
            nuevo_impuesto = Impuesto(
                vehiculo_id=vehiculo_id,
                fecha=fecha,
                tipo_impuesto=tipo_impuesto,
                cantidad_dispersada=cantidad_dispersada,
                observaciones=observaciones or None,
                usuario_creacion_id=current_user.id,
                url_documento_soporte=url_documento_soporte or None  # NUEVO CAMPO
            )
            
            db.session.add(nuevo_impuesto)
            db.session.commit()
            
            # Verificar si está próximo a vencer o vencido
            estado = obtener_estado_impuesto(fecha)
            if estado == 'vencido':
                flash(f'¡ATENCIÓN! El impuesto "{tipo_impuesto}" está VENCIDO.', 'danger')
            elif estado == 'proximo_vencer':
                flash(f'¡AVISO! El impuesto "{tipo_impuesto}" está próximo a vencer.', 'warning')
            else:
                flash(f'Impuesto "{tipo_impuesto}" creado exitosamente.', 'success')
            
            return redirect(url_for('impuestos.listar_impuestos'))
            
        except ValueError:
            flash('Error en el formato de los datos. Verifique los campos numéricos.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash('Error al crear el impuesto. Por favor intenta nuevamente.', 'danger')
    
    return render_template('impuestos/crear.html', vehiculos=vehiculos)

@impuestos_bp.route('/impuestos/<int:id>')
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def ver_impuesto(id):
    """Ver detalles de un impuesto específico"""
    impuesto = Impuesto.query.get_or_404(id)
    estado = obtener_estado_impuesto(impuesto.fecha)
    dias_restantes = (impuesto.fecha - date.today()).days
    
    return render_template('impuestos/ver.html', 
                         impuesto=impuesto, 
                         estado=estado,
                         dias_restantes=dias_restantes)

@impuestos_bp.route('/impuestos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def editar_impuesto(id):
    """Editar un impuesto existente"""
    impuesto = Impuesto.query.get_or_404(id)
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            vehiculo_id = request.form.get('vehiculo_id', type=int)
            fecha_str = request.form.get('fecha', '').strip()
            tipo_impuesto = request.form.get('tipo_impuesto', '').strip()
            cantidad_dispersada = request.form.get('cantidad_dispersada', type=float)
            observaciones = request.form.get('observaciones', '').strip()
            url_documento_soporte=url_documento_soporte.get('url_documento_soporte', '').strip()  # NUEVO CAMPO
            
            # Validaciones básicas
            if not vehiculo_id:
                flash('Debe seleccionar un vehículo.', 'danger')
                return render_template('impuestos/editar.html', impuesto=impuesto, vehiculos=vehiculos)
            
            if not fecha_str:
                flash('La fecha de vencimiento es obligatoria.', 'danger')
                return render_template('impuestos/editar.html', impuesto=impuesto, vehiculos=vehiculos)
            
            if not tipo_impuesto:
                flash('El tipo de impuesto es obligatorio.', 'danger')
                return render_template('impuestos/editar.html', impuesto=impuesto, vehiculos=vehiculos)
            
            # Convertir fecha
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            
            # Actualizar impuesto
            impuesto.vehiculo_id = vehiculo_id
            impuesto.fecha = fecha
            impuesto.tipo_impuesto = tipo_impuesto
            impuesto.cantidad_dispersada = cantidad_dispersada
            impuesto.observaciones = observaciones or None
            impuesto.url_documento_soporte = url_documento_soporte or None
            
            db.session.commit()
            
            # Verificar estado después de la actualización
            estado = obtener_estado_impuesto(fecha)
            if estado == 'vencido':
                flash(f'¡ATENCIÓN! El impuesto "{tipo_impuesto}" está VENCIDO.', 'danger')
            elif estado == 'proximo_vencer':
                flash(f'¡AVISO! El impuesto "{tipo_impuesto}" está próximo a vencer.', 'warning')
            else:
                flash(f'Impuesto "{tipo_impuesto}" actualizado exitosamente.', 'success')
            
            return redirect(url_for('impuestos.listar_impuestos'))
            
        except ValueError:
            flash('Error en el formato de los datos. Verifique los campos numéricos.', 'danger')
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el impuesto. Por favor intenta nuevamente.', 'danger')
    
    return render_template('impuestos/editar.html', impuesto=impuesto, vehiculos=vehiculos)

@impuestos_bp.route('/impuestos/<int:id>/eliminar', methods=['POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador')
def eliminar_impuesto(id):
    """Eliminar un impuesto"""
    impuesto = Impuesto.query.get_or_404(id)
    
    try:
        tipo_impuesto = impuesto.tipo_impuesto
        db.session.delete(impuesto)
        db.session.commit()
        flash(f'Impuesto "{tipo_impuesto}" eliminado exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al eliminar el impuesto.', 'danger')
    
    return redirect(url_for('impuestos.listar_impuestos'))

@impuestos_bp.route('/api/impuestos/alertas')
@login_required
def api_alertas():
    """API para obtener alertas de impuestos"""
    hoy = date.today()
    proxima_semana = hoy + timedelta(days=7)
    
    # Impuestos vencidos
    impuestos_vencidos = Impuesto.query.filter(Impuesto.fecha < hoy).count()
    
    # Impuestos próximos a vencer (próximos 7 días)
    impuestos_proximos = Impuesto.query.filter(
        Impuesto.fecha >= hoy, 
        Impuesto.fecha <= proxima_semana
    ).count()
    
    # Próximos impuestos a vencer (detalles)
    proximos_detalles = db.session.query(Impuesto).join(Vehiculo).filter(
        Impuesto.fecha >= hoy, 
        Impuesto.fecha <= proxima_semana
    ).order_by(Impuesto.fecha.asc()).limit(5).all()
    
    return jsonify({
        'impuestos_vencidos': impuestos_vencidos,
        'impuestos_proximos': impuestos_proximos,
        'proximos_detalles': [
            {
                'id': imp.id,
                'vehiculo': f"{imp.vehiculo.placa_nueva or imp.vehiculo.placa_anterior} - {imp.vehiculo.vehiculo}",
                'tipo_impuesto': imp.tipo_impuesto,
                'fecha': imp.fecha.strftime('%d/%m/%Y'),
                'dias_restantes': (imp.fecha - hoy).days
            }
            for imp in proximos_detalles
        ]
    })

def obtener_estado_impuesto(fecha_impuesto):
    """Determinar el estado de un impuesto basado en su fecha"""
    hoy = date.today()
    dias_restantes = (fecha_impuesto - hoy).days
    
    if dias_restantes < 0:
        return 'vencido'
    elif dias_restantes <= 7:
        return 'proximo_vencer'
    else:
        return 'vigente'

def obtener_clase_estado(estado):
    """Obtener la clase CSS para el estado"""
    if estado == 'vencido':
        return 'danger'
    elif estado == 'proximo_vencer':
        return 'warning'
    else:
        return 'success'