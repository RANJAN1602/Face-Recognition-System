"""
Face Recognition Surveillance System - Face Recognition Module
===============================================================
Implements face recognition using face_recognition library and DeepFace.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from pathlib import Path
import logging
logger = logging.getLogger(__name__)
import json
import os

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    logger.warning("face_recognition library not available")

# DeepFace has compatibility issues with Python 3.13
# Disable it for now
DEEPFACE_AVAILABLE = False
# try:
#     from deepface import DeepFace
#     DEEPFACE_AVAILABLE = True
# except ImportError:
#     DEEPFACE_AVAILABLE = False
#     logger.warning("DeepFace library not available")


@dataclass
class RecognitionResult:
    """Data class for face recognition results."""
    matched: bool
    person_id: Optional[int]
    person_name: Optional[str]
    confidence: float
    distance: float
    encoding: Optional[np.ndarray] = None


class FaceRecognizer:
    """
    Face recognition system using face_recognition library.
    Supports encoding generation and face comparison.
    """
    
    def __init__(self, tolerance: float = 0.6, model: str = 'hog'):
        """
        Initialize the face recognizer.
        
        Args:
            tolerance: Distance threshold for face matching (lower = stricter)
            model: Face detection model ('hog' or 'cnn')
        """
        if not FACE_RECOGNITION_AVAILABLE:
            raise RuntimeError("face_recognition library is not installed")
        
        self.tolerance = tolerance
        self.model = model
        self.known_encodings: Dict[int, np.ndarray] = {}
        self.known_names: Dict[int, str] = {}
        
        logger.info(f"Face recognizer initialized with tolerance={tolerance}, model={model}")
    
    def get_face_encoding(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Generate face encoding from an image.
        
        Args:
            image: Input image (BGR format)
        
        Returns:
            128-dimensional face encoding or None if no face found
        """
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Find face locations
        face_locations = face_recognition.face_locations(rgb_image, model=self.model)
        
        if not face_locations:
            logger.debug("No face found in image")
            return None
        
        # Get face encodings
        encodings = face_recognition.face_encodings(rgb_image, face_locations)
        
        if not encodings:
            logger.debug("Could not generate encoding for detected face")
            return None
        
        # Return the first encoding (primary face)
        return encodings[0]
    
    def get_face_encoding_from_file(self, image_path: str) -> Optional[np.ndarray]:
        """
        Generate face encoding from an image file.
        
        Args:
            image_path: Path to the image file
        
        Returns:
            Face encoding or None
        """
        if not os.path.exists(image_path):
            logger.error(f"Image file not found: {image_path}")
            return None
        
        image = cv2.imread(image_path)
        if image is None:
            logger.error(f"Failed to load image: {image_path}")
            return None
        
        return self.get_face_encoding(image)
    
    def get_all_face_encodings(self, image: np.ndarray) -> List[Tuple[np.ndarray, Tuple[int, int, int, int]]]:
        """
        Get encodings for all faces in an image.
        
        Args:
            image: Input image (BGR format)
        
        Returns:
            List of (encoding, face_location) tuples
        """
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_image, model=self.model)
        
        if not face_locations:
            return []
        
        encodings = face_recognition.face_encodings(rgb_image, face_locations)
        
        return list(zip(encodings, face_locations))
    
    def register_face(self, person_id: int, name: str, encoding: np.ndarray):
        """
        Register a known face in the recognizer.
        
        Args:
            person_id: Unique identifier for the person
            name: Person's name
            encoding: Face encoding
        """
        self.known_encodings[person_id] = encoding
        self.known_names[person_id] = name
        logger.info(f"Registered face for person: {name} (ID: {person_id})")
    
    def load_known_faces(self, faces_data: List[Dict[str, Any]]):
        """
        Load known faces from a list of dictionaries.
        
        Args:
            faces_data: List of dicts with 'id', 'name', and 'encoding' keys
        """
        for face in faces_data:
            try:
                person_id = face['id']
                name = face['name']
                encoding = np.array(face['encoding'])
                self.register_face(person_id, name, encoding)
            except (KeyError, ValueError) as e:
                logger.error(f"Failed to load face data: {e}")
        
        logger.info(f"Loaded {len(self.known_encodings)} known faces")
    
    def recognize_face(self, encoding: np.ndarray) -> RecognitionResult:
        """
        Recognize a face by comparing with known encodings.
        
        Args:
            encoding: Face encoding to match
        
        Returns:
            RecognitionResult with match details
        """
        if not self.known_encodings:
            return RecognitionResult(
                matched=False,
                person_id=None,
                person_name=None,
                confidence=0.0,
                distance=float('inf'),
                encoding=encoding
            )
        
        # Get all known encodings
        known_ids = list(self.known_encodings.keys())
        known_encs = [self.known_encodings[pid] for pid in known_ids]
        
        # Calculate distances
        distances = face_recognition.face_distance(known_encs, encoding)
        
        # Find the best match
        min_distance_idx = np.argmin(distances)
        min_distance = distances[min_distance_idx]
        
        if min_distance <= self.tolerance:
            matched_id = known_ids[min_distance_idx]
            confidence = 1.0 - min_distance
            
            return RecognitionResult(
                matched=True,
                person_id=matched_id,
                person_name=self.known_names[matched_id],
                confidence=confidence,
                distance=float(min_distance),
                encoding=encoding
            )
        
        return RecognitionResult(
            matched=False,
            person_id=None,
            person_name=None,
            confidence=1.0 - min_distance,
            distance=float(min_distance),
            encoding=encoding
        )
    
    def recognize_faces_in_image(self, image: np.ndarray) -> List[Tuple[RecognitionResult, Tuple[int, int, int, int]]]:
        """
        Recognize all faces in an image.
        
        Args:
            image: Input image (BGR format)
        
        Returns:
            List of (RecognitionResult, face_location) tuples
        """
        face_data = self.get_all_face_encodings(image)
        
        results = []
        for encoding, location in face_data:
            result = self.recognize_face(encoding)
            results.append((result, location))
        
        return results
    
    def compare_faces(self, encoding1: np.ndarray, encoding2: np.ndarray) -> Tuple[bool, float]:
        """
        Compare two face encodings.
        
        Args:
            encoding1: First face encoding
            encoding2: Second face encoding
        
        Returns:
            Tuple of (is_match, distance)
        """
        distance = face_recognition.face_distance([encoding1], encoding2)[0]
        is_match = distance <= self.tolerance
        
        return is_match, float(distance)


class DeepFaceRecognizer:
    """
    Alternative face recognition using DeepFace library.
    Supports multiple models: VGG-Face, Facenet, OpenFace, DeepFace, DeepID, ArcFace, Dlib.
    """
    
    def __init__(self, model_name: str = 'VGG-Face', distance_metric: str = 'cosine'):
        """
        Initialize DeepFace recognizer.
        
        Args:
            model_name: Model to use for face recognition
            distance_metric: Distance metric ('cosine', 'euclidean', 'euclidean_l2')
        """
        if not DEEPFACE_AVAILABLE:
            raise RuntimeError("DeepFace library is not installed")
        
        self.model_name = model_name
        self.distance_metric = distance_metric
        
        logger.info(f"DeepFace recognizer initialized with model={model_name}")
    
    def get_face_embedding(self, image_path: str) -> Optional[np.ndarray]:
        """
        Get face embedding using DeepFace.
        
        Args:
            image_path: Path to the image
        
        Returns:
            Face embedding or None
        """
        try:
            embeddings = DeepFace.represent(
                img_path=image_path,
                model_name=self.model_name,
                enforce_detection=False
            )
            
            if embeddings:
                return np.array(embeddings[0]['embedding'])
            
        except Exception as e:
            logger.error(f"DeepFace embedding failed: {e}")
        
        return None
    
    def verify_faces(self, img1_path: str, img2_path: str) -> Dict[str, Any]:
        """
        Verify if two images contain the same person.
        
        Args:
            img1_path: Path to first image
            img2_path: Path to second image
        
        Returns:
            Verification result dictionary
        """
        try:
            result = DeepFace.verify(
                img1_path=img1_path,
                img2_path=img2_path,
                model_name=self.model_name,
                distance_metric=self.distance_metric,
                enforce_detection=False
            )
            
            return {
                'verified': result['verified'],
                'distance': result['distance'],
                'threshold': result['threshold'],
                'model': result['model'],
                'similarity': 1 - result['distance'] if result['distance'] <= 1 else 0
            }
            
        except Exception as e:
            logger.error(f"DeepFace verification failed: {e}")
            return {
                'verified': False,
                'distance': float('inf'),
                'error': str(e)
            }
    
    def find_faces(self, img_path: str, db_path: str) -> List[Dict[str, Any]]:
        """
        Find matching faces in a database directory.
        
        Args:
            img_path: Path to the query image
            db_path: Path to the face database directory
        
        Returns:
            List of matching faces with details
        """
        try:
            results = DeepFace.find(
                img_path=img_path,
                db_path=db_path,
                model_name=self.model_name,
                distance_metric=self.distance_metric,
                enforce_detection=False
            )
            
            matches = []
            for df in results:
                if not df.empty:
                    for _, row in df.iterrows():
                        matches.append({
                            'identity': row['identity'],
                            'distance': row[f'{self.model_name}_{self.distance_metric}'],
                            'similarity': 1 - row[f'{self.model_name}_{self.distance_metric}']
                        })
            
            return sorted(matches, key=lambda x: x['distance'])
            
        except Exception as e:
            logger.error(f"DeepFace find failed: {e}")
            return []


class FaceEncodingManager:
    """
    Manager for storing and retrieving face encodings.
    Provides caching and batch operations.
    """
    
    def __init__(self, cache_dir: str = None):
        """
        Initialize the encoding manager.
        
        Args:
            cache_dir: Directory for caching encodings
        """
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self._cache: Dict[str, np.ndarray] = {}
    
    def encode_and_cache(self, image_path: str, person_id: int, 
                        recognizer: FaceRecognizer) -> Optional[np.ndarray]:
        """
        Encode a face and cache the result.
        
        Args:
            image_path: Path to the image
            person_id: Person identifier
            recognizer: FaceRecognizer instance
        
        Returns:
            Face encoding or None
        """
        cache_key = f"{person_id}_{Path(image_path).stem}"
        
        # Check memory cache
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Check file cache
        if self.cache_dir:
            cache_file = self.cache_dir / f"{cache_key}.npy"
            if cache_file.exists():
                encoding = np.load(str(cache_file))
                self._cache[cache_key] = encoding
                return encoding
        
        # Generate new encoding
        encoding = recognizer.get_face_encoding_from_file(image_path)
        
        if encoding is not None:
            self._cache[cache_key] = encoding
            
            if self.cache_dir:
                cache_file = self.cache_dir / f"{cache_key}.npy"
                np.save(str(cache_file), encoding)
        
        return encoding
    
    def batch_encode(self, image_paths: List[Tuple[str, int]], 
                    recognizer: FaceRecognizer) -> Dict[int, np.ndarray]:
        """
        Batch encode multiple images.
        
        Args:
            image_paths: List of (image_path, person_id) tuples
            recognizer: FaceRecognizer instance
        
        Returns:
            Dictionary mapping person_id to encoding
        """
        results = {}
        
        for image_path, person_id in image_paths:
            encoding = self.encode_and_cache(image_path, person_id, recognizer)
            if encoding is not None:
                results[person_id] = encoding
        
        return results
    
    def encoding_to_json(self, encoding: np.ndarray) -> str:
        """Convert encoding to JSON string."""
        return json.dumps(encoding.tolist())
    
    def json_to_encoding(self, json_str: str) -> np.ndarray:
        """Convert JSON string to encoding."""
        return np.array(json.loads(json_str))
    
    def clear_cache(self):
        """Clear the memory cache."""
        self._cache.clear()
