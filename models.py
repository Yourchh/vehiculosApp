from flask_sqlalchemy import SQLAlchemy

# Instancia de SQLAlchemy
db = SQLAlchemy()

# --- Modelos de la Base de Datos ---

class Vehiculo(db.Model):
    """
    Modelo para la tabla 'Vehiculos'.
    Almacena la información de cada vehículo de la flotilla.
    """
    __tablename__ = 'vehiculos'
    id = db.Column(db.Integer, primary_key=True)
    placas = db.Column(db.String(10), unique=True, nullable=False)
    modelo = db.Column(db.String(100), nullable=False)
    conductor_asignado = db.Column(db.String(150), nullable=True)

    # Relaciones
    # 'lazy=True' significa que los viajes y mantenimientos se cargan cuando se accede a ellos
    viajes = db.relationship('Viaje', backref='vehiculo', lazy=True, cascade="all, delete-orphan")
    mantenimientos = db.relationship('Mantenimiento', backref='vehiculo', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        """Convierte el objeto Vehiculo a un diccionario."""
        return {
            'id': self.id,
            'placas': self.placas,
            'modelo': self.modelo,
            'conductor_asignado': self.conductor_asignado
        }

class Viaje(db.Model):
    """
    Modelo para la tabla 'Viajes'.
    Registra cada viaje realizado por un vehículo.
    """
    __tablename__ = 'viajes'
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False)
    destino = db.Column(db.String(200), nullable=False)
    km_inicial = db.Column(db.Float, nullable=False)
    km_final = db.Column(db.Float, nullable=False)
    combustible_usado = db.Column(db.Float, nullable=True) # Opcional
    
    # Clave Foránea
    vehiculo_id = db.Column(db.Integer, db.ForeignKey('vehiculos.id'), nullable=False)

    def to_dict(self):
        """Convierte el objeto Viaje a un diccionario."""
        return {
            'id': self.id,
            'vehiculo_id': self.vehiculo_id,
            'placas_vehiculo': self.vehiculo.placas, # Incluimos placas para fácil referencia
            'fecha': self.fecha.strftime('%Y-%m-%d'),
            'destino': self.destino,
            'km_inicial': self.km_inicial,
            'km_final': self.km_final,
            'km_recorridos': self.km_final - self.km_inicial,
            'combustible_usado': self.combustible_usado
        }

class Mantenimiento(db.Model):
    """
    Modelo para la tabla 'Mantenimientos'.
    Registra los servicios de mantenimiento de cada vehículo.
    """
    __tablename__ = 'mantenimientos'
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.Date, nullable=False)
    tipo = db.Column(db.String(150), nullable=False) # Ej: "Cambio de aceite", "Frenos"
    costo = db.Column(db.Float, nullable=False)
    observaciones = db.Column(db.Text, nullable=True)

    # Clave Foránea
    vehiculo_id = db.Column(db.Integer, db.ForeignKey('vehiculos.id'), nullable=False)

    def to_dict(self):
        """Convierte el objeto Mantenimiento a un diccionario."""
        return {
            'id': self.id,
            'vehiculo_id': self.vehiculo_id,
            'placas_vehiculo': self.vehiculo.placas, # Incluimos placas
            'fecha': self.fecha.strftime('%Y-%m-%d'),
            'tipo': self.tipo,
            'costo': self.costo,
            'observaciones': self.observaciones
        }