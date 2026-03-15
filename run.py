#!/usr/bin/env python3
"""
FaceWatch Surveillance System - Main Entry Point
Run this file to start the Flask application.
"""

import os
import sys

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.models import User, MissingPerson, MissingItem, Sighting, Alert, Camera, ActivityLog

# Create the Flask application
app = create_app()


@app.shell_context_processor
def make_shell_context():
    """Make database models available in Flask shell."""
    return {
        'db': db,
        'User': User,
        'MissingPerson': MissingPerson,
        'MissingItem': MissingItem,
        'Sighting': Sighting,
        'Alert': Alert,
        'Camera': Camera,
        'ActivityLog': ActivityLog
    }


@app.cli.command('init-db')
def init_db():
    """Initialize the database with tables."""
    db.create_all()
    print('✓ Database tables created successfully!')


@app.cli.command('create-admin')
def create_admin():
    """Create an admin user."""
    from werkzeug.security import generate_password_hash
    
    username = input('Enter admin username: ')
    email = input('Enter admin email: ')
    password = input('Enter admin password: ')
    
    # Check if user already exists
    existing_user = User.query.filter(
        (User.username == username) | (User.email == email)
    ).first()
    
    if existing_user:
        print('✗ User with this username or email already exists!')
        return
    
    admin = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        role='admin',
        is_active=True
    )
    
    db.session.add(admin)
    db.session.commit()
    print(f'✓ Admin user "{username}" created successfully!')


@app.cli.command('seed-db')
def seed_db():
    """Seed the database with sample data."""
    from werkzeug.security import generate_password_hash
    from datetime import datetime, timedelta
    
    print('Seeding database...')
    
    # Create sample users
    users_data = [
        {'username': 'admin', 'email': 'admin@facewatch.local', 'password': 'admin123', 'role': 'admin'},
        {'username': 'operator', 'email': 'operator@facewatch.local', 'password': 'operator123', 'role': 'operator'},
        {'username': 'viewer', 'email': 'viewer@facewatch.local', 'password': 'viewer123', 'role': 'user'}
    ]
    
    for user_data in users_data:
        existing = User.query.filter_by(username=user_data['username']).first()
        if not existing:
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                role=user_data['role'],
                is_active=True
            )
            user.set_password(user_data['password'])
            db.session.add(user)
    
    db.session.commit()
    print('✓ Sample users created')
    
    # Create sample cameras
    cameras_data = [
        {'name': 'Main Entrance', 'location': 'Building A - Front Door', 'camera_type': 'webcam', 'resolution': '640x480'},
        {'name': 'Parking Lot', 'location': 'Building A - Parking Area', 'camera_type': 'ip_camera', 'stream_url': 'http://192.168.1.101:8080/video', 'resolution': '1280x720'},
        {'name': 'Lobby', 'location': 'Building A - Main Lobby', 'camera_type': 'rtsp', 'stream_url': 'rtsp://192.168.1.102:554/stream1', 'resolution': '1920x1080'}
    ]
    
    for cam_data in cameras_data:
        existing = Camera.query.filter_by(name=cam_data['name']).first()
        if not existing:
            camera = Camera(
                name=cam_data['name'],
                location=cam_data['location'],
                camera_type=cam_data.get('camera_type', 'webcam'),
                stream_url=cam_data.get('stream_url', ''),
                resolution=cam_data.get('resolution', '640x480'),
                is_active=True,
                status='offline'
            )
            db.session.add(camera)
    
    db.session.commit()
    print('✓ Sample cameras created')
    
    print('\n✓ Database seeding completed!')
    print('\nDefault credentials:')
    print('  Admin: admin / admin123')
    print('  Operator: operator / operator123')
    print('  Viewer: viewer / viewer123')


@app.cli.command('clear-db')
def clear_db():
    """Clear all data from the database."""
    confirm = input('This will delete ALL data. Are you sure? (yes/no): ')
    if confirm.lower() == 'yes':
        db.drop_all()
        db.create_all()
        print('✓ Database cleared successfully!')
    else:
        print('Operation cancelled.')


if __name__ == '__main__':
    # Get configuration from environment or use defaults
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║         FaceWatch Surveillance System v1.0                ║
║         Face Recognition & Missing Person Tracking        ║
╠═══════════════════════════════════════════════════════════╣
║  Server running at: http://{host}:{port}                    ║
║  Debug mode: {'ON' if debug else 'OFF'}                                        ║
║  Press Ctrl+C to quit                                     ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    app.run(host=host, port=port, debug=debug, threaded=True)
