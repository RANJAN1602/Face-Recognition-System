"""
Face Recognition Surveillance System - Database Models
=======================================================
SQLAlchemy models for the surveillance system.
"""

from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import json

# Import db from parent package
from .. import db


class User(UserMixin, db.Model):
    """User model for authentication and authorization."""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    first_name = db.Column(db.String(50))
    last_name = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    role = db.Column(db.String(20), default='user')  # user, admin, authority
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reports = db.relationship('MissingPerson', backref='reporter', lazy='dynamic')
    alerts_received = db.relationship('Alert', backref='recipient', lazy='dynamic')
    
    def set_password(self, password):
        """Hash and set password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if password is correct."""
        return check_password_hash(self.password_hash, password)
    
    @property
    def full_name(self):
        """Return user's full name."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
    
    def __repr__(self):
        return f'<User {self.username}>'


class MissingPerson(db.Model):
    """Model for missing person reports."""
    
    __tablename__ = 'missing_persons'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Personal Information
    name = db.Column(db.String(100), nullable=False, index=True)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    height = db.Column(db.String(20))  # e.g., "5'8"
    weight = db.Column(db.String(20))  # e.g., "70 kg"
    hair_color = db.Column(db.String(30))
    eye_color = db.Column(db.String(30))
    distinguishing_features = db.Column(db.Text)
    
    # Contact Information
    last_seen_location = db.Column(db.String(255))
    last_seen_date = db.Column(db.DateTime)
    last_seen_wearing = db.Column(db.Text)
    
    # Additional Details
    description = db.Column(db.Text)
    medical_conditions = db.Column(db.Text)
    
    # Image and Face Encoding
    photo_path = db.Column(db.String(255))
    face_encoding = db.Column(db.Text)  # JSON encoded face encoding
    
    # Status
    status = db.Column(db.String(20), default='missing', index=True)
    # missing, found, closed
    
    # Reporter Information
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reporter_relationship = db.Column(db.String(50))  # parent, sibling, friend, etc.
    
    # Contact for Updates
    emergency_contact_name = db.Column(db.String(100))
    emergency_contact_phone = db.Column(db.String(20))
    emergency_contact_email = db.Column(db.String(120))
    
    # Timestamps
    reported_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    found_at = db.Column(db.DateTime)
    
    # Relationships
    sightings = db.relationship('Sighting', backref='missing_person', lazy='dynamic')
    alerts = db.relationship('Alert', backref='missing_person', lazy='dynamic')
    
    def set_face_encoding(self, encoding):
        """Store face encoding as JSON string."""
        if encoding is not None:
            self.face_encoding = json.dumps(encoding.tolist() if hasattr(encoding, 'tolist') else list(encoding))
    
    def get_face_encoding(self):
        """Retrieve face encoding from JSON string."""
        if self.face_encoding:
            import numpy as np
            return np.array(json.loads(self.face_encoding))
        return None
    
    def mark_as_found(self):
        """Mark the person as found."""
        self.status = 'found'
        self.found_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<MissingPerson {self.name}>'


class MissingItem(db.Model):
    """Model for missing item reports."""
    
    __tablename__ = 'missing_items'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Item Information
    name = db.Column(db.String(100), nullable=False, index=True)
    category = db.Column(db.String(50))  # electronics, jewelry, documents, etc.
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    color = db.Column(db.String(30))
    serial_number = db.Column(db.String(100))
    description = db.Column(db.Text)
    estimated_value = db.Column(db.Float)
    
    # Location Details
    last_seen_location = db.Column(db.String(255))
    last_seen_date = db.Column(db.DateTime)
    
    # Images
    photo_path = db.Column(db.String(255))
    additional_photos = db.Column(db.Text)  # JSON array of photo paths
    
    # Status
    status = db.Column(db.String(20), default='missing', index=True)
    
    # Reporter Information
    reporter_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Timestamps
    reported_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    found_at = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<MissingItem {self.name}>'


class Sighting(db.Model):
    """Model for recording sightings of missing persons."""
    
    __tablename__ = 'sightings'
    
    id = db.Column(db.Integer, primary_key=True)
    missing_person_id = db.Column(db.Integer, db.ForeignKey('missing_persons.id'), nullable=False)
    
    # Sighting Details
    location = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    sighting_time = db.Column(db.DateTime, nullable=False)
    
    # Detection Details
    detection_source = db.Column(db.String(50))  # camera, manual, surveillance
    camera_id = db.Column(db.String(50))
    confidence_score = db.Column(db.Float)
    
    # Captured Image
    captured_image_path = db.Column(db.String(255))
    
    # Additional Info
    description = db.Column(db.Text)
    verified = db.Column(db.Boolean, default=False)
    verified_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Sighting {self.id} for Person {self.missing_person_id}>'


class Alert(db.Model):
    """Model for alert notifications."""
    
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Alert Type
    alert_type = db.Column(db.String(50), nullable=False)
    # match_found, new_sighting, status_update
    
    # Related Records
    missing_person_id = db.Column(db.Integer, db.ForeignKey('missing_persons.id'))
    sighting_id = db.Column(db.Integer, db.ForeignKey('sightings.id'))
    
    # Recipient
    recipient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Alert Content
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    
    # Delivery Status
    email_sent = db.Column(db.Boolean, default=False)
    sms_sent = db.Column(db.Boolean, default=False)
    read = db.Column(db.Boolean, default=False, index=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    sent_at = db.Column(db.DateTime)
    read_at = db.Column(db.DateTime)
    
    # Relationship to sighting
    sighting = db.relationship('Sighting', backref='alerts')
    
    def mark_as_read(self):
        """Mark alert as read."""
        self.read = True
        self.read_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Alert {self.id}: {self.alert_type}>'


class Camera(db.Model):
    """Model for surveillance cameras."""
    
    __tablename__ = 'cameras'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(255))
    camera_type = db.Column(db.String(50))  # webcam, ip_camera, rtsp
    stream_url = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True)
    
    # Settings
    frame_rate = db.Column(db.Integer, default=30)
    resolution = db.Column(db.String(20))  # e.g., "1920x1080"
    
    # Status
    last_active = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='offline')  # online, offline, error
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Camera {self.name}>'


class ActivityLog(db.Model):
    """Model for logging system activities."""
    
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50))  # user, missing_person, sighting, etc.
    entity_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Relationship
    user = db.relationship('User', backref='activity_logs')
    
    def __repr__(self):
        return f'<ActivityLog {self.action}>'
