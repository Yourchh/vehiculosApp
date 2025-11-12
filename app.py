import os
from flask import Flask, render_template, request, jsonify
from models import db, Vehiculo, Viaje, Mantenimiento
from datetime import datetime

# --- Configuración de la Aplicación ---

# Creamos la instancia de la aplicación Flask
# 'application' es el nombre que Elastic Beanstalk busca por defecto.
application = Flask(__name__)

# Configuración de la base de datos
# Para desarrollo local, usamos SQLite.
# Para producción en AWS, configuraremos esto con variables de entorno.
basedir = os.path.abspath(os.path.dirname(__file__))
# Usamos 'vehiculos_local.db' como nombre de archivo de la BD
DB_URI = 'sqlite:///' + os.path.join(basedir, 'vehiculos_local.db')

application.config['SQLALCHEMY_DATABASE_URI'] = DB_URI
application.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializamos la base de datos con la aplicación
db.init_app(application)

# --- Creación de Tablas (Contexto de Aplicación) ---
# Esto crea la base de datos y las tablas si no existen
# al iniciar la app por primera vez.
with application.app_context():
    db.create_all()

# --- Rutas de la Interfaz Web (Frontend) ---

@application.route('/')
def index():
    """
    Ruta principal que sirve la interfaz web (index.html).
    """
    return render_template('index.html')

# --- Rutas de la API REST ---

# 1. GET /api/vehiculos (listar_vehiculos)
@application.route('/api/vehiculos', methods=['GET'])
def listar_vehiculos():
    """
    Lista todos los vehículos registrados.
    """
    try:
        vehiculos = Vehiculo.query.all()
        # Convertimos la lista de objetos a una lista de diccionarios
        lista_vehiculos = [v.to_dict() for v in vehiculos]
        return jsonify(lista_vehiculos), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Ruta ADICIONAL para registrar vehículos (necesaria para el frontend)
@application.route('/api/vehiculos', methods=['POST'])
def registrar_vehiculo():
    """
    Registra un nuevo vehículo.
    """
    data = request.json
    if not data or 'placas' not in data or 'modelo' not in data:
        return jsonify({'error': 'Datos incompletos. Se requiere "placas" y "modelo".'}), 400

    try:
        # Verificar si las placas ya existen
        if Vehiculo.query.filter_by(placas=data['placas']).first():
            return jsonify({'error': 'Las placas ya están registradas.'}), 409

        nuevo_vehiculo = Vehiculo(
            placas=data['placas'],
            modelo=data['modelo'],
            conductor_asignado=data.get('conductor_asignado') # .get() maneja campos opcionales
        )
        db.session.add(nuevo_vehiculo)
        db.session.commit()
        return jsonify(nuevo_vehiculo.to_dict()), 201 # 201 = Creado
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# 2. POST /api/viajes (registrar_viaje)
@application.route('/api/viajes', methods=['POST'])
def registrar_viaje():
    """
    Registra un nuevo viaje para un vehículo.
    """
    data = request.json
    # Validación simple de datos
    campos_requeridos = ['vehiculo_id', 'fecha', 'destino', 'km_inicial', 'km_final']
    if not all(campo in data for campo in campos_requeridos):
        return jsonify({'error': 'Datos incompletos.'}), 400

    try:
        # Verificar que el vehículo exista
        vehiculo = Vehiculo.query.get(data['vehiculo_id'])
        if not vehiculo:
            return jsonify({'error': 'Vehículo no encontrado.'}), 404

        nuevo_viaje = Viaje(
            vehiculo_id=data['vehiculo_id'],
            # Convertimos la fecha de string a objeto date
            fecha=datetime.strptime(data['fecha'], '%Y-%m-%d').date(),
            destino=data['destino'],
            km_inicial=float(data['km_inicial']),
            km_final=float(data['km_final']),
            combustible_usado=data.get('combustible_usado') # Opcional
        )

        if nuevo_viaje.km_final < nuevo_viaje.km_inicial:
             return jsonify({'error': 'El kilometraje final no puede ser menor al inicial.'}), 400

        db.session.add(nuevo_viaje)
        db.session.commit()
        return jsonify(nuevo_viaje.to_dict()), 201
    except ValueError:
        return jsonify({'error': 'Formato de fecha inválido. Usar YYYY-MM-DD.'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# 3. GET /api/viajes/<vehiculo_id> (viajes_por_vehiculo)
@application.route('/api/viajes/<int:vehiculo_id>', methods=['GET'])
def viajes_por_vehiculo(vehiculo_id):
    """
    Muestra todos los viajes de un vehículo específico.
    """
    try:
        vehiculo = Vehiculo.query.get(vehiculo_id)
        if not vehiculo:
            return jsonify({'error': 'Vehículo no encontrado.'}), 404

        viajes = Viaje.query.filter_by(vehiculo_id=vehiculo_id).order_by(Viaje.fecha.desc()).all()
        lista_viajes = [v.to_dict() for v in viajes]
        
        # También devolvemos los datos del vehículo
        return jsonify({
            'vehiculo': vehiculo.to_dict(),
            'viajes': lista_viajes
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# 4. POST /api/mantenimientos (registrar_mantenimiento)
@application.route('/api/mantenimientos', methods=['POST'])
def registrar_mantenimiento():
    """
    Registra un nuevo mantenimiento para un vehículo.
    """
    data = request.json
    campos_requeridos = ['vehiculo_id', 'fecha', 'tipo', 'costo']
    if not all(campo in data for campo in campos_requeridos):
        return jsonify({'error': 'Datos incompletos.'}), 400

    try:
        vehiculo = Vehiculo.query.get(data['vehiculo_id'])
        if not vehiculo:
            return jsonify({'error': 'Vehículo no encontrado.'}), 404

        nuevo_mantenimiento = Mantenimiento(
            vehiculo_id=data['vehiculo_id'],
            fecha=datetime.strptime(data['fecha'], '%Y-%m-%d').date(),
            tipo=data['tipo'],
            costo=float(data['costo']),
            observaciones=data.get('observaciones') # Opcional
        )
        db.session.add(nuevo_mantenimiento)
        db.session.commit()
        return jsonify(nuevo_mantenimiento.to_dict()), 201
    except ValueError:
        return jsonify({'error': 'Formato de fecha inválido. Usar YYYY-MM-DD.'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# 5. GET /api/reportes (generar_reporte)
@application.route('/api/reportes', methods=['GET'])
def generar_reporte():
    """
    Genera estadísticas generales simples.
    """
    try:
        total_vehiculos = Vehiculo.query.count()
        total_viajes = Viaje.query.count()
        total_mantenimientos = Mantenimiento.query.count()
        
        # Suma de costos de mantenimiento
        costo_total_mantenimiento = db.session.query(db.func.sum(Mantenimiento.costo)).scalar() or 0.0

        # Suma de KM recorridos (calculado)
        total_km = 0
        for viaje in Viaje.query.all():
            total_km += (viaje.km_final - viaje.km_inicial)

        reporte = {
            'total_vehiculos': total_vehiculos,
            'total_viajes_registrados': total_viajes,
            'total_mantenimientos_registrados': total_mantenimientos,
            'costo_total_mantenimiento': f"${costo_total_mantenimiento:,.2f}",
            'total_km_recorridos': f"{total_km:,.2f} km"
        }
        return jsonify(reporte), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# --- Ejecución de la Aplicación ---

if __name__ == '__main__':
    # El host '0.0.0.0' permite que la app sea accesible
    # en la red local (útil para pruebas).
    # CAMBIO: Puerto cambiado a 5001 para evitar conflictos en macOS con AirPlay
    application.run(debug=True, host='0.0.0.0', port=5001)