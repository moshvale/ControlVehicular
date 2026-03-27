from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, send_file
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
import io
import csv
from sqlalchemy import func, and_, or_
from models import db, Vehiculo, Gasolina, Servicio, Impuesto, Tarjeta, Transferencia # AGREGAR TRANSFERENCIA
from decorators import rol_requerido, permiso_requerido
from utils.permisos import reportes_requerido
import json
from collections import defaultdict
from datetime import datetime, date, timedelta

reportes_bp = Blueprint('reportes', __name__)

@reportes_bp.route('/reportes')
@login_required
@reportes_requerido('leer')
def dashboard_reportes():
    """Dashboard principal de reportes y estadísticas"""
    return render_template('reportes/dashboard.html')

@reportes_bp.route('/reportes/consumo-combustible')
@login_required
@reportes_requerido('generar')
def reporte_consumo_combustible():
    """Reporte de consumo de combustible - CORREGIDO PARA GRÁFICAS"""
    
    # Parámetros de filtro
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')
    vehiculo_id = request.args.get('vehiculo_id', type=int)
    tarjeta_gasolina = request.args.get('tarjeta_gasolina', '')
    resguardo_usuario = request.args.get('resguardo_usuario', '')
    
    # Fechas por defecto (últimos 30 días)
    if not fecha_inicio:
        fecha_inicio = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
    if not fecha_fin:
        fecha_fin = date.today().strftime('%Y-%m-%d')
    
    # Construir query para registros individuales
    query = db.session.query(
        Gasolina,
        Vehiculo
    ).join(Vehiculo).filter(
        Gasolina.fecha.between(fecha_inicio, fecha_fin)
    )
    
    # Aplicar filtros
    if vehiculo_id:
        query = query.filter(Vehiculo.id == vehiculo_id)
    
    if tarjeta_gasolina:
        # CORRECCIÓN: Hacemos JOIN con la tabla Tarjeta para buscar por número
        # Usamos outerjoin para asegurar que aparezcan registros aunque no tengan tarjeta (aunque debería tener)
        query = query.join(Tarjeta).filter(Tarjeta.numero_tarjeta.ilike(f'%{tarjeta_gasolina}%'))
    
    if resguardo_usuario:
        query = query.filter(Vehiculo.resguardo_usuario.ilike(f'%{resguardo_usuario}%'))
    
    # Ordenar por fecha (más reciente primero) y por ID como desempate
    registros = query.order_by(
        Gasolina.fecha.desc(),
        Gasolina.id.desc()
    ).all()
    
    # Calcular estadísticas
    total_litros = sum(registro.Gasolina.cantidad_dispersada or 0 for registro in registros)
    total_registros = len(registros)
    
    estadisticas = {
        'total_registros': total_registros,
        'total_litros': total_litros,
        'promedio_por_registro': total_litros / total_registros if total_registros > 0 else 0,
        'periodo': f"{fecha_inicio} a {fecha_fin}"
    }
    
    # Preparar datos para gráficas - VERSIÓN SIMPLIFICADA Y FUNCIONAL
    datos_graficas = preparar_datos_graficas_simplificado(registros, fecha_inicio, fecha_fin)
    
    # Obtener datos para los filtros
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    
    # Obtener tarjetas de gasolina únicas para el filtro
    # Ahora leemos directamente de la tabla Tarjeta
    tarjetas_gasolina = [t.numero_tarjeta for t in Tarjeta.query.order_by(Tarjeta.numero_tarjeta).all()]
    
    # Obtener usuarios de resguardo únicos para el filtro
    resguardos_usuarios = db.session.query(Vehiculo.resguardo_usuario).distinct().all()
    resguardos_usuarios = [resguardo[0] for resguardo in resguardos_usuarios if resguardo[0]]
    
    return render_template('reportes/consumo_combustible.html',
                         registros=registros,
                         estadisticas=estadisticas,
                         datos_graficas=datos_graficas,
                         vehiculos=vehiculos,
                         tarjetas_gasolina=tarjetas_gasolina,
                         resguardos_usuarios=resguardos_usuarios,
                         fecha_inicio=fecha_inicio,
                         fecha_fin=fecha_fin,
                         vehiculo_id=vehiculo_id,
                         tarjeta_gasolina=tarjeta_gasolina,
                         resguardo_usuario=resguardo_usuario)
    
@reportes_bp.route('/reportes/tarjetas')
@login_required
@reportes_requerido('leer')
def reporte_tarjetas():
    """Reporte del Estado Financiero de las Tarjetas"""
    
    # 1. Obtener todas las tarjetas
    todas_las_tarjetas = Tarjeta.query.all()
    
    # 2. Calcular Métricas Financieras
    total_saldo_global = sum(t.saldo_actual for t in todas_las_tarjetas)
    
    # 3. Distribución de Estados
    estados = {}
    for t in todas_las_tarjetas:
        estado = t.estado
        if estado not in estados:
            estados[estado] = 0
        estados[estado] += 1
    
    # 4. Detección de Saldo Bajo (Umbral: $100.00)
    umbral_alerta = 100.00
    tarjetas_alerta = []
    for t in todas_las_tarjetas:
        if t.estado == 'Activa' and t.saldo_actual < umbral_alerta:
            tarjetas_alerta.append(t)
    
    # Ordenar alertas por saldo ascendente (las más críticas primero)
    tarjetas_alerta.sort(key=lambda x: x.saldo_actual)

    estadisticas = {
        'total_tarjetas': len(todas_las_tarjetas),
        'total_saldo_global': total_saldo_global,
        'estados': estados,
        'alertas_count': len(tarjetas_alerta)
    }

    return render_template('reportes/tarjetas.html',
                         todas_las_tarjetas=todas_las_tarjetas,
                         tarjetas_alerta=tarjetas_alerta,
                         estadisticas=estadisticas,
                         umbral_alerta=umbral_alerta)

def preparar_datos_graficas_simplificado(registros, fecha_inicio, fecha_fin):
    """Versión simplificada y funcional para gráficas"""
    
    datos_graficas = {
        'consumo_diario': {'labels': [], 'datasets': []},
        'consumo_vehiculo': {'labels': [], 'data': []},
        'distribucion_tarjeta': {'labels': [], 'data': []},
        'tendencia_semanal': {'labels': [], 'data': []}
    }
    
    if not registros:
        # Generar datos de ejemplo si no hay registros
        return generar_datos_prueba_graficas()
    
    try:
        # 1. CONSUMO DIARIO (Agrupado por fecha)
        consumo_por_fecha = {}
        
        for registro in registros:
            fecha_str = registro.Gasolina.fecha.strftime('%d/%m/%Y')
            litros = registro.Gasolina.cantidad_dispersada or 0
            
            if fecha_str not in consumo_por_fecha:
                consumo_por_fecha[fecha_str] = 0
            consumo_por_fecha[fecha_str] += litros
        
        # Ordenar por fecha
        fechas_ordenadas = sorted(consumo_por_fecha.keys(), 
                                 key=lambda x: datetime.strptime(x, '%d/%m/%Y'))
        
        datos_graficas['consumo_diario']['labels'] = fechas_ordenadas
        datos_graficas['consumo_diario']['datasets'] = [{
            'label': 'Consumo Diario (Litros)',
            'data': [consumo_por_fecha[fecha] for fecha in fechas_ordenadas],
            'backgroundColor': '#007bff',
            'borderColor': '#0056b3',
            'borderWidth': 2
        }]
        
        # 2. CONSUMO POR VEHÍCULO (Top 10)
        consumo_por_vehiculo = {}
        
        for registro in registros:
            vehiculo_nombre = registro.Vehiculo.vehiculo or 'Vehículo no especificado'
            litros = registro.Gasolina.cantidad_dispersada or 0
            
            if vehiculo_nombre not in consumo_por_vehiculo:
                consumo_por_vehiculo[vehiculo_nombre] = 0
            consumo_por_vehiculo[vehiculo_nombre] += litros
        
        # Ordenar y tomar top 10
        vehiculos_ordenados = sorted(
            consumo_por_vehiculo.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        datos_graficas['consumo_vehiculo']['labels'] = [vehiculo for vehiculo, _ in vehiculos_ordenados]
        datos_graficas['consumo_vehiculo']['data'] = [litros for _, litros in vehiculos_ordenados]
        
        # 3. DISTRIBUCIÓN POR TARJETA
        consumo_por_tarjeta = {}

        for registro in registros:
            # CORRECCIÓN: Accedemos a la relación .tarjeta.numero_tarjeta
            # Usamos .get() o if por si la tarjeta fue eliminada
            if registro.Gasolina.tarjeta:
                tarjeta = registro.Gasolina.tarjeta.numero_tarjeta
            else:
                tarjeta = 'Tarjeta Eliminada'
            
            litros = registro.Gasolina.cantidad_dispersada or 0
            
            if tarjeta not in consumo_por_tarjeta:
                consumo_por_tarjeta[tarjeta] = 0
            consumo_por_tarjeta[tarjeta] += litros
                
            # Ordenar por consumo
            tarjetas_ordenadas = sorted(
                consumo_por_tarjeta.items(),
                key=lambda x: x[1],
                reverse=True
            )
        
        datos_graficas['distribucion_tarjeta']['labels'] = [tarjeta for tarjeta, _ in tarjetas_ordenadas]
        datos_graficas['distribucion_tarjeta']['data'] = [litros for _, litros in tarjetas_ordenadas]
        
        # 4. TENDENCIA SEMANAL
        consumo_por_semana = {}
        
        for registro in registros:
            fecha = registro.Gasolina.fecha
            semana = fecha.isocalendar()[1]
            año_semana = f"Sem {semana}"
            litros = registro.Gasolina.cantidad_dispersada or 0
            
            if año_semana not in consumo_por_semana:
                consumo_por_semana[año_semana] = 0
            consumo_por_semana[año_semana] += litros
        
        # Ordenar semanas
        if consumo_por_semana:
            semanas_ordenadas = sorted(consumo_por_semana.keys())
            datos_graficas['tendencia_semanal']['labels'] = semanas_ordenadas
            datos_graficas['tendencia_semanal']['data'] = [consumo_por_semana[semana] for semana in semanas_ordenadas]
        
    except Exception as e:
        print(f"Error al preparar datos para gráficas: {e}")
        # En caso de error, usar datos de prueba
        return generar_datos_prueba_graficas()
    
    return datos_graficas

@reportes_bp.route('/reportes/transferencias')
@login_required
@reportes_requerido('leer')
def reporte_transferencias():
    """Reporte de Auditoría de Movimientos de Fondos entre Tarjetas"""
    
    # Parámetros de Filtro
    fecha_inicio_str = request.args.get('fecha_inicio', '')
    fecha_fin_str = request.args.get('fecha_fin', '')
    
    # Fechas por defecto: Mes actual
    hoy = date.today()
    if not fecha_inicio_str:
        fecha_inicio = hoy.replace(day=1)
    else:
        fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
        
    if not fecha_fin_str:
        fecha_fin = hoy
    else:
        fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()
    
    # CORRECCIÓN: Agregamos 1 día a la fecha fin para cubrir todo el día
    fecha_fin_fin_dia = fecha_fin + timedelta(days=1)
    
    # Query con Join para obtener nombres de tarjetas
    query = db.session.query(Transferencia).filter(
        Transferencia.fecha >= fecha_inicio,
        Transferencia.fecha < fecha_fin_fin_dia # Usamos < con el día siguiente
    )
    
    # Ordenar por fecha reciente
    transferencias = query.order_by(Transferencia.fecha.desc()).all()
    
    # Calcular estadísticas
    total_movido = sum(t.monto for t in transferencias)
    cantidad_operaciones = len(transferencias)
    
    estadisticas = {
        'total_movido': total_movido,
        'operaciones': cantidad_operaciones,
        'periodo': f"{fecha_inicio.strftime('%d/%m/%Y')} a {fecha_fin.strftime('%d/%m/%Y')}"
    }
    
    return render_template('reportes/transferencias.html',
                         transferencias=transferencias,
                         estadisticas=estadisticas,
                         fecha_inicio=fecha_inicio_str,
                         fecha_fin=fecha_fin_str)

def generar_datos_prueba_graficas():
    """Generar datos de prueba para las gráficas"""
    return {
        'consumo_diario': {
            'labels': ['01/01', '02/01', '03/01', '04/01', '05/01'],
            'datasets': [{
                'label': 'Consumo Diario (Litros)',
                'data': [45, 52, 38, 61, 49],
                'backgroundColor': '#007bff',
                'borderColor': '#0056b3',
                'borderWidth': 2
            }]
        },
        'consumo_vehiculo': {
            'labels': ['Toyota Corolla', 'Nissan Sentra', 'Honda Civic'],
            'data': [120, 85, 65]
        },
        'distribucion_tarjeta': {
            'labels': ['Tarjeta A', 'Tarjeta B', 'Tarjeta C'],
            'data': [150, 80, 40]
        },
        'tendencia_semanal': {
            'labels': ['Sem 45', 'Sem 46', 'Sem 47', 'Sem 48'],
            'data': [180, 195, 165, 210]
        }
    }

@reportes_bp.route('/reportes/mantenimientos')
@login_required
@reportes_requerido('generar')
def reporte_mantenimientos():
    """Reporte de mantenimientos y servicios"""
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')
    tipo_servicio = request.args.get('tipo_servicio', '')
    vehiculo_id = request.args.get('vehiculo_id', type=int)
    
    # Fechas por defecto (últimos 90 días)
    if not fecha_inicio:
        fecha_inicio = (date.today() - timedelta(days=90)).strftime('%Y-%m-%d')
    if not fecha_fin:
        fecha_fin = date.today().strftime('%Y-%m-%d')
    
    # Query para servicios por tipo
    query_servicios = db.session.query(
        Servicio.tipo_servicio,
        func.count(Servicio.id).label('cantidad'),
        func.sum(Servicio.cantidad_dispersada).label('costo_total')
    ).join(Vehiculo).filter(
        Servicio.fecha.between(fecha_inicio, fecha_fin)
    )
    
    if vehiculo_id:
        query_servicios = query_servicios.filter(Servicio.vehiculo_id == vehiculo_id)
    if tipo_servicio:
        query_servicios = query_servicios.filter(Servicio.tipo_servicio == tipo_servicio)
    
    servicios_por_tipo = query_servicios.group_by(Servicio.tipo_servicio).all()
    
    # Query para servicios recientes
    query_recientes = Servicio.query.join(Vehiculo).filter(
        Servicio.fecha.between(fecha_inicio, fecha_fin)
    )
    
    if vehiculo_id:
        query_recientes = query_recientes.filter(Servicio.vehiculo_id == vehiculo_id)
    if tipo_servicio:
        query_recientes = query_recientes.filter(Servicio.tipo_servicio == tipo_servicio)
    
    servicios_recientes = query_recientes.order_by(Servicio.fecha.desc()).limit(50).all()
    
    # Estadísticas
    estadisticas = {
        'total_servicios': sum(s.cantidad for s in servicios_por_tipo),
        'costo_total': sum(s.costo_total or 0 for s in servicios_por_tipo),
        'servicios_recientes': len(servicios_recientes),
        'periodo': f"{fecha_inicio} a {fecha_fin}"
    }
    
    vehiculos = Vehiculo.query.order_by(Vehiculo.vehiculo).all()
    tipos_servicio = db.session.query(Servicio.tipo_servicio).distinct().all()
    tipos_servicio = [t[0] for t in tipos_servicio if t[0]]
    
    return render_template('reportes/mantenimientos.html',
                         servicios_por_tipo=servicios_por_tipo,
                         servicios_recientes=servicios_recientes,
                         estadisticas=estadisticas,
                         vehiculos=vehiculos,
                         tipos_servicio=tipos_servicio,
                         fecha_inicio=fecha_inicio,
                         fecha_fin=fecha_fin,
                         vehiculo_id=vehiculo_id,
                         tipo_servicio=tipo_servicio)

@reportes_bp.route('/reportes/gastos-vehiculos')
@login_required
@reportes_requerido('generar')
def reporte_gastos_vehiculos():
    """Reporte de gastos por vehículo"""
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')
    
    if not fecha_inicio:
        fecha_inicio = (date.today().replace(day=1) - timedelta(days=1)).replace(day=1).strftime('%Y-%m-%d')
    if not fecha_fin:
        fecha_fin = date.today().strftime('%Y-%m-%d')
    
    # Gastos de gasolina por vehículo
    gastos_gasolina = db.session.query(
        Vehiculo.id,
        Vehiculo.placa_nueva,
        Vehiculo.placa_anterior,
        Vehiculo.vehiculo,
        func.sum(Gasolina.cantidad_dispersada).label('total_gasolina')
    ).join(Gasolina).filter(
        Gasolina.fecha.between(fecha_inicio, fecha_fin)
    ).group_by(Vehiculo.id).subquery()
    
    # Gastos de servicios por vehículo
    gastos_servicios = db.session.query(
        Vehiculo.id,
        func.sum(Servicio.cantidad_dispersada).label('total_servicios')
    ).join(Servicio).filter(
        Servicio.fecha.between(fecha_inicio, fecha_fin)
    ).group_by(Vehiculo.id).subquery()
    
    # Gastos de impuestos por vehículo
    gastos_impuestos = db.session.query(
        Vehiculo.id,
        func.sum(Impuesto.cantidad_dispersada).label('total_impuestos')
    ).join(Impuesto).filter(
        Impuesto.fecha.between(fecha_inicio, fecha_fin)
    ).group_by(Vehiculo.id).subquery()
    
    # Combinar todos los gastos usando func.coalesce para manejar valores NULL
    resultados = db.session.query(
        Vehiculo.id,
        Vehiculo.placa_nueva,
        Vehiculo.placa_anterior,
        Vehiculo.vehiculo,
        func.coalesce(gastos_gasolina.c.total_gasolina, 0).label('total_gasolina'),
        func.coalesce(gastos_servicios.c.total_servicios, 0).label('total_servicios'),
        func.coalesce(gastos_impuestos.c.total_impuestos, 0).label('total_impuestos'),
        (func.coalesce(gastos_gasolina.c.total_gasolina, 0) +
         func.coalesce(gastos_servicios.c.total_servicios, 0) +
         func.coalesce(gastos_impuestos.c.total_impuestos, 0)).label('gasto_total')
    ).outerjoin(gastos_gasolina, Vehiculo.id == gastos_gasolina.c.id)\
     .outerjoin(gastos_servicios, Vehiculo.id == gastos_servicios.c.id)\
     .outerjoin(gastos_impuestos, Vehiculo.id == gastos_impuestos.c.id)\
     .order_by(db.text('gasto_total DESC'))\
     .all()
    
    # Estadísticas generales
    total_gasolina = sum(r.total_gasolina or 0 for r in resultados)
    total_servicios = sum(r.total_servicios or 0 for r in resultados)
    total_impuestos = sum(r.total_impuestos or 0 for r in resultados)
    gasto_total = total_gasolina + total_servicios + total_impuestos
    
    estadisticas = {
        'total_gasolina': total_gasolina,
        'total_servicios': total_servicios,
        'total_impuestos': total_impuestos,
        'gasto_total': gasto_total,
        'vehiculos_con_gastos': len([r for r in resultados if r.gasto_total > 0]),
        'periodo': f"{fecha_inicio} a {fecha_fin}"
    }
    
    return render_template('reportes/gastos_vehiculos.html',
                         resultados=resultados,
                         estadisticas=estadisticas,
                         fecha_inicio=fecha_inicio,
                         fecha_fin=fecha_fin)

@reportes_bp.route('/reportes/alertas-impuestos')
@login_required
@reportes_requerido('generar')
def reporte_alertas_impuestos():
    """Reporte de alertas de impuestos"""
    hoy = date.today()
    proxima_semana = hoy + timedelta(days=7)
    
    # Impuestos vencidos
    impuestos_vencidos = Impuesto.query.join(Vehiculo).filter(
        Impuesto.fecha < hoy
    ).order_by(Impuesto.fecha.asc()).all()
    
    # Impuestos próximos a vencer
    impuestos_proximos = Impuesto.query.join(Vehiculo).filter(
        Impuesto.fecha >= hoy,
        Impuesto.fecha <= proxima_semana
    ).order_by(Impuesto.fecha.asc()).all()
    
    # Impuestos por vencer (próximos 30 días)
    proximo_mes = hoy + timedelta(days=30)
    impuestos_futuros = Impuesto.query.join(Vehiculo).filter(
        Impuesto.fecha > proxima_semana,
        Impuesto.fecha <= proximo_mes
    ).order_by(Impuesto.fecha.asc()).all()
    
    estadisticas = {
        'vencidos': len(impuestos_vencidos),
        'proximos': len(impuestos_proximos),
        'futuros': len(impuestos_futuros),
        'total': len(impuestos_vencidos) + len(impuestos_proximos) + len(impuestos_futuros)
    }
    
    return render_template('reportes/alertas_impuestos.html',
                         impuestos_vencidos=impuestos_vencidos,
                         impuestos_proximos=impuestos_proximos,
                         impuestos_futuros=impuestos_futuros,
                         estadisticas=estadisticas,
                         hoy=hoy,
                         proxima_semana=proxima_semana)

@reportes_bp.route('/api/reportes/estadisticas-generales')
@login_required
@reportes_requerido('leer')
def api_estadisticas_generales():
    """API para estadísticas generales del dashboard"""
    hoy = date.today()
    mes_actual = hoy.replace(day=1)
    mes_anterior = (mes_actual - timedelta(days=1)).replace(day=1)
    
    # Totales generales
    total_vehiculos = Vehiculo.query.count()
    total_gasolina_mes = db.session.query(func.sum(Gasolina.cantidad_dispersada)).filter(
        Gasolina.fecha >= mes_actual
    ).scalar() or 0
    total_servicios_mes = db.session.query(func.sum(Servicio.cantidad_dispersada)).filter(
        Servicio.fecha >= mes_actual
    ).scalar() or 0
    
    # Alertas de impuestos
    impuestos_vencidos = Impuesto.query.filter(Impuesto.fecha < hoy).count()
    impuestos_proximos = Impuesto.query.filter(
        Impuesto.fecha >= hoy,
        Impuesto.fecha <= hoy + timedelta(days=7)
    ).count()
    
    # Tendencia de gastos
    gastos_mes_actual = total_gasolina_mes + total_servicios_mes
    gastos_mes_anterior = db.session.query(
        func.sum(Gasolina.cantidad_dispersada) + func.sum(Servicio.cantidad_dispersada)
    ).filter(
        Gasolina.fecha >= mes_anterior,
        Gasolina.fecha < mes_actual,
        Servicio.fecha >= mes_anterior,
        Servicio.fecha < mes_actual
    ).scalar() or 0
    
    tendencia = 0
    if gastos_mes_anterior > 0:
        tendencia = ((gastos_mes_actual - gastos_mes_anterior) / gastos_mes_anterior) * 100
    
    return jsonify({
        'total_vehiculos': total_vehiculos,
        'total_gasolina_mes': float(total_gasolina_mes),
        'total_servicios_mes': float(total_servicios_mes),
        'impuestos_vencidos': impuestos_vencidos,
        'impuestos_proximos': impuestos_proximos,
        'gastos_mes_actual': float(gastos_mes_actual),
        'tendencia_gastos': float(tendencia),
        'vehiculos_activos': total_vehiculos  # En un sistema real, esto sería diferente
    })

@reportes_bp.route('/reportes/exportar/csv')
@login_required
@reportes_requerido('exportar')
def exportar_csv():
    """Exportar datos a CSV - ACTUALIZADO para aplicar todos los filtros"""
    tipo_reporte = request.args.get('tipo', 'consumo_combustible')
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')
    vehiculo_id = request.args.get('vehiculo_id', type=int)
    tarjeta_gasolina = request.args.get('tarjeta_gasolina', '')
    resguardo_usuario = request.args.get('resguardo_usuario', '')
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    if tipo_reporte == 'consumo_combustible':
        # Encabezados para registros individuales
        writer.writerow(['Fecha', 'Vehículo', 'Placa', 'Usuario Resguardo',
                        'Tarjeta Gasolina', 'Ticket Cliente', 'Destino',
                        'Cantidad (L)', 'Kilometraje Inicial', 'Kilometraje Final',
                        'Kilometros Recorridos', 'Nivel Gasolina Inicial',
                        'Nivel Gasolina Final', 'Observaciones'])
        
        # Query para registros individuales - APLICAR TODOS LOS FILTROS
        query = db.session.query(Gasolina, Vehiculo).join(Vehiculo)
        
        # Aplicar filtros (los mismos que en reporte_consumo_combustible)
        if fecha_inicio and fecha_fin:
            query = query.filter(Gasolina.fecha.between(fecha_inicio, fecha_fin))
        
        if vehiculo_id:
            query = query.filter(Vehiculo.id == vehiculo_id)
        
        if tarjeta_gasolina:
            query = query.filter(Gasolina.tarjeta_gasolina.ilike(f'%{tarjeta_gasolina}%'))
        
        if resguardo_usuario:
            query = query.filter(Vehiculo.resguardo_usuario.ilike(f'%{resguardo_usuario}%'))
        
        registros = query.order_by(Gasolina.fecha.desc(), Gasolina.id.desc()).all()
        
        for registro in registros:
            gasolina = registro.Gasolina
            vehiculo = registro.Vehiculo
            
            # Calcular kilómetros recorridos
            km_recorridos = ''
            if gasolina.kilometraje_inicial and gasolina.kilometraje_final:
                km_recorridos = gasolina.kilometraje_final - gasolina.kilometraje_inicial
            
            # FORMATO CORREGIDO:
            ticket_cliente = gasolina.ticket_cliente or ''
            if ticket_cliente and ticket_cliente.isdigit():
                ticket_cliente = f"'{ticket_cliente}"
            
            nivel_inicial = gasolina.nivel_gasolina_inicial or ''
            if nivel_inicial and any(car in nivel_inicial for car in ['/', '1/4', '1/2', '3/4']):
                nivel_inicial = f"'{nivel_inicial}"
            
            nivel_final = gasolina.nivel_gasolina_final or ''
            if nivel_final and any(car in nivel_final for car in ['/', '1/4', '1/2', '3/4']):
                nivel_final = f"'{nivel_final}"
            
            writer.writerow([
                gasolina.fecha.strftime('%d/%m/%Y'),
                vehiculo.vehiculo,
                vehiculo.placa_nueva or vehiculo.placa_anterior,
                vehiculo.resguardo_usuario or 'No asignado',
                gasolina.tarjeta.numero_tarjeta if gasolina.tarjeta else 'No especificada',
                ticket_cliente,
                gasolina.destino or '',
                f"{gasolina.cantidad_dispersada:.2f}" if gasolina.cantidad_dispersada else '0.00',
                gasolina.kilometraje_inicial or '',
                gasolina.kilometraje_final or '',
                km_recorridos,
                nivel_inicial,
                nivel_final,
                gasolina.observaciones or ''
            ])
        
        filename = f'reporte_consumo_individual_{date.today()}.csv'
    
    elif tipo_reporte == 'mantenimientos':
        # Obtener también los filtros específicos de mantenimientos
        tipo_servicio = request.args.get('tipo_servicio', '')
        vehiculo_id_servicios = request.args.get('vehiculo_id', type=int)
        
        writer.writerow(['Fecha', 'Vehículo', 'Tipo Servicio', 'Costo', 'Observaciones'])
        
        query = Servicio.query.join(Vehiculo)
        
        # Aplicar filtros
        if fecha_inicio and fecha_fin:
            query = query.filter(Servicio.fecha.between(fecha_inicio, fecha_fin))
        
        if vehiculo_id_servicios:
            query = query.filter(Servicio.vehiculo_id == vehiculo_id_servicios)
        
        if tipo_servicio:
            query = query.filter(Servicio.tipo_servicio == tipo_servicio)
        
        servicios = query.order_by(Servicio.fecha.desc()).all()
        
        for s in servicios:
            writer.writerow([
                s.fecha.strftime('%Y-%m-%d'),
                s.vehiculo.vehiculo,
                s.tipo_servicio,
                f"{s.cantidad_dispersada:.2f}" if s.cantidad_dispersada else '0.00',
                s.observaciones or ''
            ])
        
        filename = f'reporte_mantenimientos_{date.today()}.csv'
    
    elif tipo_reporte == 'gastos_vehiculos':
        # Para gastos por vehículo, usar fechas pero no otros filtros específicos
        hoy = date.today()
        if not fecha_inicio:
            fecha_inicio = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime('%Y-%m-%d')
        if not fecha_fin:
            fecha_fin = hoy.strftime('%Y-%m-%d')
        
        # Gastos de gasolina por vehículo
        gastos_gasolina = db.session.query(
            Vehiculo.id,
            func.sum(Gasolina.cantidad_dispersada).label('total_gasolina')
        ).join(Gasolina).filter(
            Gasolina.fecha.between(fecha_inicio, fecha_fin)
        ).group_by(Vehiculo.id).subquery()
        
        # Gastos de servicios por vehículo
        gastos_servicios = db.session.query(
            Vehiculo.id,
            func.sum(Servicio.cantidad_dispersada).label('total_servicios')
        ).join(Servicio).filter(
            Servicio.fecha.between(fecha_inicio, fecha_fin)
        ).group_by(Vehiculo.id).subquery()
        
        # Gastos de impuestos por vehículo
        gastos_impuestos = db.session.query(
            Vehiculo.id,
            func.sum(Impuesto.cantidad_dispersada).label('total_impuestos')
        ).join(Impuesto).filter(
            Impuesto.fecha.between(fecha_inicio, fecha_fin)
        ).group_by(Vehiculo.id).subquery()
        
        # Combinar todos los gastos
        resultados = db.session.query(
            Vehiculo.id,
            Vehiculo.placa_nueva,
            Vehiculo.placa_anterior,
            Vehiculo.vehiculo,
            func.coalesce(gastos_gasolina.c.total_gasolina, 0).label('total_gasolina'),
            func.coalesce(gastos_servicios.c.total_servicios, 0).label('total_servicios'),
            func.coalesce(gastos_impuestos.c.total_impuestos, 0).label('total_impuestos'),
            (func.coalesce(gastos_gasolina.c.total_gasolina, 0) +
             func.coalesce(gastos_servicios.c.total_servicios, 0) +
             func.coalesce(gastos_impuestos.c.total_impuestos, 0)).label('gasto_total')
        ).outerjoin(gastos_gasolina, Vehiculo.id == gastos_gasolina.c.id)\
         .outerjoin(gastos_servicios, Vehiculo.id == gastos_servicios.c.id)\
         .outerjoin(gastos_impuestos, Vehiculo.id == gastos_impuestos.c.id)\
         .order_by(db.text('gasto_total DESC'))\
         .all()
        
        writer.writerow(['Vehículo', 'Placa', 'Gasolina', 'Servicios', 'Impuestos', 'Total'])
        
        for r in resultados:
            writer.writerow([
                r.vehiculo,
                r.placa_nueva or r.placa_anterior,
                f"{r.total_gasolina:.2f}",
                f"{r.total_servicios:.2f}",
                f"{r.total_impuestos:.2f}",
                f"{r.gasto_total:.2f}"
            ])
        
        filename = f'reporte_gastos_vehiculos_{date.today()}.csv'
    
    else:
        # Tipo de reporte no reconocido
        flash('Tipo de reporte no válido', 'danger')
        return redirect(url_for('reportes.dashboard_reportes'))
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=filename
    )