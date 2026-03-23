"""
EyesPi - Raspberry Pi 5 Facial Recognition Security System
Main entry point - Optimized for Frenove USB Camera
"""

import cv2
import numpy as np
import face_recognition
from picamera2 import Picamera2
from datetime import datetime, timedelta
import time
import os
from pathlib import Path
import pickle

# Import our modules
from alert_manager import AlertManager
from bluetooth_detector import BluetoothPresenceDetector

class EyesPi:
    def __init__(self):
        """Initialize the EyesPi security system"""
        
        # Configuration
        self.KNOWN_FACES_DIR = "known_faces"
        self.UNKNOWN_FACES_DIR = "unknown_faces"
        self.ENCODINGS_FILE = "encodings.pickle"
        self.ALERT_COOLDOWN = 300  # 5 minutes between alerts for same person
        self.CONFIDENCE_THRESHOLD = 0.6  # Lower = more strict matching
        
        # Performance settings
        self.cv_scaler = 4  # Downscale factor for processing (higher = faster but less accurate)
        self.recognition_model = 'small'  # 'small' or 'large' - small is faster
        
        # Create directories
        Path(self.KNOWN_FACES_DIR).mkdir(exist_ok=True)
        Path(self.UNKNOWN_FACES_DIR).mkdir(exist_ok=True)
        
        # Load or create face encodings
        print("Loading face encodings...")
        self._load_or_create_encodings()
        
        # Initialize camera
        print("Initializing camera...")
        self.camera = self._init_camera()
        
        # Initialize alert system
        print("Initializing alert system...")
        self.alert_manager = AlertManager()
        
        # Initialize Bluetooth presence detection
        print("Setting up Bluetooth presence detection...")
        self.bluetooth_detector = BluetoothPresenceDetector()
        
        # Tracking variables
        self.face_locations = []
        self.face_encodings = []
        self.face_names = []
        self.last_alert_time = {}
        
        # FPS tracking
        self.frame_count = 0
        self.start_time = time.time()
        self.fps = 0
        
        print("✓ EyesPi initialized successfully!")
        print(f"Known faces loaded: {len(self.known_face_names)}")
    
    def _init_camera(self):
        """Initialize camera (Frenove USB camera via Picamera2)"""
        try:
            picam2 = Picamera2()
            # Configure with XRGB8888 format like your working code
            config = picam2.create_preview_configuration(
                main={"format": 'XRGB8888', "size": (1920, 1080)}
            )
            picam2.configure(config)
            picam2.start()
            time.sleep(2)  # Let camera warm up
            print("✓ Camera initialized")
            return picam2
        except Exception as e:
            print(f"✗ Camera initialization failed: {e}")
            raise
    
    def _load_or_create_encodings(self):
        """Load existing encodings or create new ones from known_faces directory"""
        
        if os.path.exists(self.ENCODINGS_FILE):
            # Load existing encodings
            print(f"Loading encodings from {self.ENCODINGS_FILE}...")
            with open(self.ENCODINGS_FILE, "rb") as f:
                data = pickle.loads(f.read())
                self.known_face_encodings = data["encodings"]
                self.known_face_names = data["names"]
            print(f"✓ Loaded {len(self.known_face_names)} known face(s)")
        else:
            # Create new encodings from images
            print(f"No encodings file found. Creating from {self.KNOWN_FACES_DIR}...")
            self._create_encodings()
    
    def _create_encodings(self):
        """Create face encodings from images in known_faces directory"""
        
        self.known_face_encodings = []
        self.known_face_names = []
        
        # Get all image files
        image_files = list(Path(self.KNOWN_FACES_DIR).glob("*.jpg")) + \
                     list(Path(self.KNOWN_FACES_DIR).glob("*.png")) + \
                     list(Path(self.KNOWN_FACES_DIR).glob("*.jpeg"))
        
        if not image_files:
            print(f"⚠️  No images found in {self.KNOWN_FACES_DIR}")
            print("   Add face images named like: John.jpg, Mary.png")
            return
        
        print(f"Processing {len(image_files)} images...")
        
        for image_path in image_files:
            # Get person name from filename
            name = image_path.stem
            
            print(f"  Processing: {name}...", end=" ")
            
            try:
                # Load image
                image = face_recognition.load_image_file(str(image_path))
                
                # Get face encoding
                encodings = face_recognition.face_encodings(image)
                
                if encodings:
                    self.known_face_encodings.append(encodings[0])
                    self.known_face_names.append(name)
                    print("✓")
                else:
                    print("✗ No face detected")
                    
            except Exception as e:
                print(f"✗ Error: {e}")
        
        # Save encodings to file for faster loading next time
        if self.known_face_encodings:
            data = {
                "encodings": self.known_face_encodings,
                "names": self.known_face_names
            }
            with open(self.ENCODINGS_FILE, "wb") as f:
                f.write(pickle.dumps(data))
            print(f"✓ Saved encodings to {self.ENCODINGS_FILE}")
        
        print(f"✓ Loaded {len(self.known_face_names)} known face(s)")
    
    def process_frame(self, frame):
        """Process frame for face detection and recognition"""
        
        # Resize frame for faster processing
        resized_frame = cv2.resize(frame, (0, 0), fx=(1/self.cv_scaler), fy=(1/self.cv_scaler))
        
        # Convert BGR to RGB (face_recognition uses RGB)
        rgb_resized_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        
        # Find all faces and encodings in current frame
        self.face_locations = face_recognition.face_locations(rgb_resized_frame)
        self.face_encodings = face_recognition.face_encodings(
            rgb_resized_frame, 
            self.face_locations,
            model=self.recognition_model
        )
        
        # Match faces with known faces
        self.face_names = []
        for face_encoding in self.face_encodings:
            name = "Unknown"
            confidence = 0.0
            
            if self.known_face_encodings:
                # Compare with known faces
                matches = face_recognition.compare_faces(
                    self.known_face_encodings, 
                    face_encoding,
                    tolerance=self.CONFIDENCE_THRESHOLD
                )
                
                # Get face distances
                face_distances = face_recognition.face_distance(
                    self.known_face_encodings, 
                    face_encoding
                )
                
                if len(face_distances) > 0:
                    best_match_index = np.argmin(face_distances)
                    
                    if matches[best_match_index]:
                        name = self.known_face_names[best_match_index]
                        confidence = 1.0 - face_distances[best_match_index]
            
            self.face_names.append(name)
            
            # Handle unknown faces - send alerts
            if name == "Unknown":
                self._handle_unknown_face(frame, confidence)
        
        return frame
    
    def _handle_unknown_face(self, frame, confidence):
        """Handle detection of unknown face - save image and send alert"""
        
        # Check if owner is home via Bluetooth
        if self.bluetooth_detector.is_owner_present():
            return  # Don't alert if owner is home
        
        # Check cooldown period
        if not self._should_send_alert("unknown"):
            return
        
        # Save image of unknown face
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.UNKNOWN_FACES_DIR}/unknown_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        
        # Send alert
        print(f"⚠️  Unknown face detected! Saved to {filename}")
        self.alert_manager.send_unknown_face_alert(filename)
        
        # Update last alert time
        self.last_alert_time["unknown"] = datetime.now()
    
    def _should_send_alert(self, person_id):
        """Check if enough time has passed since last alert"""
        current_time = datetime.now()
        
        if person_id not in self.last_alert_time:
            return True
        
        time_diff = current_time - self.last_alert_time[person_id]
        return time_diff.total_seconds() > self.ALERT_COOLDOWN
    
    def draw_results(self, frame):
        """Draw bounding boxes and labels on frame"""
        
        for (top, right, bottom, left), name in zip(self.face_locations, self.face_names):
            # Scale back up face locations
            top *= self.cv_scaler
            right *= self.cv_scaler
            bottom *= self.cv_scaler
            left *= self.cv_scaler
            
            # Color: Green for known, Red for unknown
            color = (42, 244, 3) if name != "Unknown" else (3, 42, 244)
            
            # Draw box around face
            cv2.rectangle(frame, (left, top), (right, bottom), color, 3)
            
            # Draw label background
            cv2.rectangle(frame, (left - 3, top - 35), (right + 3, top), color, cv2.FILLED)
            
            # Draw name
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, top - 6), font, 1.0, (255, 255, 255), 1)
        
        return frame
    
    def calculate_fps(self):
        """Calculate current FPS"""
        self.frame_count += 1
        elapsed_time = time.time() - self.start_time
        
        if elapsed_time > 1:
            self.fps = self.frame_count / elapsed_time
            self.frame_count = 0
            self.start_time = time.time()
        
        return self.fps
    
    def run(self, display_mode=False):
        """
        Main loop for security system
        
        Args:
            display_mode: If True, shows video feed (requires display or X11 forwarding)
        """
        
        print("\n🎥 EyesPi Security System Active")
        print(f"Known faces: {len(self.known_face_names)}")
        print(f"Bluetooth devices: {len(self.bluetooth_detector.owner_devices)}")
        print("Press Ctrl+C to quit\n")
        
        frame_counter = 0
        last_status_time = time.time()
        
        try:
            while True:
                # Capture frame
                frame = self.camera.capture_array()
                
                # Process frame for face recognition
                processed_frame = self.process_frame(frame)
                
                # Calculate FPS
                current_fps = self.calculate_fps()
                
                frame_counter += 1
                
                # Print status every second
                current_time = time.time()
                if current_time - last_status_time >= 1.0:
                    timestamp = datetime.now().strftime('%H:%M:%S')
                    if self.face_names:
                        print(f"[{timestamp}] Detected: {', '.join(set(self.face_names))} | FPS: {current_fps:.1f}")
                    else:
                        print(f"[{timestamp}] No faces detected | FPS: {current_fps:.1f}")
                    last_status_time = current_time
        
        except KeyboardInterrupt:
            print("\n\n🛑 Shutting down EyesPi...")
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        cv2.destroyAllWindows()
        self.camera.stop()
        print("✓ Cleanup complete. Stay safe!")


if __name__ == "__main__":
    # Initialize system
    eyespi = EyesPi()
    
    # Run in headless mode
    eyespi.run(display_mode=False)
