from flask import Flask, render_template, redirect, url_for
from flask_login import LoginManager, current_user
from config import Config
from models import db, Usuario, Vehiculo, Gasolina, Servicio, Impuesto
from auth import auth_bp
from blueprints.vehiculos import vehiculos_bp
from blueprints.gasolina import gasolina_bp
from blueprints.servicios import servicios_bp
from blueprints.impuestos import impuestos_bp
from blueprints.usuarios import usuarios_bp
from blueprints.roles_permisos import roles_permisos_bp, inicializar_permisos_al_inicio
from blueprints.reportes import reportes_bp
from blueprints.tarjetas import tarjetas_bp # <-- AGREGAR ESTE IMPORT
from utils.permisos import register_permisos_context
import os
from datetime import datetime, date, timedelta

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Inicializar extensiones
    db.init_app(app)
    
    # Configurar Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor inicia sesión para acceder a esta página.'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(Usuario, int(user_id))
    
    # Registrar blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(vehiculos_bp)
    app.register_blueprint(gasolina_bp)
    app.register_blueprint(servicios_bp)
    app.register_blueprint(impuestos_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(roles_permisos_bp)
    app.register_blueprint(reportes_bp)
    app.register_blueprint(tarjetas_bp)
    
    # Registrar contexto de permisos
    register_permisos_context(app)
    
    # Inicializar permisos del sistema
    inicializar_permisos_al_inicio(app)
    
    # Funciones helper para templates
    def obtener_estado_impuesto(fecha_impuesto):
        """Determinar el estado de un impuesto basado en su fecha"""
        if isinstance(fecha_impuesto, str):
            fecha_impuesto = datetime.strptime(fecha_impuesto, '%Y-%m-%d').date()
        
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
    
    # Filtros de template personalizados
    @app.template_filter('to_date')
    def to_date_filter(value):
        """Convertir string a fecha"""
        if isinstance(value, str):
            try:
                return datetime.strptime(value, '%Y-%m-%d').date()
            except ValueError:
                return value
        return value
    
    @app.template_filter('format_date')
    def format_date_filter(value, format_str='%d/%m/%Y'):
        """Formatear fecha"""
        if isinstance(value, (datetime, date)):
            return value.strftime(format_str)
        return value
    
    # Context processor para datos del dashboard
    @app.context_processor
    def inject_dashboard_data():
        if current_user.is_authenticated:
            total_vehiculos = Vehiculo.query.count()
            total_registros_gasolina = Gasolina.query.count()
            total_servicios = Servicio.query.count()
            total_impuestos = Impuesto.query.count()
            
            # Últimos registros de gasolina
            ultimos_registros_gasolina = db.session.query(Gasolina).join(Vehiculo).order_by(
                Gasolina.fecha.desc()
            ).limit(5).all()
            
            # Últimos servicios
            ultimos_servicios = db.session.query(Servicio).join(Vehiculo).order_by(
                Servicio.fecha.desc()
            ).limit(5).all()
            
            # Últimos impuestos
            ultimos_impuestos = db.session.query(Impuesto).join(Vehiculo).order_by(
                Impuesto.fecha.asc()  # Ordenar por fecha ascendente para ver próximos
            ).limit(5).all()
            
            # Alertas de impuestos
            hoy = date.today()
            impuestos_vencidos = Impuesto.query.filter(Impuesto.fecha < hoy).count()
            impuestos_proximos = Impuesto.query.filter(
                Impuesto.fecha >= hoy,
                Impuesto.fecha <= hoy + timedelta(days=7)
            ).count()
            
            return {
                'total_vehiculos': total_vehiculos,
                'total_registros_gasolina': total_registros_gasolina,
                'total_servicios': total_servicios,
                'total_impuestos': total_impuestos,
                'ultimos_registros_gasolina': ultimos_registros_gasolina,
                'ultimos_servicios': ultimos_servicios,
                'ultimos_impuestos': ultimos_impuestos,
                'impuestos_vencidos': impuestos_vencidos,
                'impuestos_proximos': impuestos_proximos,
                'obtener_estado_impuesto': obtener_estado_impuesto,
                'obtener_clase_estado': obtener_clase_estado,
                'now': datetime.now(),
                'hoy': hoy
            }
        return {
            'obtener_estado_impuesto': obtener_estado_impuesto,
            'obtener_clase_estado': obtener_clase_estado
        }
    
    # Rutas principales
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return render_template('dashboard.html')
        return redirect(url_for('auth.login'))
    
    @app.route('/dashboard')
    def dashboard():
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        return render_template('dashboard.html')
    
    return app

if __name__ == '__main__':
    app = create_app()
    
    with app.app_context():
        db.create_all()
    
    app.run(debug=True)