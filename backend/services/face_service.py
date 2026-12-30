
import base64
import os
import tempfile

import cv2
import numpy as np


# OpenCV's built-in frontal face detector
CASCADE_PATH = (
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

face_detector = cv2.CascadeClassifier(CASCADE_PATH)


def extract_face(image_bytes: bytes):
    """Detect and extract one face from an uploaded webcam image."""

    image_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Invalid image")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(100, 100)
    )

    if len(faces) != 1:
        raise ValueError(
            "Please ensure exactly one face is visible"
        )

    x, y, w, h = faces[0]
    face = gray[y:y+h, x:x+w]

    face = cv2.resize(face, (200, 200))

    return face


def train_recognizer(face_images):
    """Train LBPH using consented registration samples."""

    if len(face_images) < 10:
        raise ValueError("At least 10 face samples are required")

    recognizer = cv2.face.LBPHFaceRecognizer_create()

    labels = np.zeros(len(face_images), dtype=np.int32)

    recognizer.train(face_images, labels)

    with tempfile.NamedTemporaryFile(
        suffix=".yml", delete=False
    ) as temp:
        temp_path = temp.name

    try:
        recognizer.write(temp_path)

        with open(temp_path, "rb") as file:
            model_data = base64.b64encode(
                file.read()
            ).decode("utf-8")

        return model_data

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def load_recognizer(model_data):
    """Load a stored LBPH model."""

    raw_data = base64.b64decode(model_data)

    with tempfile.NamedTemporaryFile(
        suffix=".yml", delete=False
    ) as temp:
        temp.write(raw_data)
        temp_path = temp.name

    try:
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(temp_path)
        return recognizer

    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def verify_face(model_data, image_bytes, threshold=40):
    """Compare a detected face with the enrolled LBPH model."""

    face = extract_face(image_bytes)
    recognizer = load_recognizer(model_data)

    label, confidence = recognizer.predict(face)

    return {
        "matched": bool(label == 0 and confidence <= threshold),
        "confidence": round(float(confidence), 2)
    }
