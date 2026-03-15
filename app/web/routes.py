"""
Face Recognition Surveillance System - Main Routes
====================================================
Flask routes for the web interface.
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app, Response
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import cv2
import numpy as np
import threading
import time

# Use ONNX Runtime for face recognition if available
ONNX_AVAILABLE = False
ort_session = None
try:
    import onnxruntime as ort
    ONNX_AVAILABLE = True
    print("✅ ONNX Runtime available for face recognition")
except ImportError:
    print("⚠️ ONNX Runtime not available")

from .. import db
from ..models import User, MissingPerson, MissingItem, Sighting, Alert, Camera, ActivityLog
from .forms import (
    LoginForm, RegistrationForm, MissingPersonForm, MissingItemForm,
    SightingForm, SearchForm, FaceSearchForm, CameraForm, ProfileForm, ChangePasswordForm
)
from ..face_detection import FaceDetector
from ..face_recognition_module import FaceRecognizer, FACE_RECOGNITION_AVAILABLE
from ..alerts import AlertManager, AlertData, NotificationService

main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')
reports_bp = Blueprint('reports', __name__, url_prefix='/reports')
surveillance_bp = Blueprint('surveillance', __name__, url_prefix='/surveillance')
api_bp = Blueprint('api', __name__, url_prefix='/api')

# Global camera streams dictionary
active_cameras = {}


def allowed_file(filename):
    """Check if file extension is allowed."""
    allowed = current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif'})
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def save_uploaded_file(file, subfolder='photos'):
    """Save uploaded file and return the path."""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        
        upload_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], subfolder)
        os.makedirs(upload_folder, exist_ok=True)
        
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        # Use forward slashes for URL paths (important for web)
        return f"uploads/{subfolder}/{filename}"
    return None


def log_activity(action, entity_type=None, entity_id=None, details=None):
    """Log user activity."""
    log = ActivityLog(
        user_id=current_user.id if current_user.is_authenticated else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:255] if request.user_agent else None
    )
    db.session.add(log)
    db.session.commit()


# ================== Main Routes ==================

@main_bp.route('/')
def index():
    """Home page."""
    stats = {
        'missing_persons': MissingPerson.query.filter_by(status='missing').count(),
        'found_persons': MissingPerson.query.filter_by(status='found').count(),
        'total_sightings': Sighting.query.count(),
        'recent_reports': MissingPerson.query.order_by(MissingPerson.reported_at.desc()).limit(5).all()
    }
    return render_template('index.html', stats=stats)


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard."""
    user_reports = MissingPerson.query.filter_by(reporter_id=current_user.id).all()
    user_alerts = Alert.query.filter_by(recipient_id=current_user.id).order_by(Alert.created_at.desc()).limit(10).all()
    unread_alerts = Alert.query.filter_by(recipient_id=current_user.id, read=False).count()
    
    return render_template('dashboard.html',
                         reports=user_reports,
                         alerts=user_alerts,
                         unread_alerts=unread_alerts)


@main_bp.route('/search', methods=['GET', 'POST'])
def search():
    """Search page."""
    form = SearchForm()
    results = []
    
    if form.validate_on_submit():
        query = MissingPerson.query
        
        if form.query.data:
            search_term = f"%{form.query.data}%"
            query = query.filter(
                (MissingPerson.name.ilike(search_term)) |
                (MissingPerson.description.ilike(search_term)) |
                (MissingPerson.last_seen_location.ilike(search_term))
            )
        
        if form.status.data and form.status.data != 'all':
            query = query.filter_by(status=form.status.data)
        
        if form.date_from.data:
            query = query.filter(MissingPerson.reported_at >= form.date_from.data)
        
        if form.date_to.data:
            query = query.filter(MissingPerson.reported_at <= form.date_to.data)
        
        results = query.order_by(MissingPerson.reported_at.desc()).all()
    
    return render_template('search.html', form=form, results=results)


def get_face_embedding(face_img):
    """
    Generate a face embedding using robust features.
    Simpler but more reliable than complex LBP.
    """
    try:
        if face_img is None or face_img.size == 0:
            return None
        
        # Resize face to standard size
        face_resized = cv2.resize(face_img, (100, 100))
        
        # Convert to grayscale
        gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
        
        # VALIDATION: Check if image has enough content
        mean_val = np.mean(gray)
        std_val = np.std(gray)
        
        if std_val < 15:
            print(f"Image rejected: too uniform (std={std_val:.2f})")
            return None
        
        if mean_val < 20 or mean_val > 235:
            print(f"Image rejected: extreme brightness (mean={mean_val:.2f})")
            return None
        
        edges = cv2.Canny(gray, 50, 150)
        edge_ratio = np.sum(edges > 0) / edges.size
        
        if edge_ratio < 0.02:
            print(f"Image rejected: no structure (edge_ratio={edge_ratio:.4f})")
            return None
        
        # Normalize and equalize
        gray_eq = cv2.equalizeHist(gray)
        gray_norm = gray_eq.astype(np.float32) / 255.0
        
        features = []
        h, w = gray_norm.shape
        
        # 1. DOWNSAMPLED FACE (captures overall face structure)
        small_face = cv2.resize(gray_norm, (16, 16))
        features.extend(small_face.flatten().tolist())
        
        # 2. FACIAL REGION STATISTICS
        regions = {
            'forehead': (0, int(h*0.25), int(w*0.2), int(w*0.8)),
            'left_eye': (int(h*0.25), int(h*0.4), int(w*0.1), int(w*0.45)),
            'right_eye': (int(h*0.25), int(h*0.4), int(w*0.55), int(w*0.9)),
            'nose': (int(h*0.35), int(h*0.65), int(w*0.3), int(w*0.7)),
            'left_cheek': (int(h*0.4), int(h*0.7), int(w*0.05), int(w*0.3)),
            'right_cheek': (int(h*0.4), int(h*0.7), int(w*0.7), int(w*0.95)),
            'mouth': (int(h*0.65), int(h*0.85), int(w*0.25), int(w*0.75)),
            'chin': (int(h*0.85), h, int(w*0.3), int(w*0.7)),
        }
        
        region_values = {}
        for name, (y1, y2, x1, x2) in regions.items():
            region = gray_norm[y1:y2, x1:x2]
            if region.size > 10:
                mean_r = np.mean(region)
                std_r = np.std(region)
                region_values[name] = mean_r
                features.append(mean_r)
                features.append(std_r)
        
        # 3. RELATIVE DIFFERENCES (key discriminator)
        if 'left_eye' in region_values and 'right_eye' in region_values:
            features.append(region_values['left_eye'] - region_values['right_eye'])
        if 'nose' in region_values and 'left_cheek' in region_values:
            features.append(region_values['nose'] - region_values['left_cheek'])
        if 'forehead' in region_values and 'chin' in region_values:
            features.append(region_values['forehead'] - region_values['chin'])
        
        # 4. HISTOGRAM (intensity distribution)
        hist, _ = np.histogram(gray_norm.ravel(), bins=32, range=(0, 1))
        hist = hist.astype(np.float32) / (np.sum(hist) + 1e-7)
        features.extend(hist.tolist())
        
        # 5. COLOR FEATURES (skin tone from HSV)
        hsv = cv2.cvtColor(face_resized, cv2.COLOR_BGR2HSV)
        skin_region = hsv[int(h*0.35):int(h*0.65), int(w*0.3):int(w*0.7), :]
        if skin_region.size > 0:
            features.append(np.mean(skin_region[:, :, 0]) / 180.0)  # Hue
            features.append(np.mean(skin_region[:, :, 1]) / 255.0)  # Saturation
            features.append(np.std(skin_region[:, :, 0]) / 90.0)
        
        # 6. GRADIENT FEATURES (face shape)
        sobelx = cv2.Sobel(gray_norm, cv2.CV_32F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray_norm, cv2.CV_32F, 0, 1, ksize=3)
        
        features.append(np.mean(np.abs(sobelx)))
        features.append(np.mean(np.abs(sobely)))
        features.append(np.std(sobelx))
        features.append(np.std(sobely))
        
        # 7. EDGE HISTOGRAM
        magnitude = np.sqrt(sobelx**2 + sobely**2)
        direction = np.arctan2(sobely, sobelx)
        
        dir_hist, _ = np.histogram(direction.ravel(), bins=8, range=(-np.pi, np.pi))
        dir_hist = dir_hist.astype(np.float32) / (np.sum(dir_hist) + 1e-7)
        features.extend(dir_hist.tolist())
        
        # Convert to numpy array
        features = np.array(features, dtype=np.float32)
        
        if np.any(np.isnan(features)) or np.any(np.isinf(features)):
            return None
        
        # L2 normalize
        norm = np.linalg.norm(features)
        if norm < 0.01:
            return None
        
        features = features / norm
        
        return features
        
    except Exception as e:
        print(f"Feature extraction error: {e}")
        import traceback
        traceback.print_exc()
        return None


def compare_single_face(emb1, emb2):
    """
    Compare two face embeddings using multiple metrics.
    Balanced thresholds - strict enough to avoid false positives,
    but reasonable enough to find true matches.
    """
    if emb1 is None or emb2 is None:
        return False, 0.0
    
    # Make sure embeddings are the same size
    min_len = min(len(emb1), len(emb2))
    emb1 = emb1[:min_len]
    emb2 = emb2[:min_len]
    
    # 1. Cosine similarity (range -1 to 1, higher = more similar)
    dot_product = np.dot(emb1, emb2)
    norm_product = np.linalg.norm(emb1) * np.linalg.norm(emb2) + 1e-7
    cosine_sim = dot_product / norm_product
    
    # 2. Euclidean distance (lower = more similar)
    euclidean_dist = np.linalg.norm(emb1 - emb2)
    max_dist = np.sqrt(2)  # Max possible for normalized vectors
    euclidean_sim = 1 - (euclidean_dist / max_dist)
    
    # 3. Correlation coefficient
    if np.std(emb1) > 0.001 and np.std(emb2) > 0.001:
        correlation = np.corrcoef(emb1, emb2)[0, 1]
        if np.isnan(correlation):
            correlation = 0.0
    else:
        correlation = 0.0
    
    # BALANCED THRESHOLDS - adjusted for real-world conditions
    # Same person (different photos/angles): cos > 0.65, corr > 0.55
    # Different people: typically cos < 0.55, corr < 0.40
    
    COSINE_THRESHOLD = 0.65
    EUCLIDEAN_THRESHOLD = 0.55
    CORRELATION_THRESHOLD = 0.55
    
    # Count how many metrics pass
    passes = 0
    if cosine_sim > COSINE_THRESHOLD:
        passes += 1
    if euclidean_sim > EUCLIDEAN_THRESHOLD:
        passes += 1
    if correlation > CORRELATION_THRESHOLD:
        passes += 1
    
    # Need at least 2 out of 3 to match (more lenient but still selective)
    is_match = passes >= 2
    
    # Calculate confidence
    avg_sim = (cosine_sim + euclidean_sim + max(0, correlation)) / 3
    
    if is_match:
        confidence = min(0.95, max(0.60, avg_sim * 1.1))
    else:
        confidence = max(0.0, avg_sim * 0.5)
    
    print(f"    Metrics: cos={cosine_sim:.3f}(>{COSINE_THRESHOLD}?{cosine_sim>COSINE_THRESHOLD}), "
          f"euc={euclidean_sim:.3f}(>{EUCLIDEAN_THRESHOLD}?{euclidean_sim>EUCLIDEAN_THRESHOLD}), "
          f"corr={correlation:.3f}(>{CORRELATION_THRESHOLD}?{correlation>CORRELATION_THRESHOLD}) | "
          f"passes={passes}/3 | match={is_match} | conf={confidence:.2f}")
    
    return is_match, float(confidence)


def compare_faces_opencv(search_img_path, missing_person_path, detector):
    """
    Compare faces between two images using strict multi-metric validation.
    search_img_path: The uploaded search image (may contain multiple people)
    missing_person_path: The missing person's photo from database
    
    Returns: (is_match, confidence)
    """
    return compare_faces_strict(search_img_path, missing_person_path, detector)


def compare_faces_strict(search_img_path, missing_person_path, detector):
    """
    Strict face comparison using multi-metric validation.
    
    Logic:
    1. Extract face(s) from the missing person's photo (get the main face)
    2. Extract ALL faces from the search image
    3. Compare each face in search image against the missing person
    4. Return True if ANY face matches
    """
    try:
        # Read images
        search_img = cv2.imread(search_img_path)
        missing_img = cv2.imread(missing_person_path)
        
        if search_img is None or missing_img is None:
            print(f"Could not read images")
            return False, 0.0
        
        # VALIDATION: Check image quality
        for img, name in [(missing_img, "missing_person"), (search_img, "search_image")]:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            if np.std(gray) < 15:
                print(f"{name}: Image too uniform, likely blank")
                return False, 0.0
            if np.mean(gray) < 20 or np.mean(gray) > 235:
                print(f"{name}: Image too dark or bright")
                return False, 0.0
        
        # Detect faces in MISSING PERSON's photo (should be 1, take largest)
        missing_faces = detector.detect_faces(missing_img)
        
        # Detect faces in SEARCH image (may have multiple)
        search_faces = detector.detect_faces(search_img)
        
        if not missing_faces:
            print(f"No face detected in missing person's photo")
            return False, 0.0
        if not search_faces:
            print(f"No face detected in search image")
            return False, 0.0
        
        print(f"Detected {len(missing_faces)} face(s) in missing person photo, {len(search_faces)} face(s) in search image")
        
        # Extract face helper
        def extract_face(img, bbox, padding=0.25):
            x, y, w, h = bbox
            pad_w, pad_h = int(w * padding), int(h * padding)
            x1, y1 = max(0, x - pad_w), max(0, y - pad_h)
            x2, y2 = min(img.shape[1], x + w + pad_w), min(img.shape[0], y + h + pad_h)
            return img[y1:y2, x1:x2]
        
        # Get the MAIN face from missing person's photo (largest face)
        missing_face = max(missing_faces, key=lambda f: f.bbox[2] * f.bbox[3])
        missing_face_roi = extract_face(missing_img, missing_face.bbox)
        
        if missing_face_roi.size == 0:
            print("Empty face region in missing person photo")
            return False, 0.0
        
        missing_embedding = get_face_embedding(missing_face_roi)
        
        if missing_embedding is None:
            print("Failed to extract features from missing person photo")
            return False, 0.0
        
        # Now check ALL faces in the SEARCH image
        best_match = False
        best_confidence = 0.0
        
        for i, search_face in enumerate(search_faces):
            search_face_roi = extract_face(search_img, search_face.bbox)
            
            if search_face_roi.size == 0:
                print(f"  Face {i+1}: Empty region, skipping")
                continue
            
            search_embedding = get_face_embedding(search_face_roi)
            
            if search_embedding is None:
                print(f"  Face {i+1}: Could not extract features, skipping")
                continue
            
            # Compare this search face with the missing person
            is_match, confidence = compare_single_face(missing_embedding, search_embedding)
            
            print(f"  Face {i+1} in search image: match={is_match}, confidence={confidence:.2f}")
            
            if is_match and confidence > best_confidence:
                best_confidence = confidence
                best_match = True
            elif confidence > best_confidence:
                best_confidence = confidence
        
        print(f"Best match result: MATCH={best_match}, confidence={best_confidence:.4f}")
        
        return best_match, best_confidence
        
    except Exception as e:
        print(f"Face comparison error: {e}")
        import traceback
        traceback.print_exc()
        return False, 0.0


@main_bp.route('/face-search', methods=['GET', 'POST'])
def face_search():
    """Search by face image using OpenCV."""
    form = FaceSearchForm()
    matches = []
    error_message = None
    
    if form.validate_on_submit():
        # Save uploaded file temporarily
        file = form.photo.data
        if file:
            # Create temp directory if not exists
            temp_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            
            # Save uploaded file
            filename = secure_filename(file.filename)
            temp_path = os.path.join(temp_dir, f"search_{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}")
            file.save(temp_path)
            
            # Initialize face detector
            detector = FaceDetector()
            
            # Check if we can detect a face in uploaded image
            uploaded_img = cv2.imread(temp_path)
            if uploaded_img is None:
                error_message = "Could not read the uploaded image."
            else:
                detected_faces = detector.detect_faces(uploaded_img)
                
                if not detected_faces:
                    error_message = "No face detected in the uploaded image. Please upload a clear photo with a visible face."
                else:
                    # Get all missing persons with photos
                    missing_persons = MissingPerson.query.filter_by(status='missing').all()
                    
                    for person in missing_persons:
                        if person.photo_path:
                            # Build full path to person's photo
                            # photo_path is stored as "uploads/persons/filename.jpg"
                            # We need to get the actual file from static folder
                            photo_path_normalized = person.photo_path.replace('\\', '/').replace('uploads/', '')
                            person_photo_path = os.path.join(current_app.static_folder, 'uploads', photo_path_normalized)
                            
                            current_app.logger.info(f"Checking photo path: {person_photo_path}")
                            
                            if os.path.exists(person_photo_path):
                                # Use strict multi-metric comparison
                                is_match, confidence = compare_faces_opencv(temp_path, person_photo_path, detector)
                                
                                if is_match:
                                    matches.append({
                                        'person': person,
                                        'confidence': confidence,
                                        'distance': 1 - confidence
                                    })
                            else:
                                current_app.logger.warning(f"Photo not found: {person_photo_path}")
                    
                    # Sort by confidence (highest first)
                    matches.sort(key=lambda x: x['confidence'], reverse=True)
                    
                    if not matches:
                        flash('No matches found in the database. The face did not match any missing persons.', 'info')
            
            # Clean up temp file
            try:
                os.remove(temp_path)
            except:
                pass
    
    if error_message:
        flash(error_message, 'warning')
    
    return render_template('face_search.html', form=form, matches=matches)


# ================== Auth Routes ==================

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            log_activity('login', 'user', user.id)
            flash('Welcome back!', 'success')
            
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.dashboard'))
        
        flash('Invalid username or password.', 'danger')
    
    return render_template('auth/login.html', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        # Check if user exists
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists.', 'danger')
            return render_template('auth/register.html', form=form)
        
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html', form=form)
        
        # Create new user
        user = User(
            username=form.username.data,
            email=form.email.data,
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            phone=form.phone.data
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        log_activity('registration', 'user', user.id)
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout."""
    log_activity('logout', 'user', current_user.id)
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile."""
    form = ProfileForm(obj=current_user)
    password_form = ChangePasswordForm()
    
    if form.validate_on_submit():
        current_user.email = form.email.data
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.phone = form.phone.data
        
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html', form=form, password_form=password_form)


# ================== Reports Routes ==================

@reports_bp.route('/missing-persons')
def missing_persons_list():
    """List all missing persons."""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', 'missing')
    
    query = MissingPerson.query
    if status != 'all':
        query = query.filter_by(status=status)
    
    persons = query.order_by(MissingPerson.reported_at.desc()).paginate(
        page=page, per_page=12, error_out=False
    )
    
    return render_template('reports/missing_persons.html', persons=persons, status=status)


@reports_bp.route('/missing-person/<int:id>')
def missing_person_detail(id):
    """Missing person detail page."""
    person = MissingPerson.query.get_or_404(id)
    sightings = Sighting.query.filter_by(missing_person_id=id).order_by(Sighting.created_at.desc()).all()
    sighting_form = SightingForm()
    
    return render_template('reports/person_detail.html',
                         person=person,
                         sightings=sightings,
                         sighting_form=sighting_form)


@reports_bp.route('/report-missing', methods=['GET', 'POST'])
@login_required
def report_missing():
    """Report a missing person."""
    form = MissingPersonForm()
    
    if form.validate_on_submit():
        # Save photo
        photo_path = save_uploaded_file(form.photo.data, 'persons')
        
        if not photo_path:
            flash('Failed to upload photo.', 'danger')
            return render_template('reports/report_missing.html', form=form)
        
        # Create missing person record
        person = MissingPerson(
            name=form.name.data,
            age=form.age.data,
            gender=form.gender.data,
            height=form.height.data,
            weight=form.weight.data,
            hair_color=form.hair_color.data,
            eye_color=form.eye_color.data,
            distinguishing_features=form.distinguishing_features.data,
            last_seen_location=form.last_seen_location.data,
            last_seen_date=form.last_seen_date.data,
            last_seen_wearing=form.last_seen_wearing.data,
            description=form.description.data,
            medical_conditions=form.medical_conditions.data,
            photo_path=photo_path,
            reporter_id=current_user.id,
            reporter_relationship=form.reporter_relationship.data,
            emergency_contact_name=form.emergency_contact_name.data,
            emergency_contact_phone=form.emergency_contact_phone.data,
            emergency_contact_email=form.emergency_contact_email.data
        )
        
        # Generate face encoding
        if FACE_RECOGNITION_AVAILABLE:
            try:
                full_path = os.path.join(current_app.static_folder, photo_path)
                recognizer = FaceRecognizer()
                encoding = recognizer.get_face_encoding_from_file(full_path)
                if encoding is not None:
                    person.set_face_encoding(encoding)
            except Exception as e:
                current_app.logger.error(f"Failed to generate face encoding: {e}")
        
        db.session.add(person)
        db.session.commit()
        
        log_activity('report_missing', 'missing_person', person.id)
        flash('Missing person report submitted successfully.', 'success')
        return redirect(url_for('reports.missing_person_detail', id=person.id))
    
    return render_template('reports/report_missing.html', form=form)


@reports_bp.route('/report-sighting/<int:person_id>', methods=['POST'])
@login_required
def report_sighting(person_id):
    """Report a sighting of a missing person."""
    person = MissingPerson.query.get_or_404(person_id)
    form = SightingForm()
    
    if form.validate_on_submit():
        # Save photo if provided
        photo_path = None
        if form.photo.data:
            photo_path = save_uploaded_file(form.photo.data, 'sightings')
        
        sighting = Sighting(
            missing_person_id=person_id,
            location=form.location.data,
            sighting_time=form.sighting_time.data,
            description=form.description.data,
            captured_image_path=photo_path,
            detection_source='manual'
        )
        
        db.session.add(sighting)
        db.session.commit()
        
        # Create alert for reporter
        alert = Alert(
            alert_type='new_sighting',
            missing_person_id=person_id,
            sighting_id=sighting.id,
            recipient_id=person.reporter_id,
            title=f'New Sighting Reported - {person.name}',
            message=f'A new sighting has been reported at {form.location.data}'
        )
        db.session.add(alert)
        db.session.commit()
        
        log_activity('report_sighting', 'sighting', sighting.id)
        flash('Sighting reported successfully.', 'success')
    
    return redirect(url_for('reports.missing_person_detail', id=person_id))


@reports_bp.route('/mark-found/<int:id>', methods=['POST'])
@login_required
def mark_found(id):
    """Mark a missing person as found."""
    person = MissingPerson.query.get_or_404(id)
    
    if person.reporter_id != current_user.id and current_user.role != 'admin':
        flash('You do not have permission to update this report.', 'danger')
        return redirect(url_for('reports.missing_person_detail', id=id))
    
    person.mark_as_found()
    db.session.commit()
    
    log_activity('mark_found', 'missing_person', id)
    flash(f'{person.name} has been marked as found.', 'success')
    return redirect(url_for('reports.missing_person_detail', id=id))


# ================== Surveillance Routes ==================

@surveillance_bp.route('/')
@login_required
def surveillance_dashboard():
    """Surveillance dashboard."""
    cameras = Camera.query.all()
    recent_sightings = Sighting.query.filter_by(detection_source='camera').order_by(
        Sighting.created_at.desc()
    ).limit(10).all()
    
    return render_template('surveillance/dashboard.html',
                         cameras=cameras,
                         recent_sightings=recent_sightings)


@surveillance_bp.route('/cameras', methods=['GET', 'POST'])
@login_required
def manage_cameras():
    """Manage surveillance cameras."""
    form = CameraForm()
    
    if form.validate_on_submit():
        camera = Camera(
            name=form.name.data,
            location=form.location.data,
            camera_type=form.camera_type.data,
            stream_url=form.stream_url.data,
            resolution=form.resolution.data
        )
        db.session.add(camera)
        db.session.commit()
        
        flash('Camera added successfully.', 'success')
        return redirect(url_for('surveillance.manage_cameras'))
    
    cameras = Camera.query.all()
    return render_template('surveillance/cameras.html', form=form, cameras=cameras)


@surveillance_bp.route('/cameras/<int:camera_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_camera(camera_id):
    """Edit an existing camera."""
    camera = Camera.query.get_or_404(camera_id)
    form = CameraForm(obj=camera)
    
    if form.validate_on_submit():
        camera.name = form.name.data
        camera.location = form.location.data
        camera.camera_type = form.camera_type.data
        camera.stream_url = form.stream_url.data
        camera.resolution = form.resolution.data
        db.session.commit()
        
        flash('Camera updated successfully.', 'success')
        return redirect(url_for('surveillance.manage_cameras'))
    
    return render_template('surveillance/edit_camera.html', form=form, camera=camera)


@surveillance_bp.route('/cameras/<int:camera_id>/delete', methods=['POST'])
@login_required
def delete_camera(camera_id):
    """Delete a camera."""
    camera = Camera.query.get_or_404(camera_id)
    
    # Stop the camera stream if it's running
    camera_key = f'camera_{camera_id}'
    if camera_key in active_cameras:
        active_cameras[camera_key].stop()
        del active_cameras[camera_key]
    
    camera_name = camera.name
    db.session.delete(camera)
    db.session.commit()
    
    flash(f'Camera "{camera_name}" deleted successfully.', 'success')
    return redirect(url_for('surveillance.manage_cameras'))


@surveillance_bp.route('/cameras/<int:camera_id>/test', methods=['POST'])
@login_required
def test_camera(camera_id):
    """Test camera connection."""
    camera = Camera.query.get_or_404(camera_id)
    
    try:
        # Determine source based on camera type
        if camera.camera_type == 'webcam':
            source = int(camera.stream_url) if camera.stream_url and camera.stream_url.isdigit() else 0
        else:
            source = camera.stream_url
        
        # Try to open the camera
        cap = cv2.VideoCapture(source)
        
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            
            if ret and frame is not None:
                camera.status = 'online'
                camera.last_active = datetime.now()
                db.session.commit()
                return jsonify({'success': True, 'message': 'Camera is online and working!'})
            else:
                camera.status = 'error'
                db.session.commit()
                return jsonify({'success': False, 'message': 'Camera opened but could not read frame.'})
        else:
            camera.status = 'offline'
            db.session.commit()
            return jsonify({'success': False, 'message': 'Could not connect to camera.'})
            
    except Exception as e:
        camera.status = 'error'
        db.session.commit()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})


@surveillance_bp.route('/cameras/<int:camera_id>/toggle', methods=['POST'])
@login_required
def toggle_camera(camera_id):
    """Toggle camera active status."""
    camera = Camera.query.get_or_404(camera_id)
    camera.is_active = not camera.is_active
    db.session.commit()
    
    status = 'activated' if camera.is_active else 'deactivated'
    return jsonify({'success': True, 'message': f'Camera {status}', 'is_active': camera.is_active})


class CameraStream:
    """Handle camera video stream with face detection and missing person matching."""
    
    def __init__(self, source=0, camera_id='default', app=None):
        self.source = source
        self.camera_id = camera_id
        self.cap = None
        self.is_running = False
        self.frame = None
        self.lock = threading.Lock()
        self.face_detector = None
        self.detect_faces = True
        self.last_frame_time = 0
        self.app = app or current_app._get_current_object()
        
        # Missing person matching
        self.missing_persons_cache = []  # List of (person_id, name, embedding, photo_path)
        self.last_cache_update = 0
        self.cache_update_interval = 30  # Refresh missing persons every 30 seconds
        self.match_cooldown = {}  # person_id -> last_alert_time (prevent spam)
        self.cooldown_seconds = 60  # Alert same person once per minute
        self.detected_matches = []  # List of current matches to display
    
    def _load_missing_persons_cache(self):
        """Load missing persons and their face embeddings into memory."""
        try:
            with self.app.app_context():
                missing_persons = MissingPerson.query.filter_by(status='missing').all()
                new_cache = []
                
                for person in missing_persons:
                    if person.photo_path:
                        # Build full path to photo
                        photo_path = os.path.join(self.app.root_path, 'static', person.photo_path)
                        
                        if os.path.exists(photo_path):
                            person_data = {
                                'id': person.id,
                                'name': person.name,
                                'photo_path': person.photo_path,
                                'photo_full_path': photo_path,
                                'embedding': None
                            }
                            
                            # Pre-compute embedding for faster matching
                            img = cv2.imread(photo_path)
                            if img is not None:
                                faces = self.face_detector.detect_faces(img)
                                if faces:
                                    face = max(faces, key=lambda f: f.bbox[2] * f.bbox[3])
                                    x, y, w, h = face.bbox
                                    
                                    pad = int(max(w, h) * 0.25)
                                    x1 = max(0, x - pad)
                                    y1 = max(0, y - pad)
                                    x2 = min(img.shape[1], x + w + pad)
                                    y2 = min(img.shape[0], y + h + pad)
                                    
                                    face_roi = img[y1:y2, x1:x2]
                                    person_data['embedding'] = get_face_embedding(face_roi)
                            
                            if person_data['embedding'] is not None:
                                new_cache.append(person_data)
                                print(f"Loaded missing person: {person.name} (ID: {person.id})")
                
                self.missing_persons_cache = new_cache
                self.last_cache_update = time.time()
                print(f"Missing persons cache updated: {len(new_cache)} persons loaded")
                
        except Exception as e:
            print(f"Error loading missing persons cache: {e}")
            import traceback
            traceback.print_exc()
        
    def start(self):
        """Start the camera stream."""
        if self.is_running:
            return True
            
        # Handle different source types
        if isinstance(self.source, str) and self.source.isdigit():
            self.source = int(self.source)
        
        self.cap = cv2.VideoCapture(self.source)
        
        if not self.cap.isOpened():
            print(f"Failed to open camera: {self.source}")
            return False
        
        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        self.is_running = True
        self.face_detector = FaceDetector(method='haar')
        
        # Load missing persons into cache
        self._load_missing_persons_cache()
        
        # Start capture thread
        thread = threading.Thread(target=self._capture_loop, daemon=True)
        thread.start()
        
        print(f"Camera stream started: {self.camera_id}")
        return True
    
    def stop(self):
        """Stop the camera stream."""
        self.is_running = False
        time.sleep(0.5)
        if self.cap:
            self.cap.release()
        print(f"Camera stream stopped: {self.camera_id}")
    
    def _capture_loop(self):
        """Capture frames in background thread."""
        frame_count = 0
        while self.is_running:
            if self.cap is None or not self.cap.isOpened():
                break
            
            # Periodically refresh missing persons cache
            if time.time() - self.last_cache_update > self.cache_update_interval:
                self._load_missing_persons_cache()
                
            ret, frame = self.cap.read()
            if ret:
                # Process frame with face detection
                if self.detect_faces and self.face_detector:
                    # Only do face matching every 5 frames to reduce CPU load
                    do_matching = (frame_count % 5 == 0)
                    frame = self._process_frame(frame, do_matching)
                
                with self.lock:
                    self.frame = frame
                    self.last_frame_time = time.time()
                
                frame_count += 1
            
            time.sleep(0.03)  # ~30 FPS
    
    def _match_face_to_missing(self, face_roi, frame):
        """Check if a face matches any missing person using strict validation."""
        best_match = None
        best_confidence = 0.0
        
        if face_roi is None or face_roi.size == 0:
            return None, 0.0
        
        # Get embedding for the detected face
        face_embedding = get_face_embedding(face_roi)
        
        if face_embedding is None:
            return None, 0.0
        
        for person in self.missing_persons_cache:
            person_emb = person.get('embedding')
            
            if person_emb is None:
                continue
            
            is_match, confidence = compare_single_face(face_embedding, person_emb)
            
            if is_match and confidence > best_confidence:
                best_match = person
                best_confidence = confidence
        
        return best_match, best_confidence
    
    def _create_alert(self, person_id, person_name, confidence):
        """Create an alert for detected missing person."""
        try:
            current_time = time.time()
            
            # Check cooldown
            if person_id in self.match_cooldown:
                if current_time - self.match_cooldown[person_id] < self.cooldown_seconds:
                    return  # Skip, too recent
            
            self.match_cooldown[person_id] = current_time
            
            with self.app.app_context():
                # Create alert in database
                alert = Alert(
                    alert_type='missing_person_detected',
                    title=f'Missing Person Detected: {person_name}',
                    message=f'{person_name} was spotted on camera {self.camera_id} with {confidence:.0%} confidence.',
                    related_person_id=person_id,
                    severity='high'
                )
                db.session.add(alert)
                db.session.commit()
                print(f"🚨 ALERT: Missing person {person_name} detected! Confidence: {confidence:.0%}")
                
        except Exception as e:
            print(f"Error creating alert: {e}")

    def _process_frame(self, frame, do_matching=True):
        """Process frame with face detection and missing person matching."""
        try:
            # Detect faces
            faces = self.face_detector.detect_faces(frame)
            current_matches = []
            
            # Process each detected face
            for face in faces:
                x, y, w, h = face.bbox
                is_missing_person = False
                person_name = None
                confidence = 0.0
                
                # Try to match against missing persons
                if do_matching and self.missing_persons_cache:
                    # Extract face region with padding
                    pad = int(max(w, h) * 0.25)
                    x1 = max(0, x - pad)
                    y1 = max(0, y - pad)
                    x2 = min(frame.shape[1], x + w + pad)
                    y2 = min(frame.shape[0], y + h + pad)
                    
                    face_roi = frame[y1:y2, x1:x2]
                    if face_roi.size > 0:
                        match, conf = self._match_face_to_missing(face_roi, frame)
                        
                        if match:
                            is_missing_person = True
                            person_name = match['name']
                            confidence = conf
                            current_matches.append({
                                'id': match['id'],
                                'name': match['name'],
                                'confidence': conf
                            })
                            
                            # Create alert
                            self._create_alert(match['id'], match['name'], conf)
                
                # Draw box - RED for missing person, GREEN for unknown
                if is_missing_person:
                    color = (0, 0, 255)  # Red for missing person
                    thickness = 3
                    label = f"MISSING: {person_name} ({confidence:.0%})"
                    
                    # Draw alert box
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)
                    
                    # Draw filled label background
                    label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
                    cv2.rectangle(frame, (x, y - label_size[1] - 10), 
                                (x + label_size[0] + 4, y), (0, 0, 255), -1)
                    cv2.putText(frame, label, (x + 2, y - 5),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                    
                    # Flash warning at top of frame
                    cv2.rectangle(frame, (0, 0), (frame.shape[1], 40), (0, 0, 180), -1)
                    warning_text = f"⚠️ ALERT: MISSING PERSON DETECTED - {person_name}"
                    cv2.putText(frame, warning_text, (10, 28),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                else:
                    color = (0, 255, 0)  # Green for regular face
                    cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                    label = f"Face ({face.confidence:.0%})"
                    cv2.putText(frame, label, (x, y - 10),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # Store current matches for UI
            self.detected_matches = current_matches
            
            # Add timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(frame, timestamp, (10, frame.shape[0] - 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Add face count and monitoring status
            status_text = f"Faces: {len(faces)} | Monitoring: {len(self.missing_persons_cache)} missing persons"
            cv2.putText(frame, status_text, (10, frame.shape[0] - 15),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                       
        except Exception as e:
            print(f"Face detection error: {e}")
            import traceback
            traceback.print_exc()
        
        return frame
    
    def get_frame(self):
        """Get the current frame as JPEG bytes."""
        with self.lock:
            if self.frame is None:
                return None
            ret, jpeg = cv2.imencode('.jpg', self.frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            return jpeg.tobytes() if ret else None


def generate_frames(camera_stream):
    """Generator function for video streaming."""
    while True:
        frame = camera_stream.get_frame()
        if frame:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        else:
            time.sleep(0.1)


@surveillance_bp.route('/live')
@login_required
def live_surveillance():
    """Live surveillance view."""
    cameras = Camera.query.filter_by(is_active=True).all()
    return render_template('surveillance/live.html', cameras=cameras)


@surveillance_bp.route('/video_feed/<int:camera_id>')
@login_required
def video_feed(camera_id):
    """Video streaming route for a specific camera."""
    camera = Camera.query.get_or_404(camera_id)
    
    # Get or create camera stream
    stream_key = f"cam_{camera_id}"
    
    if stream_key not in active_cameras:
        # Determine source (webcam index or URL)
        source = camera.stream_url if camera.stream_url else 0
        active_cameras[stream_key] = CameraStream(source=source, camera_id=stream_key, app=current_app._get_current_object())
        if not active_cameras[stream_key].start():
            return "Failed to start camera", 500
    
    return Response(
        generate_frames(active_cameras[stream_key]),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@surveillance_bp.route('/video_feed_default')
@login_required
def video_feed_default():
    """Video streaming route for default webcam (camera 0)."""
    stream_key = "default_webcam"
    
    if stream_key not in active_cameras:
        active_cameras[stream_key] = CameraStream(source=0, camera_id=stream_key, app=current_app._get_current_object())
        if not active_cameras[stream_key].start():
            return "Failed to start webcam. Make sure a camera is connected.", 500
    
    return Response(
        generate_frames(active_cameras[stream_key]),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@surveillance_bp.route('/stop_camera/<stream_key>')
@login_required
def stop_camera(stream_key):
    """Stop a camera stream."""
    if stream_key in active_cameras:
        active_cameras[stream_key].stop()
        del active_cameras[stream_key]
        flash('Camera stopped.', 'success')
    return redirect(url_for('surveillance.live_surveillance'))


# ================== API Routes ==================

@api_bp.route('/missing-persons')
def api_missing_persons():
    """API endpoint for missing persons."""
    persons = MissingPerson.query.filter_by(status='missing').all()
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'age': p.age,
        'last_seen_location': p.last_seen_location,
        'photo_url': url_for('static', filename=p.photo_path) if p.photo_path else None,
        'reported_at': p.reported_at.isoformat()
    } for p in persons])


@api_bp.route('/check-face', methods=['POST'])
def api_check_face():
    """API endpoint for face matching."""
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    file = request.files['image']
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type'}), 400
    
    # Read image
    file_bytes = np.frombuffer(file.read(), np.uint8)
    image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    
    if image is None:
        return jsonify({'error': 'Failed to decode image'}), 400
    
    matches = []
    
    if FACE_RECOGNITION_AVAILABLE:
        recognizer = FaceRecognizer()
        encoding = recognizer.get_face_encoding(image)
        
        if encoding is not None:
            missing_persons = MissingPerson.query.filter_by(status='missing').all()
            
            for person in missing_persons:
                if person.face_encoding:
                    person_encoding = person.get_face_encoding()
                    if person_encoding is not None:
                        is_match, distance = recognizer.compare_faces(person_encoding, encoding)
                        if is_match:
                            matches.append({
                                'person_id': person.id,
                                'name': person.name,
                                'confidence': round((1 - distance) * 100, 2)
                            })
            
            matches.sort(key=lambda x: x['confidence'], reverse=True)
    
    return jsonify({
        'matches': matches,
        'total': len(matches)
    })


@api_bp.route('/alerts')
@login_required
def api_alerts():
    """API endpoint for user alerts."""
    alerts = Alert.query.filter_by(recipient_id=current_user.id).order_by(
        Alert.created_at.desc()
    ).limit(20).all()
    
    return jsonify([{
        'id': a.id,
        'type': a.alert_type,
        'title': a.title,
        'message': a.message,
        'read': a.read,
        'created_at': a.created_at.isoformat()
    } for a in alerts])


@api_bp.route('/alerts/<int:id>/read', methods=['POST'])
@login_required
def api_mark_alert_read(id):
    """Mark an alert as read."""
    alert = Alert.query.get_or_404(id)
    
    if alert.recipient_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
    
    alert.mark_as_read()
    db.session.commit()
    
    return jsonify({'success': True})


@api_bp.route('/stats')
def api_stats():
    """API endpoint for system statistics."""
    return jsonify({
        'missing_persons': MissingPerson.query.filter_by(status='missing').count(),
        'found_persons': MissingPerson.query.filter_by(status='found').count(),
        'total_sightings': Sighting.query.count(),
        'active_cameras': Camera.query.filter_by(is_active=True).count()
    })
