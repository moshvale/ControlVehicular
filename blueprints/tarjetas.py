# blueprints/tarjetas.py

from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, Tarjeta, Transferencia
from datetime import datetime
from decorators import rol_requerido # Importamos el decorador de seguridad que ya tienes
from decorators import permiso_requerido # Importamos el decorador de permisos (no roles)

tarjetas_bp = Blueprint('tarjetas', __name__)

# --- CRUD BÁSICO DE TARJETAS ---

@tarjetas_bp.route('/tarjetas')
@login_required
@permiso_requerido('tarjetas.leer') # CAMBIO: Ya no hardcodeamos 'Super Admin' y 'Admin'
def listar_tarjetas():
    tarjetas = Tarjeta.query.order_by(Tarjeta.saldo_actual.desc()).all()
    return render_template('tarjetas/listar.html', tarjetas=tarjetas)

@tarjetas_bp.route('/tarjetas/crear', methods=['GET', 'POST'])
@login_required
@permiso_requerido('tarjetas.crear')
def crear_tarjeta():
    """Crear una nueva tarjeta e inicializar su saldo"""
    if request.method == 'POST':
        try:
            numero = request.form.get('numero_tarjeta', '').strip()
            saldo_inicial = request.form.get('saldo_inicial', type=float, default=0.0)
            estado = request.form.get('estado', 'Activa')
            titular = request.form.get('titular', '').strip()

            if Tarjeta.query.filter_by(numero_tarjeta=numero).first():
                flash(f'La tarjeta con número "{numero}" ya existe en el sistema.', 'danger')
                return render_template('tarjetas/crear.html')

            nueva_tarjeta = Tarjeta(
                numero_tarjeta=numero,
                saldo_actual=saldo_inicial,
                estado=estado,
                titular=titular or None,
                usuario_creacion_id=current_user.id
            )
            
            db.session.add(nueva_tarjeta)
            db.session.commit()
            
            flash(f'Tarjeta "{numero}" creada con saldo inicial ${saldo_inicial:.2f}.', 'success')
            return redirect(url_for('tarjetas.listar_tarjetas'))

        except Exception as e:
            db.session.rollback()
            flash('Error al crear la tarjeta. Verifique los datos.', 'danger')

    return render_template('tarjetas/crear.html')

@tarjetas_bp.route('/tarjetas/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@permiso_requerido('tarjetas.actualizar')
def editar_tarjeta(id):
    # ... (resto del código igual)
    tarjeta = Tarjeta.query.get_or_404(id)

    if request.method == 'POST':
        try:
            tarjeta.estado = request.form.get('estado')
            tarjeta.titular = request.form.get('titular', '').strip() or None
            
            nuevo_numero = request.form.get('numero_tarjeta', '').strip()
            if nuevo_numero != tarjeta.numero_tarjeta:
                if Tarjeta.query.filter_by(numero_tarjeta=nuevo_numero).first():
                    flash('El nuevo número de tarjeta ya está en uso.', 'danger')
                    return render_template('tarjetas/editar.html', tarjeta=tarjeta)
                tarjeta.numero_tarjeta = nuevo_numero

            db.session.commit()
            flash('Tarjeta actualizada correctamente.', 'success')
            return redirect(url_for('tarjetas.listar_tarjetas'))

        except Exception as e:
            db.session.rollback()
            flash('Error al actualizar la tarjeta.', 'danger')

    return render_template('tarjetas/editar.html', tarjeta=tarjeta)

@tarjetas_bp.route('/tarjetas/<int:id>/eliminar', methods=['POST'])
@login_required
@permiso_requerido('tarjetas.eliminar')
def eliminar_tarjeta(id):
    # ... (resto del código igual)
    tarjeta = Tarjeta.query.get_or_404(id)

    if tarjeta.saldo_actual > 0:
        flash('No se puede eliminar una tarjeta con saldo disponible.', 'warning')
        return redirect(url_for('tarjetas.listar_tarjetas'))

    try:
        db.session.delete(tarjeta)
        db.session.commit()
        flash('Tarjeta eliminada exitosamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('No se puede eliminar la tarjeta (probablemente tiene historial asociado).', 'danger')

    return redirect(url_for('tarjetas.listar_tarjetas'))


# --- LÓGICA DE TRANSFERENCIA (FINANZAS) ---

# --- LÓGICA DE TRANSFERENCIA (FINANZAS) ---

@tarjetas_bp.route('/tarjetas/transferir', methods=['GET', 'POST'])
@login_required
@rol_requerido('Super Administrador', 'Administrador')
def transferir_saldo():
    """
    Mueve dinero de una tarjeta a otra.
    CORREGIDO: Uso de commit explícito en lugar de db.session.begin() para evitar conflictos.
    """
    if request.method == 'POST':
        try:
            origen_id = request.form.get('origen_id', type=int)
            destino_id = request.form.get('destino_id', type=int)
            monto = request.form.get('monto', type=float)
            motivo = request.form.get('motivo', '').strip()

            # 1. Validaciones de datos
            if origen_id == destino_id:
                flash('La tarjeta de origen y destino no pueden ser la misma.', 'warning')
                return redirect(url_for('tarjetas.transferir_saldo'))

            if not monto or monto <= 0:
                flash('El monto debe ser mayor a 0.', 'warning')
                return redirect(url_for('tarjetas.transferir_saldo'))

            # 2. Obtener objetos (Esto inicia la transacción de Flask automáticamente)
            tarjeta_origen = db.session.get(Tarjeta, origen_id)
            tarjeta_destino = db.session.get(Tarjeta, destino_id)

            if not tarjeta_origen or not tarjeta_destino:
                flash('Una de las tarjetas seleccionadas no existe.', 'danger')
                return redirect(url_for('tarjetas.transferir_saldo'))

            if tarjeta_origen.estado != 'Activa':
                flash('La tarjeta de origen no está Activa. No se puede retirar dinero.', 'danger')
                return redirect(url_for('tarjetas.transferir_saldo'))

            # 3. Validación de saldo suficiente
            if tarjeta_origen.saldo_actual < monto:
                flash(f'Saldo insuficiente. La tarjeta {tarjeta_origen.numero_tarjeta} solo tiene ${tarjeta_origen.saldo_actual:.2f}.', 'warning')
                return redirect(url_for('tarjetas.transferir_saldo'))

            # 4. Ejecución Manual (Sin with db.session.begin())
            tarjeta_origen.saldo_actual -= monto
            tarjeta_destino.saldo_actual += monto
            
            transferencia = Transferencia(
                tarjeta_origen_id=origen_id,
                tarjeta_destino_id=destino_id,
                monto=monto,
                motivo=motivo or 'Transferencia manual'
            )
            db.session.add(transferencia)
            
            # Commit explícito
            db.session.commit()
            
            flash(f'Transferencia exitosa: ${monto:.2f} de {tarjeta_origen.numero_tarjeta} a {tarjeta_destino.numero_tarjeta}.', 'success')
            return redirect(url_for('tarjetas.listar_tarjetas'))

        except Exception as e:
            db.session.rollback() # Deshacer si falla
            print(f"Error en transferencia: {e}")
            flash('Ocurrió un error inesperado al procesar la transferencia. Los saldos no han sido modificados.', 'danger')
            return redirect(url_for('tarjetas.transferir_saldo'))

    # GET: Renderizar formulario
    tarjetas_activas = Tarjeta.query.filter_by(estado='Activa').order_by(Tarjeta.numero_tarjeta).all()
    return render_template('tarjetas/transferir.html', tarjetas=tarjetas_activas)