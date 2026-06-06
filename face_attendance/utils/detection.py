import cv2
from mtcnn import MTCNN

# Initialize detector once (IMPORTANT)
detector = MTCNN()

def detect_faces(frame):
    faces = []

    # Convert BGR (OpenCV) → RGB (MTCNN expects RGB)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    detections = detector.detect_faces(rgb_frame)

    for det in detections:
        x, y, w, h = det['box']

        # Fix negative coordinates (MTCNN sometimes gives)
        x = max(0, x)
        y = max(0, y)

        x2 = x + w
        y2 = y + h

        # Crop face
        face = frame[y:y2, x:x2]

        # Skip invalid crops
        if face.size == 0:
            continue

        faces.append((face, (x, y, x2, y2)))

    return faces

#####tweaking with paramters : 
# import cv2
# from mtcnn import MTCNN

# detector = MTCNN()

# def detect_faces(frame):
#     faces = []

#     rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

#     detections = detector.detect_faces(
#         rgb_frame,
#         min_face_size=25,
#         threshold_pnet=0.7,
#         threshold_rnet=0.8,
#         threshold_onet=0.9,
#         nms_pnet1=0.5,
#         nms_pnet2=0.7,
#         nms_rnet=0.7,
#         nms_onet=0.7,
#         scale_factor=0.6
#     )

#     for det in detections:
#         x, y, w, h = det['box']
#         confidence = det['confidence']

#         x = max(0, x)
#         y = max(0, y)

#         x2 = x + w
#         y2 = y + h

#         face = frame[y:y2, x:x2]

#         if face.size == 0:
#             continue

#         faces.append((face, (x, y, x2, y2), confidence))

#     return faces