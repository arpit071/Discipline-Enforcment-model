import cv2
import pickle
from utils.detection import detect_faces
from utils.recognition import recognize_face

# Load database
with open("data/embeddings.pkl", "rb") as f:
    database = pickle.load(f)

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Camera not accessible")
    exit()

frame_count = 0
last_name = ""  # avoid repeated prints
RECOGNITION_INTERVAL = 2 # control DeepFace calls

while True:
    ret, frame = cap.read()

    if not ret:
        print("Error: Failed to capture frame")
        break

    frame = cv2.resize(frame, (640, 480))
    frame_count += 1

    faces = detect_faces(frame)

    # for face, (x1, y1, x2, y2) in faces:

    #     # 🔥 Run recognition less frequently (IMPORTANT)
    #     if frame_count % RECOGNITION_INTERVAL == 0:
    #         name = recognize_face(face, database)
    #     else:
    #         name = "..."

    #     # 🔥 Print only when a new person is detected
    #     if name != "Unknown" and name != "..." and name != last_name:
    #         print("Detected:", name)
    #         last_name = name

    #     # Draw bounding box
    #     cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

    #     # Show name
    #     cv2.putText(frame, name, (x1, y1 - 10),
    #                 cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
    
    for face, (x1, y1, x2, y2), conf in faces:

        if frame_count % RECOGNITION_INTERVAL == 0:
            name, confidence = recognize_face(face, database)
        else:
            name, confidence = "...", 0

        # Print
        if name != "Unknown" and name != "..." and name != last_name:
            print(f"Detected: {name} ({confidence:.2f})")
            last_name = name

        # 🔥 Display text with confidence
        label = f"{name} ({confidence:.2f})"

        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2) 

    cv2.imshow("Attendance System", frame)

    # Exit key
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
