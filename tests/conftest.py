"""
Pytest configuration and fixtures for FaceWatch tests.
"""

import os
import sys
import tempfile
import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.models import User, MissingPerson, Camera, Alert
from werkzeug.security import generate_password_hash


@pytest.fixture(scope='session')
def app():
    """Create application for testing."""
    # Create a temporary database file
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'WTF_CSRF_ENABLED': False,
        'LOGIN_DISABLED': False,
        'SECRET_KEY': 'test-secret-key',
    })
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()
    
    # Cleanup
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture(scope='function')
def client(app):
    """Create a test client for the app."""
    return app.test_client()


@pytest.fixture(scope='function')
def runner(app):
    """Create a test CLI runner for the app."""
    return app.test_cli_runner()


@pytest.fixture(scope='function')
def init_database(app):
    """Initialize a fresh database for each test."""
    with app.app_context():
        db.create_all()
        yield db
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope='function')
def sample_user(app, init_database):
    """Create a sample user for testing."""
    with app.app_context():
        user = User(
            username='testuser',
            email='test@example.com',
            password_hash=generate_password_hash('password123'),
            role='operator',
            is_active=True
        )
        db.session.add(user)
        db.session.commit()
        
        # Return user data (not the object, as session may expire)
        return {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'password': 'password123'
        }


@pytest.fixture(scope='function')
def admin_user(app, init_database):
    """Create an admin user for testing."""
    with app.app_context():
        admin = User(
            username='admin',
            email='admin@example.com',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            is_active=True
        )
        db.session.add(admin)
        db.session.commit()
        
        return {
            'id': admin.id,
            'username': admin.username,
            'email': admin.email,
            'password': 'admin123'
        }


@pytest.fixture(scope='function')
def sample_missing_person(app, init_database, sample_user):
    """Create a sample missing person for testing."""
    from datetime import datetime
    
    with app.app_context():
        person = MissingPerson(
            name='John Doe',
            age=35,
            gender='Male',
            description='Test description for missing person',
            last_seen_location='Test Location',
            last_seen_date=datetime.now(),
            contact_info='555-0123',
            status='active',
            reported_by=sample_user['id']
        )
        db.session.add(person)
        db.session.commit()
        
        return {
            'id': person.id,
            'name': person.name,
            'status': person.status
        }


@pytest.fixture(scope='function')
def sample_camera(app, init_database):
    """Create a sample camera for testing."""
    with app.app_context():
        camera = Camera(
            name='Test Camera',
            location='Test Location',
            stream_url='0',
            is_active=True
        )
        db.session.add(camera)
        db.session.commit()
        
        return {
            'id': camera.id,
            'name': camera.name,
            'stream_url': camera.stream_url
        }


@pytest.fixture(scope='function')
def authenticated_client(client, sample_user):
    """Create an authenticated test client."""
    client.post('/auth/login', data={
        'username': sample_user['username'],
        'password': sample_user['password']
    }, follow_redirects=True)
    return client


@pytest.fixture(scope='function')
def admin_client(client, admin_user):
    """Create an authenticated admin test client."""
    client.post('/auth/login', data={
        'username': admin_user['username'],
        'password': admin_user['password']
    }, follow_redirects=True)
    return client


# Test image fixture
@pytest.fixture(scope='session')
def test_image():
    """Create a simple test image for face detection tests."""
    import io
    try:
        import numpy as np
        import cv2
        
        # Create a simple 100x100 black image with a white rectangle (simulating a face region)
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        cv2.rectangle(img, (25, 25), (75, 75), (255, 255, 255), -1)
        
        # Encode as JPEG
        _, buffer = cv2.imencode('.jpg', img)
        return io.BytesIO(buffer.tobytes())
    except ImportError:
        # Return a minimal valid JPEG if OpenCV not available
        return io.BytesIO(b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.\' ",#\x1c\x1c(7),01444\x1f\'9telecast\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\xff\xc4\x00\xb5\x10\x00\x02\x01\x03\x03\x02\x04\x03\x05\x05\x04\x04\x00\x00\x01}\x01\x02\x03\x00\x04\x11\x05\x12!1A\x06\x13Qa\x07"q\x142\x81\x91\xa1\x08#B\xb1\xc1\x15R\xd1\xf0$3br\x82\t\n\x16\x17\x18\x19\x1a%&\'()*456789:CDEFGHIJSTUVWXYZcdefghijstuvwxyz\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xff\xd9')
