"""Face recognition package."""
from .recognizer import (
    FaceRecognizer,
    DeepFaceRecognizer,
    FaceEncodingManager,
    RecognitionResult,
    FACE_RECOGNITION_AVAILABLE,
    DEEPFACE_AVAILABLE
)

__all__ = [
    'FaceRecognizer',
    'DeepFaceRecognizer',
    'FaceEncodingManager',
    'RecognitionResult',
    'FACE_RECOGNITION_AVAILABLE',
    'DEEPFACE_AVAILABLE'
]
