"""
Face Recognition Surveillance System - Web Forms
==================================================
Flask-WTF forms for the web interface.
"""

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import (
    StringField, PasswordField, TextAreaField, SelectField,
    IntegerField, FloatField, DateField, DateTimeField,
    BooleanField, SubmitField, EmailField
)
from wtforms.validators import (
    DataRequired, Email, Length, EqualTo, Optional,
    NumberRange, ValidationError
)


class LoginForm(FlaskForm):
    """User login form."""
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=80)
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6)
    ])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Log In')


class RegistrationForm(FlaskForm):
    """User registration form."""
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=80)
    ])
    email = EmailField('Email', validators=[
        DataRequired(),
        Email()
    ])
    first_name = StringField('First Name', validators=[
        Optional(),
        Length(max=50)
    ])
    last_name = StringField('Last Name', validators=[
        Optional(),
        Length(max=50)
    ])
    phone = StringField('Phone Number', validators=[
        Optional(),
        Length(max=20)
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6)
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match')
    ])
    submit = SubmitField('Register')


class MissingPersonForm(FlaskForm):
    """Form for reporting a missing person."""
    # Personal Information
    name = StringField('Full Name', validators=[
        DataRequired(),
        Length(min=2, max=100)
    ])
    age = IntegerField('Age', validators=[
        Optional(),
        NumberRange(min=0, max=150)
    ])
    gender = SelectField('Gender', choices=[
        ('', 'Select Gender'),
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('unknown', 'Unknown')
    ], validators=[Optional()])
    
    height = StringField('Height (e.g., 5\'8" or 173cm)', validators=[
        Optional(),
        Length(max=20)
    ])
    weight = StringField('Weight (e.g., 70kg or 155lbs)', validators=[
        Optional(),
        Length(max=20)
    ])
    hair_color = StringField('Hair Color', validators=[
        Optional(),
        Length(max=30)
    ])
    eye_color = StringField('Eye Color', validators=[
        Optional(),
        Length(max=30)
    ])
    distinguishing_features = TextAreaField('Distinguishing Features', validators=[
        Optional(),
        Length(max=1000)
    ])
    
    # Last Seen Information
    last_seen_location = StringField('Last Seen Location', validators=[
        Optional(),
        Length(max=255)
    ])
    last_seen_date = DateField('Last Seen Date', validators=[Optional()])
    last_seen_wearing = TextAreaField('Last Seen Wearing', validators=[
        Optional(),
        Length(max=500)
    ])
    
    # Additional Details
    description = TextAreaField('Additional Description', validators=[
        Optional(),
        Length(max=2000)
    ])
    medical_conditions = TextAreaField('Medical Conditions', validators=[
        Optional(),
        Length(max=1000)
    ])
    
    # Photo Upload
    photo = FileField('Photo', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    
    # Reporter Information
    reporter_relationship = SelectField('Your Relationship', choices=[
        ('', 'Select Relationship'),
        ('parent', 'Parent'),
        ('sibling', 'Sibling'),
        ('spouse', 'Spouse'),
        ('child', 'Child'),
        ('relative', 'Other Relative'),
        ('friend', 'Friend'),
        ('colleague', 'Colleague'),
        ('other', 'Other')
    ], validators=[Optional()])
    
    # Emergency Contact
    emergency_contact_name = StringField('Emergency Contact Name', validators=[
        Optional(),
        Length(max=100)
    ])
    emergency_contact_phone = StringField('Emergency Contact Phone', validators=[
        Optional(),
        Length(max=20)
    ])
    emergency_contact_email = EmailField('Emergency Contact Email', validators=[
        Optional(),
        Email()
    ])
    
    submit = SubmitField('Submit Report')


class MissingItemForm(FlaskForm):
    """Form for reporting a missing item."""
    name = StringField('Item Name', validators=[
        DataRequired(),
        Length(min=2, max=100)
    ])
    category = SelectField('Category', choices=[
        ('', 'Select Category'),
        ('electronics', 'Electronics'),
        ('jewelry', 'Jewelry'),
        ('documents', 'Documents'),
        ('vehicle', 'Vehicle'),
        ('pet', 'Pet'),
        ('other', 'Other')
    ], validators=[Optional()])
    
    brand = StringField('Brand', validators=[
        Optional(),
        Length(max=50)
    ])
    model = StringField('Model', validators=[
        Optional(),
        Length(max=50)
    ])
    color = StringField('Color', validators=[
        Optional(),
        Length(max=30)
    ])
    serial_number = StringField('Serial Number', validators=[
        Optional(),
        Length(max=100)
    ])
    description = TextAreaField('Description', validators=[
        Optional(),
        Length(max=2000)
    ])
    estimated_value = FloatField('Estimated Value ($)', validators=[
        Optional(),
        NumberRange(min=0)
    ])
    
    last_seen_location = StringField('Last Seen Location', validators=[
        Optional(),
        Length(max=255)
    ])
    last_seen_date = DateField('Last Seen Date', validators=[Optional()])
    
    photo = FileField('Photo', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    
    submit = SubmitField('Submit Report')


class SightingForm(FlaskForm):
    """Form for reporting a sighting."""
    location = StringField('Location', validators=[
        DataRequired(),
        Length(max=255)
    ])
    sighting_time = DateTimeField('Date & Time of Sighting', validators=[
        DataRequired()
    ])
    description = TextAreaField('Description', validators=[
        Optional(),
        Length(max=1000)
    ])
    photo = FileField('Photo (if available)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    
    submit = SubmitField('Report Sighting')


class SearchForm(FlaskForm):
    """Form for searching missing persons/items."""
    query = StringField('Search', validators=[
        Optional(),
        Length(max=100)
    ])
    status = SelectField('Status', choices=[
        ('all', 'All'),
        ('missing', 'Missing'),
        ('found', 'Found'),
        ('closed', 'Closed')
    ])
    date_from = DateField('From Date', validators=[Optional()])
    date_to = DateField('To Date', validators=[Optional()])
    
    submit = SubmitField('Search')


class FaceSearchForm(FlaskForm):
    """Form for searching by face image."""
    photo = FileField('Upload Photo', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    tolerance = FloatField('Match Tolerance', validators=[
        Optional(),
        NumberRange(min=0.1, max=1.0)
    ], default=0.6)
    
    submit = SubmitField('Search')


class CameraForm(FlaskForm):
    """Form for adding/editing cameras."""
    name = StringField('Camera Name', validators=[
        DataRequired(),
        Length(max=100)
    ])
    location = StringField('Location', validators=[
        Optional(),
        Length(max=255)
    ])
    camera_type = SelectField('Camera Type', choices=[
        ('webcam', 'Webcam'),
        ('ip_camera', 'IP Camera'),
        ('rtsp', 'RTSP Stream')
    ])
    stream_url = StringField('Stream URL', validators=[
        Optional(),
        Length(max=255)
    ])
    resolution = SelectField('Resolution', choices=[
        ('640x480', '640x480'),
        ('1280x720', '1280x720 (HD)'),
        ('1920x1080', '1920x1080 (Full HD)')
    ])
    
    submit = SubmitField('Save Camera')


class ProfileForm(FlaskForm):
    """Form for editing user profile."""
    email = EmailField('Email', validators=[
        DataRequired(),
        Email()
    ])
    first_name = StringField('First Name', validators=[
        Optional(),
        Length(max=50)
    ])
    last_name = StringField('Last Name', validators=[
        Optional(),
        Length(max=50)
    ])
    phone = StringField('Phone Number', validators=[
        Optional(),
        Length(max=20)
    ])
    
    submit = SubmitField('Update Profile')


class ChangePasswordForm(FlaskForm):
    """Form for changing password."""
    current_password = PasswordField('Current Password', validators=[
        DataRequired()
    ])
    new_password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=6)
    ])
    confirm_password = PasswordField('Confirm New Password', validators=[
        DataRequired(),
        EqualTo('new_password', message='Passwords must match')
    ])
    
    submit = SubmitField('Change Password')
