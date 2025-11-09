from flask import Flask, request, jsonify, session
from models import db, User, Booking, Destination
from config import Config
from functools import wraps
from flask_cors import CORS
from flask_session import Session
from werkzeug.security import generate_password_hash
from datetime import datetime
import os

# === APP SETUP ===
app = Flask(__name__, static_folder='public', static_url_path='/')
app.config.from_object(Config)
db.init_app(app)
CORS(app)
Session(app)

# === DECORATORS ===
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Login required'}), 401
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user_id = session.get('user_id')
        if not user_id:
            return jsonify({'error': 'Login required'}), 401
        user = User.query.get(user_id)
        if not user or user.role != 'admin':
            return jsonify({'error': 'Admin access only'}), 403
        return f(*args, **kwargs)
    return decorated


# === DATABASE INITIALIZATION ===
def initialize_database(app):
    with app.app_context():
        db.create_all()

        # Create admin if missing
        if User.query.filter_by(email='admin@travel.com').first() is None:
            admin = User(name='Admin', email='admin@travel.com', role='admin')
            admin.set_password('admin123') # Uses set_password from models.py
            db.session.add(admin)

        # Insert sample destinations if empty
        if Destination.query.count() == 0:
            destinations = [
                Destination(name='Bali, Indonesia', country='Indonesia', price_per_person=600.00,
                            image_url='img/bali.jpg', description='Beaches, temples, culture', is_popular=True),
                Destination(name='Paris, France', country='France', price_per_person=1200.00,
                            image_url='img/paris.jpg', description='Eiffel Tower, romance', is_popular=True),
                Destination(name='Tokyo, Japan', country='Japan', price_per_person=1500.00,
                            image_url='img/tokyo.jpg', description='Tech, food, anime', is_popular=True),
                Destination(name='New York, USA', country='USA', price_per_person=1000.00,
                            image_url='img/newyork.jpg', description='Heartbeat of the world', is_popular=False),
                Destination(name='Santorini, Greece', country='Greece', price_per_person=1400.00,
                            image_url='img/santorini.jpg', description='Cliffside views', is_popular=False),
            ]
            db.session.add_all(destinations)

        db.session.commit()
        print("✅ DATABASE INITIALIZED SUCCESSFULLY.")


# === USER ROUTES ===

@app.route('/')
def index():
    return app.send_static_file('index.html')

# USER: REGISTER
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    if User.query.filter_by(email=data['email']).first():
        return jsonify({'success': False, 'error': 'Email already exists'}), 409
    new_user = User(name=data['name'], email=data['email'])
    new_user.set_password(data['password'])
    db.session.add(new_user)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Registration successful'}), 201


# USER: LOGIN
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    user = User.query.filter_by(email=data['email']).first()
    if user and user.check_password(data['password']):
        session['user_id'] = user.id
        return jsonify({'success': True, 'user': {'role': user.role, 'name': user.name}})
    return jsonify({'success': False, 'error': 'Invalid email or password'}), 401


# USER: LOGOUT
@app.route('/api/logout')
def logout():
    session.clear()
    return jsonify({'success': True})


# USER: PROFILE (for header/nav check)
@app.route('/api/me')
def me():
    user_id = session.get('user_id')
    if user_id:
        user = User.query.get(user_id)
        if user:
            return jsonify({'logged_in': True, 'user': {'name': user.name, 'role': user.role}})
    return jsonify({'logged_in': False})


# === USER: VIEW MY BOOKINGS (FIXED) ===
@app.route('/api/my-bookings')
@login_required
def my_bookings():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Login required'}), 401

    # Fetch all bookings for the current user, ordered by most recent
    bookings = Booking.query.filter_by(user_id=session['user_id']).order_by(Booking.booked_at.desc()).all()

    # CRITICAL: Return all required fields
    return jsonify([
        {
            'id': b.id,
            'destination': b.destination_obj.name, # Correctly fetch destination name via relationship
            'checkin': b.checkin.strftime('%Y-%m-%d'),
            'checkout': b.checkout.strftime('%Y-%m-%d'), 
            'total': str(b.total), # Must be string for JSON serialization
            'status': b.status,
            'date': b.booked_at.strftime('%Y-%m-%d %H:%M'), # Used for 'Booked On' column
            'guests': b.guests # Required field
        }
        for b in bookings
    ])


# === USER: CREATE BOOKING (POST) ===
@app.route('/api/bookings', methods=['POST'])
@login_required
def create_booking():
    data = request.json
    
    # 1. Fetch Destination details
    destination = Destination.query.filter_by(name=data['destination']).first()
    if not destination:
        return jsonify({'error': 'Invalid destination selected'}), 400

    try:
        new_booking = Booking(
            user_id=session['user_id'],
            destination_id=destination.id, 
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            guests=data['guests'],
            checkin=datetime.strptime(data['checkin'], '%Y-%m-%d').date(),
            checkout=datetime.strptime(data['checkout'], '%Y-%m-%d').date(),
            notes=data.get('notes'),
            total=data['total'],
            status='pending'
        )
        db.session.add(new_booking)
        db.session.commit()
        return jsonify({'success': True, 'booking_id': new_booking.id}), 201

    except Exception as e:
        db.session.rollback()
        print(f"Booking error: {e}")
        return jsonify({'success': False, 'error': f'Failed to create booking: {str(e)}'}), 500


# === ADMIN ROUTES ===

# ADMIN: VIEW ALL BOOKINGS
@app.route('/api/admin/bookings')
@admin_required
def admin_bookings():
    bookings = Booking.query.order_by(Booking.booked_at.desc()).all()
    return jsonify([
        {
            'id': b.id,
            'name': b.name,
            'destination': b.destination_obj.name, # Correctly fetch destination name
            'total': str(b.total),
            'status': b.status
        }
        for b in bookings
    ])


# ADMIN: STATS (For admin.html dashboard)
@app.route('/api/admin/stats')
@admin_required
def admin_stats():
    total_users = User.query.count()
    total_bookings = Booking.query.count()
    total_revenue = db.session.query(db.func.sum(Booking.total)).scalar() or 0
    
    dest_revenue = {}
    for row in db.session.query(Destination.name, db.func.sum(Booking.total)).join(Booking).group_by(Destination.name).all():
        dest_revenue[row[0]] = float(row[1] or 0)
    
    return jsonify({
        'total_users': total_users,
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'dest_revenue': dest_revenue
    })


# === MAIN ENTRY ===
if __name__ == '__main__':
    if not os.path.exists('flask_session'):
        os.makedirs('flask_session')
    try:
        initialize_database(app)
    except Exception as e:
        print(f"\n❌ FATAL: Database initialization failed — {e}")
        # Optionally exit here if DB connection is critical
        # exit(1) 

    print("=" * 70)
    print("🚀 SERVER RUNNING AT: http://127.0.0.1:5000")
    print("👑 ADMIN LOGIN: admin@travel.com / admin123")
    print("=" * 70)
    app.run(debug=True, port=5000)