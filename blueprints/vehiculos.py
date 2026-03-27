from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from datetime import datetime

# Importaciones desde la raíz
from models import db, Vehiculo, Gasolina, Tarjeta  # AGREGAR TARJETA
from decorators import rol_requerido, permiso_requerido
from utils.permisos import vehiculos_requerido

vehiculos_bp = Blueprint('vehiculos', __name__)

@vehiculos_bp.route('/vehiculos')
@login_required
@vehiculos_requerido('leer')
def listar_vehiculos():
    """Listar todos los vehículos con paginación"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')

    # Construir query con filtros
    query = Vehiculo.query

    if busqueda:
        query = query.filter(
            Vehiculo.placa_nueva.ilike(f'%{busqueda}%') |
            Vehiculo.placa_anterior.ilike(f'%{busqueda}%') |
            Vehiculo.vehiculo.ilike(f'%{busqueda}%') |
            Vehiculo.area_uso.ilike(f'%{busqueda}%')
        )

    vehiculos_paginados = query.order_by(Vehiculo.fecha_creacion.desc()).paginate(
        page=pagina, per_page=10, error_out=False
    )

    return render_template('vehiculos/listar.html',
                         vehiculos=vehiculos_paginados,
                         busqueda=busqueda)

@vehiculos_bp.route('/vehiculos/crear', methods=['GET', 'POST'])
@login_required
@vehiculos_requerido('crear')
def crear_vehiculo():
    """Crear un nuevo vehículo"""
    if request.method == 'POST':
        try:
            # Obtener datos del formulario
            placa_anterior = request.form.get('placa_anterior', '').strip()
            placa_nueva = request.form.get('placa_nueva', '').strip()
            vehiculo = request.form.get('vehiculo', '').strip()
            color = request.form.get('color', '').strip()
            resguardo_usuario = request.form.get('resguardo_usuario', '').strip()
            area_uso = request.form.get('area_uso', '').strip()
            tipo_asignacion = request.form.get('tipo_asignacion', '').strip()
            tarjeta_circulacion = request.form.get('tarjeta_circulacion', '').strip()
            url_documento_soporte = request.form.get('url_documento_soporte', '').strip()
            # NUEVO CAMPO: Obtener observaciones
            observaciones = request.form.get('observaciones', '').strip()  # <- AGREGAR ESTA LÍNEA

            # Validaciones básicas
            if not vehiculo:
                flash('El campo "Vehículo" es obligatorio.', 'danger')
                return render_template('vehiculos/crear.html')

            if not placa_anterior and not placa_nueva:
                flash('Debe ingresar al menos una placa (anterior o nueva).', 'danger')
                return render_template('vehiculos/crear.html')

            # Verificar si ya existe la placa nueva
            if placa_nueva and Vehiculo.query.filter_by(placa_nueva=placa_nueva).first():
                flash('Ya existe un vehículo con esta placa nueva.', 'danger')
                return render_template('vehiculos/crear.html')

            # Crear nuevo vehículo
            nuevo_vehiculo = Vehiculo(
                placa_anterior=placa_anterior or None,
                placa_nueva=placa_nueva or None,
                vehiculo=vehiculo,
                color=color or None,
                resguardo_usuario=resguardo_usuario or None,
                area_uso=area_uso or None,
                tipo_asignacion=tipo_asignacion or None,
                tarjeta_circulacion=tarjeta_circulacion or None,
                usuario_creacion_id=current_user.id,
                url_documento_soporte=url_documento_soporte or None,  # NUEVO CAMPO
                observaciones=observaciones or None  # <- AGREGAR ESTA LÍNEA
            )

            db.session.add(nuevo_vehiculo)
            db.session.commit()

            flash(f'Vehículo "{vehiculo}" creado exitosamente.', 'success')
            return redirect(url_for('vehiculos.listar_vehiculos'))

        except Exception as e:
            db.session.rollback()
            flash('Error al crear el vehículo. Por favor intenta nuevamente.', 'danger')

    return render_template('vehiculos/crear.html')

@vehiculos_bp.route('/vehiculos/<int:id>')
@login_required
@vehiculos_requerido('leer')
def ver_vehiculo(id):
    """Ver detalles de un vehículo específico"""
    vehiculo = Vehiculo.query.get_or_404(id)
    
    # Obtener tarjetas de gasolina vinculadas a este vehículo
    tarjetas_gasolina = Gasolina.query.filter_by(vehiculo_id=vehiculo.id)\
        .with_entities(Gasolina.tarjeta_gasolina)\
        .distinct()\
        .all()
    
    tarjetas_vinculadas = [tarjeta[0] for tarjeta in tarjetas_gasolina if tarjeta[0]]

    return render_template('vehiculos/ver.html', 
                         vehiculo=vehiculo, 
                         tarjetas_vinculadas=tarjetas_vinculadas)

@vehiculos_bp.route('/vehiculos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@vehiculos_requerido('actualizar')
def editar_vehiculo(id):
    """Editar un vehículo existente (LIMPIO: Sin bloqueos por gasolina)"""
    vehiculo = Vehiculo.query.get_or_404(id)

    # ELIMINACIÓN: Ya no verificamos 'tiene_gasolina' ni bloqueamos la edición de placas.
    # La integridad de los registros de gasolina se mantiene por el ID del vehículo,
    # no por el string de la placa.

    if request.method == 'POST':
        try:
            # Obtener datos del formulario directamente
            placa_anterior = request.form.get('placa_anterior', '').strip() or None
            placa_nueva = request.form.get('placa_nueva', '').strip() or None
            vehiculo_nombre = request.form.get('vehiculo', '').strip()
            color = request.form.get('color', '').strip() or None
            resguardo_usuario = request.form.get('resguardo_usuario', '').strip() or None
            area_uso = request.form.get('area_uso', '').strip() or None
            tipo_asignacion = request.form.get('tipo_asignacion', '').strip() or None
            tarjeta_circulacion = request.form.get('tarjeta_circulacion', '').strip() or None
            url_documento_soporte = request.form.get('url_documento_soporte', '').strip() or None
            observaciones = request.form.get('observaciones', '').strip() or None

            # Actualización simple y directa
            vehiculo.placa_anterior = placa_anterior
            vehiculo.placa_nueva = placa_nueva
            vehiculo.vehiculo = vehiculo_nombre
            vehiculo.color = color
            vehiculo.resguardo_usuario = resguardo_usuario
            vehiculo.area_uso = area_uso
            vehiculo.tipo_asignacion = tipo_asignacion
            vehiculo.tarjeta_circulacion = tarjeta_circulacion
            vehiculo.url_documento_soporte = url_documento_soporte
            vehiculo.observaciones = observaciones

            # Validaciones Universales (Aplican siempre, tengan o no gasolina)
            if not vehiculo.vehiculo:
                flash('El campo "Vehículo" es obligatorio.', 'danger')
                return render_template('vehiculos/editar.html', vehiculo=vehiculo)

            if not vehiculo.placa_anterior and not vehiculo.placa_nueva:
                flash('Debe ingresar al menos una placa (anterior o nueva).', 'danger')
                return render_template('vehiculos/editar.html', vehiculo=vehiculo)

            # Verificar duplicados de placa (excluyendo el actual)
            if placa_nueva:
                existente = Vehiculo.query.filter(
                    Vehiculo.placa_nueva == placa_nueva,
                    Vehiculo.id != id
                ).first()
                if existente:
                    flash('Ya existe otro vehículo con esta placa nueva.', 'danger')
                    return render_template('vehiculos/editar.html', vehiculo=vehiculo)

            db.session.commit()
            
            # Mensaje de éxito simplificado
            flash(f'Vehículo "{vehiculo.vehiculo}" actualizado exitosamente.', 'success')
            return redirect(url_for('vehiculos.listar_vehiculos'))

        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el vehículo. Por favor intenta nuevamente.', 'danger')

    # Nota: Eliminamos 'tiene_gasolina=tiene_gasolina' del return ya que esa variable ya no existe
    return render_template('vehiculos/editar.html', vehiculo=vehiculo)

@vehiculos_bp.route('/vehiculos/<int:id>/eliminar', methods=['POST'])
@login_required
@vehiculos_requerido('eliminar')
def eliminar_vehiculo(id):
    """Eliminar un vehículo (eliminación suave)"""
    vehiculo = Vehiculo.query.get_or_404(id)

    try:
        # Verificar si tiene registros relacionados antes de eliminar
        tiene_gasolina = vehiculo.gasolina_registros.count() > 0
        tiene_servicios = vehiculo.servicios_registros.count() > 0
        tiene_impuestos = vehiculo.impuestos_registros.count() > 0

        if tiene_gasolina or tiene_servicios or tiene_impuestos:
            flash('No se puede eliminar el vehículo porque tiene registros relacionados (gasolina, servicios o impuestos).', 'danger')
            return redirect(url_for('vehiculos.listar_vehiculos'))

        db.session.delete(vehiculo)
        db.session.commit()
        flash(f'Vehículo "{vehiculo.vehiculo}" eliminado exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al eliminar el vehículo. Puede que tenga registros relacionados.', 'danger')

    return redirect(url_for('vehiculos.listar_vehiculos'))

# En blueprints/vehiculos.py

@vehiculos_bp.route('/api/vehiculos/<int:vehiculo_id>/tarjetas-gasolina')
@login_required
def api_tarjetas_gasolina(vehiculo_id):
    """
    API para obtener la lista de tarjetas ACTIVAS disponibles para el dropdown.
    Se reemplaza la lógica de 'vinculación' por una lista de tarjetas activas generales.
    """
    try:
        # Consultar todas las tarjetas activas (ya que ahora son transferibles)
        # Si quieres filtrar solo activas, usa .filter_by(estado='Activa')
        tarjetas = tarjetas.query.filter_by(estado='Activa').all()
        
        lista_json = []
        for t in tarjetas:
            lista_json.append({
                'id': t.id,
                'numero': t.numero_tarjeta,
                'saldo': t.saldo_actual
            })
            
        return jsonify(lista_json)
    except Exception as e:
        return jsonify({'error': str(e)}), 500