import cv2
from retinaface import RetinaFace

def detect_faces(frame):
    faces = []

    # RetinaFace works directly with BGR (no need to convert)
    detections = RetinaFace.detect_faces(frame)

    # If no faces detected
    if isinstance(detections, dict):

        for key in detections:
            identity = detections[key]

            x1, y1, x2, y2 = identity["facial_area"]
            confidence = identity["score"]

            # Fix boundaries
            x1 = max(0, x1)
            y1 = max(0, y1)
            x2 = max(0, x2)
            y2 = max(0, y2)

            # Crop face
            face = frame[y1:y2, x1:x2]

            # Skip invalid crops
            if face.size == 0:
                continue

            # Append (same format you were using + confidence)
            faces.append((face, (x1, y1, x2, y2), confidence))

    return faces