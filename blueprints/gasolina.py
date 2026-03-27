# blueprints/gasolina.py

from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from datetime import datetime, date
from models import db, Gasolina, Vehiculo, Tarjeta  # IMPORTANTE: Agregamos Tarjeta
from decorators import rol_requerido

gasolina_bp = Blueprint('gasolina', __name__)

@gasolina_bp.route('/gasolina')
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def listar_registros():
    """Listar todos los registros de gasolina"""
    pagina = request.args.get('pagina', 1, type=int)
    busqueda = request.args.get('busqueda', '')
    vehiculo_id = request.args.get('vehiculo_id', type=int)
    
    query = Gasolina.query
    
    if busqueda:
        # Usamos joins para buscar por placa o número de tarjeta
        query = query.join(Vehiculo).outerjoin(Tarjeta).filter(
            Vehiculo.placa_nueva.ilike(f'%{busqueda}%') |
            Vehiculo.placa_anterior.ilike(f'%{busqueda}%') |
            Vehiculo.vehiculo.ilike(f'%{busqueda}%') |
            Gasolina.destino.ilike(f'%{busqueda}%') |
            Gasolina.ticket_cliente.ilike(f'%{busqueda}%') |
            Tarjeta.numero_tarjeta.ilike(f'%{busqueda}%') # Búsqueda por número de tarjeta
        )
    else:
        query = query.join(Vehiculo)
    
    if vehiculo_id:
        query = query.filter(Gasolina.vehiculo_id == vehiculo_id)
    
    registros_paginados = query.order_by(Gasolina.fecha.desc()).paginate(
        page=pagina, per_page=10, error_out=False
    )
    
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    return render_template('gasolina/listar.html',
                         registros=registros_paginados,
                         busqueda=busqueda,
                         vehiculo_id=vehiculo_id,
                         vehiculos=vehiculos)

@gasolina_bp.route('/gasolina/crear', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def crear_registro():
    """Crear un nuevo registro de gasolina descargando saldo"""
    # CORRECCIÓN: Variable se llama 'tarjetas' directamente
    tarjetas = Tarjeta.query.filter_by(estado='Activa').order_by(Tarjeta.numero_tarjeta).all()
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    if request.method == 'POST':
        try:
            # Obtener datos
            vehiculo_id = request.form.get('vehiculo_id', type=int)
            tarjeta_id = request.form.get('tarjeta_id', type=int)
            fecha_str = request.form.get('fecha', '').strip()
            cantidad_dispersada = request.form.get('cantidad_dispersada', type=float)
            destino = request.form.get('destino', '').strip()
            kilometraje_inicial = request.form.get('kilometraje_inicial', type=int)
            kilometraje_final = request.form.get('kilometraje_final', type=int)
            nivel_gasolina_inicial = request.form.get('nivel_gasolina_inicial', '').strip()
            nivel_gasolina_final = request.form.get('nivel_gasolina_final', '').strip()
            observaciones = request.form.get('observaciones', '').strip()
            ticket_cliente = request.form.get('ticket_cliente', '').strip()
            url_documento_soporte = request.form.get('url_documento_soporte', '').strip()
            
            # 1. Validaciones Básicas
            if not vehiculo_id:
                flash('Debe seleccionar un vehículo.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)
            
            if not tarjeta_id:
                flash('Debe seleccionar una tarjeta de gasolina.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)
            
            if not fecha_str:
                flash('La fecha es obligatoria.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)
            
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            
            if fecha > date.today():
                flash('La fecha no puede ser futura.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)
                
            if cantidad_dispersada <= 0:
                flash('El monto debe ser mayor a 0.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)

            if kilometraje_final and kilometraje_inicial and kilometraje_final < kilometraje_inicial:
                flash('El kilometraje final no puede ser menor al inicial.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)

            # 2. Lógica Financiera
            tarjeta = db.session.get(Tarjeta, tarjeta_id)
            
            if not tarjeta:
                flash('La tarjeta seleccionada no es válida.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)
            
            if tarjeta.estado != 'Activa':
                flash(f'La tarjeta {tarjeta.numero_tarjeta} no está Activa. No se puede realizar el cargo.', 'danger')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)
            
            if tarjeta.saldo_actual < cantidad_dispersada:
                flash(f'Saldo insuficiente. La tarjeta tiene ${tarjeta.saldo_actual:.2f} disponible.', 'warning')
                return render_template('gasolina/crear.html', vehiculos=vehiculos, tarjetas=tarjetas)

            # 3. Ejecución (Manual Try/Except)
            tarjeta.saldo_actual -= cantidad_dispersada
            
            nuevo_registro = Gasolina(
                vehiculo_id=vehiculo_id,
                tarjeta_id=tarjeta_id,
                fecha=fecha,
                cantidad_dispersada=cantidad_dispersada,
                destino=destino or None,
                kilometraje_inicial=kilometraje_inicial,
                kilometraje_final=kilometraje_final,
                nivel_gasolina_inicial=nivel_gasolina_inicial or None,
                nivel_gasolina_final=nivel_gasolina_final or None,
                observaciones=observaciones or None,
                usuario_creacion_id=current_user.id,
                ticket_cliente=ticket_cliente or None,
                url_documento_soporte=url_documento_soporte or None
            )
            db.session.add(nuevo_registro)
            
            # Commit explícito
            db.session.commit()
            
            flash(f'Registro creado exitosamente. Saldo actualizado: ${tarjeta.saldo_actual:.2f}', 'success')
            return redirect(url_for('gasolina.listar_registros'))
            
        except Exception as e:
            db.session.rollback() # Deshacer cambios si hay error
            print(f"Error detallado: {e}")
            flash('Error al crear el registro. Intente nuevamente.', 'danger')

    return render_template('gasolina/crear.html',
                         vehiculos=vehiculos,
                         tarjetas=tarjetas, 
                         now=datetime.now())

@gasolina_bp.route('/gasolina/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def editar_registro(id):
    """
    Editar registro.
    POLÍTICA FINANCIERA:
    - No se permite cambiar de tarjeta (para mantener integridad del auditor).
    - Si el monto cambia, se recalcula la diferencia y se ajusta el saldo automáticamente.
    """
    registro = Gasolina.query.get_or_404(id)
    
    # Solo mostramos tarjetas para contexto visual, pero bloquearemos el cambio
    # para evitar confusiones financieras.
    # Si el usuario cambia de tarjeta, se debe borrar y crear uno nuevo.
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    if request.method == 'POST':
        try:
            # Datos
            # NOTA: No leemos tarjeta_id del POST para evitar el cambio fraudulento
            fecha_str = request.form.get('fecha', '').strip()
            nuevo_monto = request.form.get('cantidad_dispersada', type=float)
            destino = request.form.get('destino', '').strip()
            kilometraje_inicial = request.form.get('kilometraje_inicial', type=int)
            kilometraje_final = request.form.get('kilometraje_final', type=int)
            nivel_gasolina_inicial = request.form.get('nivel_gasolina_inicial', '').strip()
            nivel_gasolina_final = request.form.get('nivel_gasolina_final', '').strip()
            observaciones = request.form.get('observaciones', '').strip()
            ticket_cliente = request.form.get('ticket_cliente', '').strip()
            url_documento_soporte = request.form.get('url_documento_soporte', '').strip()
            
            if not fecha_str:
                flash('La fecha es obligatoria.', 'danger')
                return render_template('gasolina/editar.html', registro=registro, vehiculos=vehiculos)
            
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d').date()
            if nuevo_monto <= 0:
                flash('El monto debe ser mayor a 0.', 'danger')
                return render_template('gasolina/editar.html', registro=registro, vehiculos=vehiculos)
            
            # --- LÓGICA DE AJUSTE FINANCIERO ---
            monto_anterior = registro.cantidad_dispersada
            diferencia = nuevo_monto - monto_anterior
            
            tarjeta = db.session.get(Tarjeta, registro.tarjeta_id)
            
            # Si aumentó el monto, verificar que haya saldo suficiente para la diferencia
            if diferencia > 0:
                if tarjeta.saldo_actual < diferencia:
                    flash(f'Para aumentar el monto, la tarjeta necesita saldo suficiente. Saldo actual: ${tarjeta.saldo_actual:.2f}. Falta: ${diferencia:.2f}', 'warning')
                    return render_template('gasolina/editar.html', registro=registro, vehiculos=vehiculos)
            
            # Aplicar cambios dentro de transacción
            with db.session.begin():
                # Actualizar saldo (Si diferencia > 0 descarga, si < 0 acredita)
                tarjeta.saldo_actual -= diferencia
                
                # Actualizar registro
                registro.fecha = fecha
                registro.cantidad_dispersada = nuevo_monto
                registro.destino = destino or None
                registro.kilometraje_inicial = kilometraje_inicial
                registro.kilometraje_final = kilometraje_final
                registro.nivel_gasolina_inicial = nivel_gasolina_inicial or None
                registro.nivel_gasolina_final = nivel_gasolina_final or None
                registro.observaciones = observaciones or None
                registro.ticket_cliente = ticket_cliente or None
                registro.url_documento_soporte = url_documento_soporte or None
            
            flash('Registro actualizado y saldo ajustado correctamente.', 'success')
            return redirect(url_for('gasolina.listar_registros'))
            
        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar el registro.', 'danger')

    return render_template('gasolina/editar.html', 
                         registro=registro, 
                         vehiculos=vehiculos)

@gasolina_bp.route('/gasolina/<int:id>/eliminar', methods=['POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador')
def eliminar_registro(id):
    """
    Eliminar un registro y reembolsar el saldo a la tarjeta.
    """
    registro = Gasolina.query.get_or_404(id)
    tarjeta = db.session.get(Tarjeta, registro.tarjeta_id)
    
    try:
        # Transacción: Borrar registro + Devolver dinero
        with db.session.begin():
            monto_devuelto = registro.cantidad_dispersada
            
            # Devolver saldo
            if tarjeta:
                tarjeta.saldo_actual += monto_devuelto
            
            # Borrar registro
            db.session.delete(registro)
        
        flash(f'Registro eliminado. Se ha devuelto ${monto_devuelto:.2f} a la tarjeta {tarjeta.numero_tarjeta}.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al eliminar el registro. No se pudo reembolsar el saldo.', 'danger')

    return redirect(url_for('gasolina.listar_registros'))

@gasolina_bp.route('/gasolina/<int:id>')
@login_required
@rol_requerido('Super Administrador', 'Administrador', 'Usuario')
def ver_registro(id):
    """Ver los detalles de un registro de gasolina"""
    registro = Gasolina.query.get_or_404(id)
    return render_template('gasolina/ver.html', registro=registro)