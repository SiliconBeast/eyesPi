#!/bin/bash
cd ~/EyesPi
source ~/eyespi-env/bin/activate

python3 << PYTHON
from picamera2 import Picamera2
import cv2
import time

print("Testing camera initialization...")

try:
    picam2 = Picamera2()
    config = picam2.create_preview_configuration(
        main={"format": 'XRGB8888', "size": (1920, 1080)}
    )
    picam2.configure(config)
    picam2.start()
    time.sleep(2)
    
    print("✓ Camera started successfully")
    
    # Capture test frame
    frame = picam2.capture_array()
    print(f"✓ Captured frame: {frame.shape}")
    
    # Save test image
    cv2.imwrite("camera_test.jpg", frame)
    print("✓ Test image saved as camera_test.jpg")
    
    picam2.stop()
    print("\n✓ Camera test complete!")
    
except Exception as e:
    print(f"✗ Camera test failed: {e}")
PYTHON
