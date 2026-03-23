#!/bin/bash
# Rebuild face encodings after adding new known faces

cd ~/EyesPi
source ~/eyespi-env/bin/activate

echo "Removing old encodings..."
rm -f encodings.pickle

echo "Rebuilding encodings from known_faces directory..."
python3 << PYTHON
import face_recognition
import pickle
from pathlib import Path

known_face_encodings = []
known_face_names = []

image_files = list(Path("known_faces").glob("*.jpg")) + \
             list(Path("known_faces").glob("*.png")) + \
             list(Path("known_faces").glob("*.jpeg"))

print(f"Processing {len(image_files)} images...")

for image_path in image_files:
    name = image_path.stem
    print(f"  Processing: {name}...", end=" ")
    
    try:
        image = face_recognition.load_image_file(str(image_path))
        encodings = face_recognition.face_encodings(image)
        
        if encodings:
            known_face_encodings.append(encodings[0])
            known_face_names.append(name)
            print("✓")
        else:
            print("✗ No face detected")
    except Exception as e:
        print(f"✗ Error: {e}")

if known_face_encodings:
    data = {"encodings": known_face_encodings, "names": known_face_names}
    with open("encodings.pickle", "wb") as f:
        f.write(pickle.dumps(data))
    print(f"\n✓ Saved {len(known_face_names)} encodings to encodings.pickle")
else:
    print("\n⚠️  No faces encoded!")
PYTHON
