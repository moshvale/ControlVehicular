from app import create_app
from models import db

app = create_app()

with app.app_context():
    # Crea solo la nueva tabla (si no existe)
    db.create_all()
    print("✅ Tabla 'tarjetas' creada exitosamente (o ya existía).")