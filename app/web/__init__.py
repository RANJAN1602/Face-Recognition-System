"""Web package."""
from .routes import main_bp, auth_bp, reports_bp, surveillance_bp, api_bp
from .forms import (
    LoginForm, RegistrationForm, MissingPersonForm, MissingItemForm,
    SightingForm, SearchForm, FaceSearchForm, CameraForm, ProfileForm, ChangePasswordForm
)

__all__ = [
    'main_bp', 'auth_bp', 'reports_bp', 'surveillance_bp', 'api_bp',
    'LoginForm', 'RegistrationForm', 'MissingPersonForm', 'MissingItemForm',
    'SightingForm', 'SearchForm', 'FaceSearchForm', 'CameraForm', 'ProfileForm', 'ChangePasswordForm'
]
