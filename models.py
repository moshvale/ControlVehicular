from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    nombre_completo = db.Column(db.String(200), nullable=False)
    activo = db.Column(db.Boolean, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    ultimo_acceso = db.Column(db.DateTime)
    # Relaciones
    roles = db.relationship('Rol', secondary='usuarios_roles', backref=db.backref('usuarios', lazy='dynamic'))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def tiene_rol(self, nombre_rol):
        """Verificar si el usuario tiene un rol específico"""
        return any(rol.nombre_rol == nombre_rol for rol in self.roles)
    
    def tiene_permiso(self, nombre_permiso):
        """Verificar si el usuario tiene un permiso específico"""
        # Super Administrador tiene todos los permisos
        if any(rol.nombre_rol == 'Super Administrador' for rol in self.roles):
            return True
        
        # Verificar permisos en todos los roles del usuario
        for rol in self.roles:
            for permiso in rol.permisos:
                if permiso.nombre_permiso == nombre_permiso:
                    return True
        return False
    
    def obtener_permisos(self):
        """Obtener todos los permisos del usuario"""
        permisos = set()
        
        # Super Administrador tiene todos los permisos
        if any(rol.nombre_rol == 'Super Administrador' for rol in self.roles):
            # Retornar todos los permisos posibles
            from blueprints.roles_permisos import MODULOS_PERMISOS
            for modulo, acciones in MODULOS_PERMISOS.items():
                for accion in acciones:
                    permisos.add(f'{modulo}.{accion}')
            return list(permisos)
        
        # Obtener permisos de los roles
        for rol in self.roles:
            for permiso in rol.permisos:
                permisos.add(permiso.nombre_permiso)
        
        return list(permisos)

    def __repr__(self):
        return f'<Usuario {self.username}>'

class Rol(db.Model):
    __tablename__ = 'roles'

    id = db.Column(db.Integer, primary_key=True)
    nombre_rol = db.Column(db.String(80), unique=True, nullable=False)
    descripcion = db.Column(db.String(255))
    
    # Relación con permisos
    permisos = db.relationship('Permiso', secondary='roles_permisos', backref=db.backref('roles', lazy='dynamic'))

class Permiso(db.Model):
    __tablename__ = 'permisos'

    id = db.Column(db.Integer, primary_key=True)
    nombre_permiso = db.Column(db.String(80), unique=True, nullable=False)
    modulo = db.Column(db.String(80), nullable=False)
    accion = db.Column(db.String(80), nullable=False)

class UsuarioRol(db.Model):
    __tablename__ = 'usuarios_roles'

    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), primary_key=True)
    rol_id = db.Column(db.Integer, db.ForeignKey('roles.id'), primary_key=True)

class RolPermiso(db.Model):
    __tablename__ = 'roles_permisos'

    rol_id = db.Column(db.Integer, db.ForeignKey('roles.id'), primary_key=True)
    permiso_id = db.Column(db.Integer, db.ForeignKey('permisos.id'), primary_key=True)

class Vehiculo(db.Model):
    __tablename__ = 'vehiculos'
    
    id = db.Column(db.Integer, primary_key=True)
    placa_anterior = db.Column(db.String(20))
    placa_nueva = db.Column(db.String(20))
    vehiculo = db.Column(db.String(200), nullable=False)
    color = db.Column(db.String(50))
    resguardo_usuario = db.Column(db.String(200))
    area_uso = db.Column(db.String(200))
    tipo_asignacion = db.Column(db.String(100))
    tarjeta_circulacion = db.Column(db.String(100))
    usuario_creacion_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    
    # NUEVO CAMPO: URL Documento Soporte
    url_documento_soporte = db.Column(db.String(500))
    # NUEVO CAMPO: Observaciones (texto largo)
    observaciones = db.Column(db.Text)  # <- AGREGAR ESTA LÍNEA

    # Relaciones simplificadas - sin duplicados
    gasolina_registros = db.relationship('Gasolina', backref='vehiculo', lazy='dynamic', cascade='all, delete-orphan')
    servicios_registros = db.relationship('Servicio', backref='vehiculo', lazy='dynamic', cascade='all, delete-orphan')
    impuestos_registros = db.relationship('Impuesto', backref='vehiculo', lazy='dynamic', cascade='all, delete-orphan')

class Gasolina(db.Model):
    __tablename__ = 'gasolina'
    
    id = db.Column(db.Integer, primary_key=True)
    vehiculo_id = db.Column(db.Integer, db.ForeignKey('vehiculos.id'), nullable=False)
    tarjeta_id = db.Column(db.Integer, db.ForeignKey('tarjetas.id'), nullable=True)
    # Agregamos esta relación para facilitar la programación más adelante
    tarjeta = db.relationship('Tarjeta', backref='registros_gasolina')
    fecha = db.Column(db.Date, nullable=False)
    soporte_documental = db.Column(db.String(255))
    cantidad_dispersada = db.Column(db.Float)
    destino = db.Column(db.String(200))
    kilometraje_inicial = db.Column(db.Integer)
    kilometraje_final = db.Column(db.Integer)
    nivel_gasolina_inicial = db.Column(db.String(50))
    nivel_gasolina_final = db.Column(db.String(50))
    observaciones = db.Column(db.Text)
    usuario_creacion_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    
    # Campos existentes
    ticket_cliente = db.Column(db.String(100), nullable=True)
    
    # NUEVO CAMPO: URL Documento Soporte
    url_documento_soporte = db.Column(db.String(500))
    
    def __repr__(self):
        return f'<Gasolina {self.id} - Vehículo {self.vehiculo_id}>'

class Servicio(db.Model):
    __tablename__ = 'servicios'
    
    id = db.Column(db.Integer, primary_key=True)
    vehiculo_id = db.Column(db.Integer, db.ForeignKey('vehiculos.id'), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    soporte_documental = db.Column(db.String(255))
    tipo_servicio = db.Column(db.String(200))
    cantidad_dispersada = db.Column(db.Float)
    observaciones = db.Column(db.Text)
    usuario_creacion_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    
    # NUEVO CAMPO: URL Documento Soporte
    url_documento_soporte = db.Column(db.String(500))

class Impuesto(db.Model):
    __tablename__ = 'impuestos'
    
    id = db.Column(db.Integer, primary_key=True)
    vehiculo_id = db.Column(db.Integer, db.ForeignKey('vehiculos.id'), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    soporte_documental = db.Column(db.String(255))
    tipo_impuesto = db.Column(db.String(200))
    cantidad_dispersada = db.Column(db.Float)
    observaciones = db.Column(db.Text)
    usuario_creacion_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    
    # NUEVO CAMPO: URL Documento Soporte
    url_documento_soporte = db.Column(db.String(500))
    
class Tarjeta(db.Model):
    #"""
    #Modelo para representar una tarjeta de combustible como un activo financiero.
    #Es independiente de los vehículos y mantiene su propio saldo y estado.
    #"""
    __tablename__ = 'tarjetas'

    id = db.Column(db.Integer, primary_key=True)
    
    # Número único de la tarjeta (ej: "TC-001", "4242...")
    # unique=True impide duplicados
    numero_tarjeta = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    # Saldo disponible en la tarjeta
    saldo_actual = db.Column(db.Float, default=0.0)
    
    # Estado de la tarjeta para control logístico
    # Valores esperados: 'Activa', 'Inactiva', 'Robada', 'Perdida'
    estado = db.Column(db.String(20), default='Activa')
    
    # Titular o persona a cargo (opcional, para logística interna)
    titular = db.Column(db.String(200), nullable=True)
    
    # Auditoría estándar
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    usuario_creacion_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    
    # Relación con el usuario que creó la tarjeta
    creador = db.relationship('Usuario', backref='tarjetas_creadas')

    def __repr__(self):
        return f'<Tarjeta {self.numero_tarjeta} - Saldo: ${self.saldo_actual}>'

    def descontar_saldo(self, monto):
        """Método helper para descontar saldo de forma segura"""
        if self.saldo_actual >= monto:
            self.saldo_actual -= monto
            return True
        return False

    def acreditar_saldo(self, monto):
        """Método helper para agregar saldo"""
        self.saldo_actual += monto

class Transferencia(db.Model):
    #"""
    #Modelo para registrar la auditoría y movimientos financieros entre tarjetas.
    #Permite rastrear la logística de transferencia de fondos y mantener el control contable.
    #"""
    __tablename__ = 'transferencias'

    id = db.Column(db.Integer, primary_key=True)

    # FK hacia la tarjeta que envía el dinero (origen)
    tarjeta_origen_id = db.Column(db.Integer, db.ForeignKey('tarjetas.id'), nullable=False)

    # FK hacia la tarjeta que recibe el dinero (destino)
    tarjeta_destino_id = db.Column(db.Integer, db.ForeignKey('tarjetas.id'), nullable=False)

    # Monto transferido
    monto = db.Column(db.Float, nullable=False)

    # Timestamp automático del movimiento
    fecha = db.Column(db.DateTime, default=datetime.utcnow)

    # Justificación del movimiento (Auditoría)
    motivo = db.Column(db.String(500))

    # Relaciones inversas para acceder fácilmente desde el objeto Tarjeta
    # IMPORTANTE: Usamos 'foreign_keys' para distinguir a qué ID nos referimos
    # ya que ambas FK apuntan a la misma tabla (tarjetas)
    origen = db.relationship('Tarjeta', foreign_keys=[tarjeta_origen_id], backref='transferencias_salientes')
    destino = db.relationship('Tarjeta', foreign_keys=[tarjeta_destino_id], backref='transferencias_entrantes')

    def __repr__(self):
        return f'<Transferencia ${self.monto} de {self.origen.numero_tarjeta} a {self.destino.numero_tarjeta}>'