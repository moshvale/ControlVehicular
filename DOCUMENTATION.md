# 📊 Documentación del Proyecto: Control Vehicular

## 🎯 Descripción General
**Control Vehicular** es una aplicación web diseñada para gestionar de forma integral la operación y control de flotillas vehiculares. Permite administrar vehículos, consumo de combustible, servicios de mantenimiento, impuestos y tarjetas de combustible, con un sistema robusto de seguridad y auditoría.

---

## 🔧 Tecnología Empleada

| Componente | Tecnología | Versión |
|-----------|-----------|---------|
| **Framework Backend** | Flask | 2.3.3 |
| **ORM Database** | Flask-SQLAlchemy | 3.0.5 |
| **Autenticación** | Flask-Login | 0.6.3 |
| **Server WSGI** | Werkzeug | 2.3.7 |
| **Hash Seguro** | bcrypt | 4.0.1 |
| **Configuración** | python-dotenv | 1.0.0 |
| **Base de Datos** | SQLite (por defecto) | - |
| **Frontend** | HTML5/CSS3/JavaScript | - |

---

## 📦 Módulos Principales

### 1. **Módulo de Vehículos** (`vehiculos.py`)
- CRUD completo de vehículos
- Campos: placa anterior/nueva, descripción, color, área de uso, tipo de asignación
- Almacenamiento de documentos de soporte (URL)
- Observaciones y notas técnicas
- Relaciones con combustible, servicios e impuestos

### 2. **Módulo de Gasolina** (`gasolina.py`)
- Registro de consumo de combustible con relación a tarjetas
- Seguimiento de kilómetros (inicial/final)
- Niveles de combustible (inicial/final)
- Destino de traslado y ticket del cliente
- Descuento automático de saldo en tarjetas
- Filtrado por vehículo, tarjeta y usuario resguardista

### 3. **Módulo de Servicios** (`servicios.py`)
- Registro de mantenimiento y servicios vehiculares
- Clasificación por tipo de servicio
- Presupuestos y montos dispersados
- Documentación de soporte
- Observaciones técnicas

### 4. **Módulo de Impuestos** (`impuestos.py`)
- Control de obligaciones fiscales (SOAT, RTM, etc.)
- **Estados automáticos:**
  - ✅ Vigente (más de 7 días)
  - ⚠️ Próximo a Vencer (≤ 7 días)
  - ❌ Vencido (pasada la fecha)
- Alertas visuales por estado
- Búsqueda y filtrado

### 5. **Módulo de Usuarios** (`usuarios.py`)
- Gestión de cuentas de usuario
- Campos: username, email, nombre completo
- Estado activo/inactivo
- Registro del último acceso
- Cambio de contraseña y perfil
- Paginación y búsqueda avanzada

### 6. **Módulo de Roles y Permisos** (`roles_permisos.py`)
- Sistema granular basado en **Módulo.Acción**
- **Módulos:** vehículos, gasolina, servicios, impuestos, usuarios, roles, reportes, tarjetas
- **Acciones:** crear, leer, actualizar, eliminar, administrar, generar, exportar, transferir
- Relación many-to-many entre usuarios, roles y permisos
- Super Administrador con acceso total

### 7. **Módulo de Reportes** (`reportes.py`)
- Dashboard de estadísticas
- Reporte de consumo de combustible (últimos 30 días por defecto)
- Reporte de gastos por vehículo
- Reporte de alertas de impuestos (vencidos/próximos)
- Reporte de transferencias de tarjetas
- Reporte de mantenimientos
- Exportación a CSV
- Gráficas interactivas

### 8. **Módulo de Tarjetas** (`tarjetas.py`)
- Gestión de tarjetas de combustible como activos independientes
- Control de saldo en tiempo real
- Estados: Activa, Inactiva, Robada, Perdida
- Número único de tarjeta
- Titular de la tarjeta
- Descuentos automáticos en registros de gasolina

### 9. **Módulo de Transferencias** (en `models.py`)
- Auditoría de movimientos entre tarjetas
- Registra origen, destino, monto y motivo
- Timestamp automático
- Trazabilidad completa de flujos de dinero

---

## 🔒 Seguridad Implementada

### Autenticación
- ✅ **Flask-Login**: Gestión de sesiones
- ✅ **Hash bcrypt**: Almacenamiento seguro de contraseñas
- ✅ **Remember me**: Sesiones persistentes opcionales
- ✅ **Login requerido**: Protección de rutas por defecto

### Control de Acceso
- 🔐 **Sistema RBAC (Role-Based Access Control)**: Roles y permisos
- 🔐 **Decoradores de permisos:**
  - `@permiso_requerido('modulo.accion')` - Permiso específico
  - `@admin_requerido` - Solo administradores
  - `@rol_requerido()` - Roles específicos
- 🔐 **Super Administrador**: Acceso completo a todos los módulos

### Seguridad de Sesión
```python
SESSION_COOKIE_HTTPONLY = True         # Impide acceso via JavaScript
SESSION_COOKIE_SAMESITE = 'Lax'        # Protección CSRF
SESSION_COOKIE_SECURE = False          # Cambiar a True en HTTPS
PERMANENT_SESSION_LIFETIME = 24 horas
```

### Validaciones
- ✅ Validación de entrada en formularios
- ✅ Verificación de unicidad (username, email, placa, tarjeta)
- ✅ Validación de fechas (no futuras)
- ✅ Validación de montos (mayores a cero)
- ✅ Validación de rangos (ej: km final > km inicial)

---

## 📋 Auditoría Implementada

### Campos de Auditoría Estándar
Todas las entidades principales registran:

| Campo | Descripción |
|-------|------------|
| `fecha_creacion` | Timestamp UTC de creación |
| `usuario_creacion_id` | Usuario que realizó la acción |
| `ultimo_acceso` | Último acceso de usuario (Usuario) |

### Modelos con Auditoría
- ✅ **Usuario**: fecha_creacion, ultimo_acceso, usuario_creacion_id
- ✅ **Vehículo**: fecha_creacion, usuario_creacion_id
- ✅ **Gasolina**: usuario_creacion_id
- ✅ **Servicio**: usuario_creacion_id
- ✅ **Impuesto**: usuario_creacion_id
- ✅ **Tarjeta**: fecha_creacion, usuario_creacion_id
- ✅ **Transferencia**: fecha (timestamp automático), motivo (justificación)

### Rastreabilidad de Transacciones Financieras
- 📍 **Tarjeta origen**: Quién envía
- 📍 **Tarjeta destino**: Quién recibe
- 📍 **Monto**: Cantidad transferida
- 📍 **Motivo**: Justificación de la transferencia
- 📍 **Fecha**: Timestamp del movimiento
- 📍 **Usuario**: Quien autoriza (en creador)

### Reportes de Auditoría
- 📊 Reporte de transferencias completo
- 📊 Reporte de consumo de combustible (trazabilidad por vehículo/tarjeta/usuario)
- 📊 Estado de impuestos con seguimiento
- 📊 Dashboard con estadísticas generales

---

## 📊 Estructura de Base de Datos

### Tablas Principales
```
usuarios                 (Usuarios del sistema)
    ├── roles/permisos   (RBAC)
    └── auditoría de acceso

vehiculos               (Flotilla)
    ├── gasolina         (Consumos)
    ├── servicios        (Mantenimiento)
    └── impuestos        (Obligaciones)

tarjetas                (Activos financieros)
    ├── gasolina         (Descuentos automáticos)
    └── transferencias   (Auditoría financiera)
```

---

## 🎨 Características Adicionales

- 📱 Interfaz responsiva con Bootstrap
- 🔍 Búsqueda y filtrado avanzado en todos los módulos
- 📄 Paginación (10 registros por página)
- 📊 Gráficas dinámicas en reportes
- 📥 Exportación a CSV
- 🏷️ URL de documentos soporte almacenados externamente (S3, Drive, etc.)
- 📝 Campos de observaciones en todas las entidades
- 🔔 Alertas visuales (Bootstrap alerts con colores según estado)

---

## 🚀 Flujo de Operación Típico

1. **Login** → Usuario se autentica
2. **Verificación de Permisos** → Sistema valida rol/permisos
3. **CRUD Operations** → Usuario interactúa con módulos autorizados
4. **Auditoría Automática** → Sistema registra cambios (usuario, fecha)
5. **Reportes** → Análisis de datos con trazabilidad completa

---

**Estado**: Proyecto funcional con seguridad y auditoría implementadas en todos los niveles de la aplicación.
