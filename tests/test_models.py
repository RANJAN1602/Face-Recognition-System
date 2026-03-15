"""
Unit tests for database models.
"""

import pytest
from datetime import datetime
from werkzeug.security import check_password_hash


class TestUserModel:
    """Tests for User model."""
    
    def test_create_user(self, app, init_database):
        """Test creating a new user."""
        from app.models.models import User
        from werkzeug.security import generate_password_hash
        
        with app.app_context():
            user = User(
                username='newuser',
                email='newuser@example.com',
                password_hash=generate_password_hash('password123'),
                role='viewer'
            )
            init_database.session.add(user)
            init_database.session.commit()
            
            assert user.id is not None
            assert user.username == 'newuser'
            assert user.email == 'newuser@example.com'
            assert user.role == 'viewer'
            assert user.is_active is True
    
    def test_user_password_hashing(self, app, init_database):
        """Test that passwords are properly hashed."""
        from app.models.models import User
        from werkzeug.security import generate_password_hash
        
        with app.app_context():
            password = 'securepassword123'
            user = User(
                username='hashtest',
                email='hash@example.com',
                password_hash=generate_password_hash(password)
            )
            init_database.session.add(user)
            init_database.session.commit()
            
            # Password should be hashed, not plain text
            assert user.password_hash != password
            assert check_password_hash(user.password_hash, password)
    
    def test_user_unique_username(self, app, init_database, sample_user):
        """Test that usernames must be unique."""
        from app.models.models import User
        from werkzeug.security import generate_password_hash
        from sqlalchemy.exc import IntegrityError
        
        with app.app_context():
            duplicate_user = User(
                username=sample_user['username'],  # Same username
                email='different@example.com',
                password_hash=generate_password_hash('password')
            )
            init_database.session.add(duplicate_user)
            
            with pytest.raises(IntegrityError):
                init_database.session.commit()
    
    def test_user_unique_email(self, app, init_database, sample_user):
        """Test that emails must be unique."""
        from app.models.models import User
        from werkzeug.security import generate_password_hash
        from sqlalchemy.exc import IntegrityError
        
        with app.app_context():
            duplicate_user = User(
                username='differentuser',
                email=sample_user['email'],  # Same email
                password_hash=generate_password_hash('password')
            )
            init_database.session.add(duplicate_user)
            
            with pytest.raises(IntegrityError):
                init_database.session.commit()


class TestMissingPersonModel:
    """Tests for MissingPerson model."""
    
    def test_create_missing_person(self, app, init_database, sample_user):
        """Test creating a missing person report."""
        from app.models.models import MissingPerson
        
        with app.app_context():
            person = MissingPerson(
                name='Jane Doe',
                age=28,
                gender='Female',
                description='Long brown hair, blue eyes',
                last_seen_location='Central Park',
                last_seen_date=datetime.now(),
                contact_info='555-1234',
                status='active',
                reported_by=sample_user['id']
            )
            init_database.session.add(person)
            init_database.session.commit()
            
            assert person.id is not None
            assert person.name == 'Jane Doe'
            assert person.status == 'active'
    
    def test_missing_person_status_update(self, app, init_database, sample_missing_person):
        """Test updating missing person status."""
        from app.models.models import MissingPerson
        
        with app.app_context():
            person = MissingPerson.query.get(sample_missing_person['id'])
            assert person.status == 'active'
            
            person.status = 'found'
            init_database.session.commit()
            
            updated_person = MissingPerson.query.get(sample_missing_person['id'])
            assert updated_person.status == 'found'
    
    def test_missing_person_to_dict(self, app, init_database, sample_missing_person):
        """Test MissingPerson to_dict method."""
        from app.models.models import MissingPerson
        
        with app.app_context():
            person = MissingPerson.query.get(sample_missing_person['id'])
            data = person.to_dict()
            
            assert 'id' in data
            assert 'name' in data
            assert 'status' in data
            assert data['name'] == sample_missing_person['name']


class TestCameraModel:
    """Tests for Camera model."""
    
    def test_create_camera(self, app, init_database):
        """Test creating a camera."""
        from app.models.models import Camera
        
        with app.app_context():
            camera = Camera(
                name='Main Entrance',
                location='Building A',
                stream_url='rtsp://192.168.1.100:554/stream1',
                is_active=True
            )
            init_database.session.add(camera)
            init_database.session.commit()
            
            assert camera.id is not None
            assert camera.name == 'Main Entrance'
            assert camera.is_active is True
    
    def test_camera_toggle_active(self, app, init_database, sample_camera):
        """Test toggling camera active status."""
        from app.models.models import Camera
        
        with app.app_context():
            camera = Camera.query.get(sample_camera['id'])
            assert camera.is_active is True
            
            camera.is_active = False
            init_database.session.commit()
            
            updated_camera = Camera.query.get(sample_camera['id'])
            assert updated_camera.is_active is False


class TestAlertModel:
    """Tests for Alert model."""
    
    def test_create_alert(self, app, init_database, sample_missing_person, sample_camera):
        """Test creating an alert."""
        from app.models.models import Alert
        
        with app.app_context():
            alert = Alert(
                alert_type='face_match',
                message='Potential match found',
                priority='high',
                person_id=sample_missing_person['id'],
                camera_id=sample_camera['id'],
                confidence_score=0.95
            )
            init_database.session.add(alert)
            init_database.session.commit()
            
            assert alert.id is not None
            assert alert.alert_type == 'face_match'
            assert alert.is_read is False
            assert alert.confidence_score == 0.95
    
    def test_alert_mark_as_read(self, app, init_database, sample_missing_person, sample_camera):
        """Test marking alert as read."""
        from app.models.models import Alert
        
        with app.app_context():
            alert = Alert(
                alert_type='face_match',
                message='Match found',
                priority='high',
                person_id=sample_missing_person['id'],
                camera_id=sample_camera['id']
            )
            init_database.session.add(alert)
            init_database.session.commit()
            
            assert alert.is_read is False
            
            alert.is_read = True
            init_database.session.commit()
            
            updated_alert = Alert.query.get(alert.id)
            assert updated_alert.is_read is True
