"""
Face Recognition Surveillance System - Surveillance Module
============================================================
Real-time video surveillance and face matching.
"""

import cv2
import numpy as np
import threading
import queue
import time
from datetime import datetime
from typing import Callable, Optional, List, Dict, Any
from dataclasses import dataclass
import logging
logger = logging.getLogger(__name__)
import os

from ..face_detection import FaceDetector, DetectedFace
from ..face_recognition_module import FaceRecognizer, RecognitionResult


@dataclass
class SurveillanceFrame:
    """Data class for a processed surveillance frame."""
    frame: np.ndarray
    timestamp: datetime
    faces_detected: int
    matches: List[Dict[str, Any]]
    camera_id: str


class VideoCapture:
    """
    Thread-safe video capture wrapper.
    Supports webcams, IP cameras, and video files.
    """
    
    def __init__(self, source: Any = 0, name: str = "camera_0"):
        """
        Initialize video capture.
        
        Args:
            source: Camera index, RTSP URL, or video file path
            name: Camera identifier
        """
        self.source = source
        self.name = name
        self.cap = None
        self.is_running = False
        self.frame_queue = queue.Queue(maxsize=10)
        self._thread = None
        self._lock = threading.Lock()
    
    def start(self) -> bool:
        """
        Start video capture.
        
        Returns:
            True if started successfully
        """
        try:
            self.cap = cv2.VideoCapture(self.source)
            
            if not self.cap.isOpened():
                logger.error(f"Failed to open video source: {self.source}")
                return False
            
            # Set camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            self.is_running = True
            self._thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._thread.start()
            
            logger.info(f"Video capture started: {self.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start video capture: {e}")
            return False
    
    def stop(self):
        """Stop video capture."""
        self.is_running = False
        
        if self._thread:
            self._thread.join(timeout=2.0)
        
        if self.cap:
            self.cap.release()
        
        logger.info(f"Video capture stopped: {self.name}")
    
    def _capture_loop(self):
        """Internal capture loop running in a separate thread."""
        while self.is_running:
            with self._lock:
                if self.cap is None or not self.cap.isOpened():
                    break
                
                ret, frame = self.cap.read()
            
            if ret:
                # Clear old frames if queue is full
                if self.frame_queue.full():
                    try:
                        self.frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                
                self.frame_queue.put((frame, datetime.utcnow()))
            else:
                time.sleep(0.01)
    
    def get_frame(self) -> Optional[tuple]:
        """
        Get the latest frame.
        
        Returns:
            Tuple of (frame, timestamp) or None
        """
        try:
            return self.frame_queue.get(timeout=1.0)
        except queue.Empty:
            return None
    
    @property
    def is_opened(self) -> bool:
        """Check if capture is open."""
        return self.cap is not None and self.cap.isOpened()


class SurveillanceSystem:
    """
    Main surveillance system for real-time face detection and recognition.
    """
    
    def __init__(
        self,
        face_detector: FaceDetector,
        face_recognizer: FaceRecognizer,
        frame_skip: int = 5,
        on_match_callback: Optional[Callable] = None
    ):
        """
        Initialize surveillance system.
        
        Args:
            face_detector: FaceDetector instance
            face_recognizer: FaceRecognizer instance
            frame_skip: Process every Nth frame
            on_match_callback: Callback function when match is found
        """
        self.face_detector = face_detector
        self.face_recognizer = face_recognizer
        self.frame_skip = frame_skip
        self.on_match_callback = on_match_callback
        
        self.cameras: Dict[str, VideoCapture] = {}
        self.is_running = False
        self._processing_threads: List[threading.Thread] = []
        self.stats = {
            'frames_processed': 0,
            'faces_detected': 0,
            'matches_found': 0,
            'start_time': None
        }
    
    def add_camera(self, camera_id: str, source: Any) -> bool:
        """
        Add a camera to the surveillance system.
        
        Args:
            camera_id: Unique camera identifier
            source: Camera source (index, URL, or file path)
        
        Returns:
            True if camera added successfully
        """
        if camera_id in self.cameras:
            logger.warning(f"Camera {camera_id} already exists")
            return False
        
        camera = VideoCapture(source=source, name=camera_id)
        if camera.start():
            self.cameras[camera_id] = camera
            logger.info(f"Camera added: {camera_id}")
            return True
        
        return False
    
    def remove_camera(self, camera_id: str):
        """Remove a camera from the system."""
        if camera_id in self.cameras:
            self.cameras[camera_id].stop()
            del self.cameras[camera_id]
            logger.info(f"Camera removed: {camera_id}")
    
    def start(self):
        """Start the surveillance system."""
        if self.is_running:
            logger.warning("Surveillance system is already running")
            return
        
        self.is_running = True
        self.stats['start_time'] = datetime.utcnow()
        
        # Start processing thread for each camera
        for camera_id, camera in self.cameras.items():
            thread = threading.Thread(
                target=self._process_camera,
                args=(camera_id, camera),
                daemon=True
            )
            thread.start()
            self._processing_threads.append(thread)
        
        logger.info(f"Surveillance system started with {len(self.cameras)} camera(s)")
    
    def stop(self):
        """Stop the surveillance system."""
        self.is_running = False
        
        for camera in self.cameras.values():
            camera.stop()
        
        for thread in self._processing_threads:
            thread.join(timeout=2.0)
        
        self._processing_threads.clear()
        logger.info("Surveillance system stopped")
    
    def _process_camera(self, camera_id: str, camera: VideoCapture):
        """
        Process frames from a camera.
        
        Args:
            camera_id: Camera identifier
            camera: VideoCapture instance
        """
        frame_count = 0
        
        while self.is_running:
            frame_data = camera.get_frame()
            
            if frame_data is None:
                continue
            
            frame, timestamp = frame_data
            frame_count += 1
            
            # Skip frames for performance
            if frame_count % self.frame_skip != 0:
                continue
            
            # Process frame
            result = self._process_frame(frame, timestamp, camera_id)
            
            self.stats['frames_processed'] += 1
            self.stats['faces_detected'] += result.faces_detected
            self.stats['matches_found'] += len(result.matches)
            
            # Handle matches
            if result.matches and self.on_match_callback:
                self.on_match_callback(result)
    
    def _process_frame(
        self,
        frame: np.ndarray,
        timestamp: datetime,
        camera_id: str
    ) -> SurveillanceFrame:
        """
        Process a single frame for face detection and recognition.
        
        Args:
            frame: Input frame
            timestamp: Frame timestamp
            camera_id: Source camera ID
        
        Returns:
            SurveillanceFrame with detection results
        """
        matches = []
        
        # Detect faces
        detected_faces = self.face_detector.detect_faces(frame)
        
        for face in detected_faces:
            # Get face encoding
            x, y, w, h = face.bbox
            face_image = frame[y:y+h, x:x+w]
            
            # Resize for recognition
            face_resized = cv2.resize(face_image, (150, 150))
            
            # Create a temporary full image with the face for encoding
            temp_image = np.zeros((200, 200, 3), dtype=np.uint8)
            temp_image[25:175, 25:175] = face_resized
            
            encoding = self.face_recognizer.get_face_encoding(temp_image)
            
            if encoding is not None:
                result = self.face_recognizer.recognize_face(encoding)
                
                if result.matched:
                    matches.append({
                        'person_id': result.person_id,
                        'person_name': result.person_name,
                        'confidence': result.confidence,
                        'bbox': face.bbox,
                        'timestamp': timestamp,
                        'camera_id': camera_id
                    })
        
        return SurveillanceFrame(
            frame=frame,
            timestamp=timestamp,
            faces_detected=len(detected_faces),
            matches=matches,
            camera_id=camera_id
        )
    
    def process_single_image(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Process a single image for face matching.
        
        Args:
            image: Input image
        
        Returns:
            List of match results
        """
        result = self._process_frame(image, datetime.utcnow(), "single_image")
        return result.matches
    
    def get_stats(self) -> Dict[str, Any]:
        """Get surveillance statistics."""
        stats = self.stats.copy()
        
        if stats['start_time']:
            runtime = (datetime.utcnow() - stats['start_time']).total_seconds()
            stats['runtime_seconds'] = runtime
            stats['fps'] = stats['frames_processed'] / runtime if runtime > 0 else 0
        
        stats['active_cameras'] = len(self.cameras)
        
        return stats


class FrameProcessor:
    """
    Utility class for processing and annotating frames.
    """
    
    @staticmethod
    def annotate_frame(
        frame: np.ndarray,
        detections: List[DetectedFace],
        matches: List[Dict[str, Any]] = None
    ) -> np.ndarray:
        """
        Annotate frame with detection and recognition results.
        
        Args:
            frame: Input frame
            detections: List of detected faces
            matches: List of match results
        
        Returns:
            Annotated frame
        """
        output = frame.copy()
        match_dict = {}
        
        if matches:
            for match in matches:
                bbox = match['bbox']
                match_dict[bbox] = match
        
        for face in detections:
            x, y, w, h = face.bbox
            
            # Check if this face is a match
            if face.bbox in match_dict:
                match = match_dict[face.bbox]
                color = (0, 255, 0)  # Green for matches
                label = f"{match['person_name']} ({match['confidence']*100:.1f}%)"
            else:
                color = (0, 0, 255)  # Red for unknown
                label = "Unknown"
            
            # Draw bounding box
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 2)
            
            # Draw label background
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            cv2.rectangle(
                output,
                (x, y - label_size[1] - 10),
                (x + label_size[0] + 10, y),
                color,
                -1
            )
            
            # Draw label text
            cv2.putText(
                output, label,
                (x + 5, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, (255, 255, 255), 2
            )
        
        # Add timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(
            output, timestamp,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, (255, 255, 255), 2
        )
        
        return output
    
    @staticmethod
    def save_frame(frame: np.ndarray, output_dir: str, prefix: str = "capture") -> str:
        """
        Save a frame to disk.
        
        Args:
            frame: Frame to save
            output_dir: Output directory
            prefix: Filename prefix
        
        Returns:
            Path to saved file
        """
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{prefix}_{timestamp}.jpg"
        filepath = os.path.join(output_dir, filename)
        
        cv2.imwrite(filepath, frame)
        
        return filepath
