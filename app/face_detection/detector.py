"""
Face Recognition Surveillance System - Face Detection Module
=============================================================
Implements face detection using OpenCV Haar Cascade and DNN-based methods.
"""

import cv2
import numpy as np
from pathlib import Path
from typing import List, Tuple, Optional, Union
from dataclasses import dataclass
import logging
logger = logging.getLogger(__name__)
import os


@dataclass
class DetectedFace:
    """Data class representing a detected face."""
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    confidence: float
    image: np.ndarray  # Cropped face image
    landmarks: Optional[dict] = None


class FaceDetector:
    """
    Face detection using multiple methods:
    - Haar Cascade (fast, less accurate)
    - DNN-based (OpenCV's deep learning face detector)
    - HOG-based (from dlib via face_recognition)
    """
    
    def __init__(self, method: str = 'dnn', min_confidence: float = 0.5):
        """
        Initialize the face detector.
        
        Args:
            method: Detection method ('haar', 'dnn', 'hog')
            min_confidence: Minimum confidence threshold for detection
        """
        self.method = method.lower()
        self.min_confidence = min_confidence
        self._detector = None
        self._initialize_detector()
    
    def _initialize_detector(self):
        """Initialize the selected face detector."""
        if self.method == 'haar':
            self._init_haar_cascade()
        elif self.method == 'dnn':
            self._init_dnn_detector()
        elif self.method == 'hog':
            self._init_hog_detector()
        else:
            logger.warning(f"Unknown method '{self.method}', defaulting to 'dnn'")
            self.method = 'dnn'
            self._init_dnn_detector()
    
    def _init_haar_cascade(self):
        """Initialize Haar Cascade classifier."""
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self._detector = cv2.CascadeClassifier(cascade_path)
        
        if self._detector.empty():
            raise RuntimeError("Failed to load Haar Cascade classifier")
        
        logger.info("Haar Cascade face detector initialized")
    
    def _init_dnn_detector(self):
        """Initialize DNN-based face detector."""
        # Use OpenCV's built-in DNN face detector
        # Download model files if not present
        model_dir = Path(__file__).parent / 'models'
        model_dir.mkdir(exist_ok=True)
        
        prototxt_path = model_dir / 'deploy.prototxt'
        model_path = model_dir / 'res10_300x300_ssd_iter_140000.caffemodel'
        
        # Create prototxt file if it doesn't exist
        if not prototxt_path.exists():
            self._create_prototxt(prototxt_path)
        
        # Check if model exists, if not use Haar as fallback
        if not model_path.exists():
            logger.warning("DNN model not found, using Haar Cascade as fallback")
            logger.info(f"To use DNN detector, download the model from:")
            logger.info("https://github.com/opencv/opencv/blob/master/samples/dnn/face_detector/")
            self.method = 'haar'
            self._init_haar_cascade()
            return
        
        self._detector = cv2.dnn.readNetFromCaffe(str(prototxt_path), str(model_path))
        logger.info("DNN face detector initialized")
    
    def _create_prototxt(self, path: Path):
        """Create the deploy.prototxt file for the face detector."""
        prototxt_content = '''name: "ResNet-10"
input: "data"
input_shape {
  dim: 1
  dim: 3
  dim: 300
  dim: 300
}

layer {
  name: "conv1"
  type: "Convolution"
  bottom: "data"
  top: "conv1"
  convolution_param {
    num_output: 32
    kernel_size: 3
    stride: 2
    pad: 1
  }
}
'''
        # Note: This is a simplified prototxt. For full functionality,
        # download the complete model files from OpenCV repository.
        path.write_text(prototxt_content)
    
    def _init_hog_detector(self):
        """Initialize HOG-based detector using face_recognition library."""
        try:
            import face_recognition
            self._detector = face_recognition
            logger.info("HOG face detector initialized (via face_recognition)")
        except ImportError:
            logger.warning("face_recognition not installed, falling back to Haar Cascade")
            self.method = 'haar'
            self._init_haar_cascade()
    
    def detect_faces(self, image: np.ndarray) -> List[DetectedFace]:
        """
        Detect faces in an image.
        
        Args:
            image: Input image (BGR format from OpenCV)
        
        Returns:
            List of DetectedFace objects
        """
        if image is None or image.size == 0:
            logger.error("Invalid input image")
            return []
        
        if self.method == 'haar':
            return self._detect_haar(image)
        elif self.method == 'dnn':
            return self._detect_dnn(image)
        elif self.method == 'hog':
            return self._detect_hog(image)
        
        return []
    
    def _detect_haar(self, image: np.ndarray) -> List[DetectedFace]:
        """Detect faces using Haar Cascade."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        
        faces = self._detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30),
            flags=cv2.CASCADE_SCALE_IMAGE
        )
        
        detected_faces = []
        for (x, y, w, h) in faces:
            face_img = image[y:y+h, x:x+w].copy()
            detected_faces.append(DetectedFace(
                bbox=(x, y, w, h),
                confidence=1.0,  # Haar doesn't provide confidence
                image=face_img
            ))
        
        logger.debug(f"Haar detector found {len(detected_faces)} face(s)")
        return detected_faces
    
    def _detect_dnn(self, image: np.ndarray) -> List[DetectedFace]:
        """Detect faces using DNN detector."""
        h, w = image.shape[:2]
        
        # Prepare the image for the network
        blob = cv2.dnn.blobFromImage(
            cv2.resize(image, (300, 300)),
            1.0,
            (300, 300),
            (104.0, 177.0, 123.0)
        )
        
        self._detector.setInput(blob)
        detections = self._detector.forward()
        
        detected_faces = []
        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            
            if confidence > self.min_confidence:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                x1, y1, x2, y2 = box.astype(int)
                
                # Ensure coordinates are within image bounds
                x1 = max(0, x1)
                y1 = max(0, y1)
                x2 = min(w, x2)
                y2 = min(h, y2)
                
                face_width = x2 - x1
                face_height = y2 - y1
                
                if face_width > 0 and face_height > 0:
                    face_img = image[y1:y2, x1:x2].copy()
                    detected_faces.append(DetectedFace(
                        bbox=(x1, y1, face_width, face_height),
                        confidence=float(confidence),
                        image=face_img
                    ))
        
        logger.debug(f"DNN detector found {len(detected_faces)} face(s)")
        return detected_faces
    
    def _detect_hog(self, image: np.ndarray) -> List[DetectedFace]:
        """Detect faces using HOG detector from face_recognition."""
        import face_recognition
        
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Detect face locations
        face_locations = face_recognition.face_locations(rgb_image, model='hog')
        
        detected_faces = []
        for (top, right, bottom, left) in face_locations:
            face_width = right - left
            face_height = bottom - top
            face_img = image[top:bottom, left:right].copy()
            
            detected_faces.append(DetectedFace(
                bbox=(left, top, face_width, face_height),
                confidence=1.0,  # HOG doesn't provide confidence
                image=face_img
            ))
        
        logger.debug(f"HOG detector found {len(detected_faces)} face(s)")
        return detected_faces
    
    def detect_faces_from_file(self, image_path: str) -> List[DetectedFace]:
        """
        Detect faces from an image file.
        
        Args:
            image_path: Path to the image file
        
        Returns:
            List of DetectedFace objects
        """
        if not os.path.exists(image_path):
            logger.error(f"Image file not found: {image_path}")
            return []
        
        image = cv2.imread(image_path)
        if image is None:
            logger.error(f"Failed to load image: {image_path}")
            return []
        
        return self.detect_faces(image)
    
    def draw_detections(self, image: np.ndarray, faces: List[DetectedFace], 
                       color: Tuple[int, int, int] = (0, 255, 0),
                       thickness: int = 2) -> np.ndarray:
        """
        Draw bounding boxes around detected faces.
        
        Args:
            image: Input image
            faces: List of detected faces
            color: Box color (BGR)
            thickness: Line thickness
        
        Returns:
            Image with drawn bounding boxes
        """
        output = image.copy()
        
        for face in faces:
            x, y, w, h = face.bbox
            cv2.rectangle(output, (x, y), (x + w, y + h), color, thickness)
            
            # Draw confidence score
            label = f"{face.confidence:.2f}"
            cv2.putText(
                output, label,
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, color, 2
            )
        
        return output


class MultiScaleFaceDetector:
    """
    Enhanced face detector that uses multiple scales and methods
    for more robust detection.
    """
    
    def __init__(self, methods: List[str] = None, min_confidence: float = 0.5):
        """
        Initialize multi-scale face detector.
        
        Args:
            methods: List of detection methods to use
            min_confidence: Minimum confidence threshold
        """
        self.methods = methods or ['haar', 'dnn']
        self.min_confidence = min_confidence
        self.detectors = []
        
        for method in self.methods:
            try:
                detector = FaceDetector(method=method, min_confidence=min_confidence)
                self.detectors.append(detector)
            except Exception as e:
                logger.warning(f"Failed to initialize {method} detector: {e}")
    
    def detect_faces(self, image: np.ndarray) -> List[DetectedFace]:
        """
        Detect faces using multiple methods and merge results.
        
        Args:
            image: Input image
        
        Returns:
            List of unique detected faces
        """
        all_faces = []
        
        for detector in self.detectors:
            faces = detector.detect_faces(image)
            all_faces.extend(faces)
        
        # Remove duplicates using Non-Maximum Suppression
        if len(all_faces) > 1:
            all_faces = self._non_max_suppression(all_faces)
        
        return all_faces
    
    def _non_max_suppression(self, faces: List[DetectedFace], 
                            overlap_threshold: float = 0.3) -> List[DetectedFace]:
        """
        Apply Non-Maximum Suppression to remove duplicate detections.
        
        Args:
            faces: List of detected faces
            overlap_threshold: IoU threshold for suppression
        
        Returns:
            Filtered list of faces
        """
        if len(faces) == 0:
            return []
        
        # Convert to numpy array
        boxes = np.array([
            [f.bbox[0], f.bbox[1], f.bbox[0] + f.bbox[2], f.bbox[1] + f.bbox[3]]
            for f in faces
        ])
        scores = np.array([f.confidence for f in faces])
        
        # Get indices of boxes sorted by score
        indices = np.argsort(scores)[::-1]
        
        keep = []
        while len(indices) > 0:
            current = indices[0]
            keep.append(current)
            
            if len(indices) == 1:
                break
            
            # Calculate IoU with remaining boxes
            current_box = boxes[current]
            remaining_boxes = boxes[indices[1:]]
            
            ious = self._calculate_iou(current_box, remaining_boxes)
            
            # Keep boxes with IoU less than threshold
            mask = ious < overlap_threshold
            indices = indices[1:][mask]
        
        return [faces[i] for i in keep]
    
    def _calculate_iou(self, box: np.ndarray, boxes: np.ndarray) -> np.ndarray:
        """Calculate Intersection over Union."""
        x1 = np.maximum(box[0], boxes[:, 0])
        y1 = np.maximum(box[1], boxes[:, 1])
        x2 = np.minimum(box[2], boxes[:, 2])
        y2 = np.minimum(box[3], boxes[:, 3])
        
        intersection = np.maximum(0, x2 - x1) * np.maximum(0, y2 - y1)
        
        box_area = (box[2] - box[0]) * (box[3] - box[1])
        boxes_area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
        
        union = box_area + boxes_area - intersection
        
        return intersection / (union + 1e-6)
