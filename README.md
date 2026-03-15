# FaceWatch - Face Recognition Surveillance System

A comprehensive Face Recognition Surveillance System for tracking missing persons and items using Python, OpenCV, TensorFlow/PyTorch, and Flask.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![OpenCV](https://img.shields.io/badge/OpenCV-4.5+-green.svg)
![Flask](https://img.shields.io/badge/Flask-2.3+-red.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## 📋 Table of Contents

- [Features](#-features)
- [System Requirements](#-system-requirements)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Running the Application](#-running-the-application)
- [Usage Guide](#-usage-guide)
- [API Documentation](#-api-documentation)
- [Project Structure](#-project-structure)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)

## ✨ Features

### Core Functionality
- **Face Detection**: Multi-scale face detection using Haar Cascade and DNN (Caffe model)
- **Face Recognition**: Advanced face encoding and matching using `face_recognition` library and DeepFace
- **Real-time Surveillance**: Live video feed processing from multiple cameras
- **Missing Person Tracking**: Report, search, and track missing persons with photo matching
- **Missing Item Tracking**: Report and track missing items
- **Alert System**: Automated email notifications when matches are found
- **Activity Logging**: Comprehensive logging of all system activities

### Web Interface
- **Dashboard**: Overview of system statistics and recent activities
- **Report Management**: Submit and manage missing person/item reports
- **Face Search**: Upload a photo to search for matches in the database
- **Camera Management**: Add, configure, and monitor surveillance cameras
- **User Authentication**: Secure login with role-based access control

## 💻 System Requirements

### Hardware
- CPU: Intel i5/AMD Ryzen 5 or better (recommended for real-time processing)
- RAM: 8GB minimum, 16GB recommended
- GPU: NVIDIA GPU with CUDA support (optional, for faster processing)
- Webcam or IP cameras for live surveillance

### Software
- Python 3.9 or higher
- PostgreSQL 12+ or SQLite (for development)
- Visual C++ Build Tools (Windows only, for dlib)
- CMake (for building dlib)

## 🚀 Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/face-detection.git
cd face-detection
```

### Step 2: Create Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

**Important**: Before installing, ensure you have the following prerequisites:

**Windows:**
1. Install Visual Studio Build Tools with C++ workload
2. Install CMake: https://cmake.org/download/

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install build-essential cmake
sudo apt-get install libopencv-dev python3-opencv
sudo apt-get install libpq-dev python3-dev
```

**macOS:**
```bash
brew install cmake
brew install opencv
```

**Install Python packages:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Note**: If you encounter issues with `dlib` installation, try:
```bash
pip install dlib --no-cache-dir
```

Or install a pre-built wheel from: https://github.com/z-mahmud22/Dlib_Windows_Python3.x

### Step 4: Download Face Detection Models

Create the models directory and download the required models:

```bash
mkdir -p models
```

Download these files and place them in the `models` folder:

1. **Haar Cascade** (included with OpenCV, no download needed)

2. **DNN Face Detection Model (Caffe)**:
   - [deploy.prototxt](https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt)
   - [res10_300x300_ssd_iter_140000.caffemodel](https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel)

You can download using PowerShell:
```powershell
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt" -OutFile "models/deploy.prototxt"
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel" -OutFile "models/res10_300x300_ssd_iter_140000.caffemodel"
```

Or using curl (Linux/macOS):
```bash
curl -o models/deploy.prototxt https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt
curl -o models/res10_300x300_ssd_iter_140000.caffemodel https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel
```

## ⚙️ Configuration

### Step 1: Create Environment File

Copy the example environment file:

```bash
cp .env.example .env
```

Or on Windows:
```powershell
Copy-Item .env.example .env
```

### Step 2: Configure Environment Variables

Edit the `.env` file with your settings:

```env
# Flask Configuration
FLASK_APP=run.py
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-super-secret-key-change-this

# Database Configuration
# For SQLite (development):
DATABASE_URL=sqlite:///facewatch.db

# For PostgreSQL (production):
# DATABASE_URL=postgresql://username:password@localhost:5432/facewatch

# Email Configuration (for alerts)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password

# Face Recognition Settings
FACE_RECOGNITION_TOLERANCE=0.6
FACE_RECOGNITION_MODEL=hog

# Upload Settings
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=16777216
```

### Step 3: Create Required Directories

```bash
mkdir -p uploads/faces uploads/items models data
```

Or on Windows PowerShell:
```powershell
New-Item -ItemType Directory -Force -Path uploads/faces, uploads/items, models, data
```

## 🏃 Running the Application

### Step 1: Initialize the Database

```bash
# Create database tables
flask init-db

# (Optional) Seed with sample data
flask seed-db
```

Or using Python directly:
```bash
python run.py
```

On first run with an empty database, tables will be created automatically.

### Step 2: Create Admin User

```bash
flask create-admin
```

Follow the prompts to set username, email, and password.

Or use the seeded default credentials:
- **Admin**: admin / admin123
- **Operator**: operator / operator123
- **Viewer**: viewer / viewer123

### Step 3: Start the Application

**Development Server:**
```bash
python run.py
```

Or using Flask CLI:
```bash
flask run --host=0.0.0.0 --port=5000
```

**Production Server (with Gunicorn):**
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

**Production Server (with Waitress - Windows):**
```bash
pip install waitress
waitress-serve --host=0.0.0.0 --port=5000 app:create_app
```

### Step 4: Access the Application

Open your browser and navigate to:
```
http://localhost:5000
```

## 📖 Usage Guide

### 1. Dashboard
After logging in, you'll see the dashboard with:
- Total missing persons/items
- Recent alerts
- System statistics
- Quick action buttons

### 2. Reporting Missing Person
1. Click "Report Missing" in the navigation
2. Fill in the person's details (name, age, description)
3. Upload a clear photo of the person's face
4. Provide last seen location and date
5. Submit the report

### 3. Face Search
1. Navigate to "Face Search"
2. Upload a photo containing a face
3. The system will compare against all registered faces
4. View matches with confidence scores

### 4. Surveillance Dashboard
1. Go to "Surveillance" → "Dashboard"
2. View live feeds from connected cameras
3. Enable/disable face detection per camera
4. View real-time alerts when matches are found

### 5. Managing Cameras
1. Navigate to "Surveillance" → "Cameras"
2. Click "Add Camera"
3. Enter camera details (name, location, stream URL)
4. For webcam: use `0` or `1` as the stream URL
5. For IP cameras: use RTSP URL (e.g., `rtsp://192.168.1.100:554/stream1`)

## 🔌 API Documentation

### Authentication
All API endpoints require authentication. Use session-based auth or API key.

### Endpoints

#### Missing Persons
```
GET    /api/missing-persons          - List all missing persons
POST   /api/missing-persons          - Create new report
GET    /api/missing-persons/<id>     - Get specific person
PUT    /api/missing-persons/<id>     - Update person
DELETE /api/missing-persons/<id>     - Delete person
```

#### Face Search
```
POST   /api/face-search              - Search face in database
       Body: multipart/form-data with 'image' file
       Response: { matches: [...], confidence: [...] }
```

#### Cameras
```
GET    /api/cameras                  - List all cameras
POST   /api/cameras                  - Add new camera
GET    /api/camera/<id>              - Get camera details
PUT    /api/camera/<id>              - Update camera
DELETE /api/camera/<id>              - Delete camera
POST   /api/camera/<id>/start        - Start camera feed
POST   /api/camera/<id>/stop         - Stop camera feed
```

#### Surveillance
```
GET    /api/surveillance/status      - Get system status
POST   /api/surveillance/start       - Start surveillance
POST   /api/surveillance/stop        - Stop surveillance
GET    /api/surveillance/frame/<id>  - Get current frame from camera
```

#### Alerts
```
GET    /api/alerts                   - List all alerts
GET    /api/alerts?unread=true       - Get unread alerts count
POST   /api/alert/<id>/read          - Mark alert as read
DELETE /api/alert/<id>               - Dismiss alert
```

## 📁 Project Structure

```
FACE-DETECTION/
├── app/
│   ├── __init__.py              # Flask application factory
│   ├── models/
│   │   └── models.py            # SQLAlchemy database models
│   ├── face_detection/
│   │   └── detector.py          # Face detection implementations
│   ├── face_recognition_module/
│   │   └── recognizer.py        # Face recognition implementations
│   ├── alerts/
│   │   └── alert_system.py      # Alert and notification system
│   ├── surveillance/
│   │   └── surveillance_system.py  # Real-time surveillance
│   ├── web/
│   │   ├── forms.py             # Flask-WTF forms
│   │   └── routes.py            # Flask blueprints and routes
│   ├── templates/               # Jinja2 HTML templates
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── dashboard.html
│   │   ├── auth/
│   │   ├── reports/
│   │   ├── surveillance/
│   │   └── errors/
│   └── static/
│       ├── css/style.css        # Custom styles
│       └── js/main.js           # Frontend JavaScript
├── config/
│   └── config.py                # Configuration management
├── models/                      # DNN model files
├── uploads/                     # Uploaded images
├── data/                        # Face encodings database
├── .env                         # Environment variables
├── .env.example                 # Example environment file
├── requirements.txt             # Python dependencies
├── run.py                       # Application entry point
└── README.md                    # This file
```

## 🔧 Troubleshooting

### Common Issues

#### 1. dlib Installation Fails
**Windows:**
```powershell
# Install Visual Studio Build Tools
# Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/
# Select "Desktop development with C++"

# Install CMake
choco install cmake

# Then retry
pip install dlib
```

**Linux:**
```bash
sudo apt-get install build-essential cmake
pip install dlib
```

#### 2. face_recognition Module Not Found
```bash
pip install face_recognition --no-cache-dir
```

#### 3. OpenCV Camera Not Working
- Check if the camera is connected
- Try different camera indices (0, 1, 2)
- On Linux, check permissions: `sudo chmod 666 /dev/video0`

#### 4. Database Connection Error
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env
- For SQLite, ensure the file path is writable

#### 5. Email Alerts Not Sending
- Check SMTP settings in .env
- For Gmail, enable "Less secure app access" or use App Password
- Check firewall settings for outgoing SMTP

### Performance Tips

1. **Use GPU acceleration**: Install CUDA and cuDNN for faster processing
2. **Reduce frame resolution**: Lower resolution = faster processing
3. **Use HOG model**: Faster than CNN for face detection
4. **Optimize database**: Add indexes, use connection pooling
5. **Use Redis**: For caching face encodings

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [OpenCV](https://opencv.org/) - Computer Vision library
- [dlib](http://dlib.net/) - Machine learning toolkit
- [face_recognition](https://github.com/ageitgey/face_recognition) - Face recognition library
- [DeepFace](https://github.com/serengil/deepface) - Deep learning face analysis
- [Flask](https://flask.palletsprojects.com/) - Web framework
- [Bootstrap](https://getbootstrap.com/) - UI framework

---

**FaceWatch** - Keeping communities safe through intelligent surveillance.
