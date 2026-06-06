# import cv2
# import numpy as np
# import time
# from ultralytics import YOLO

# # Load YOLO Pose model
# model = YOLO("yolov8n-pose.pt")

# cap = cv2.VideoCapture(0)

# # -------- SETTINGS --------
# ANGLE_THRESHOLD = 20     # head down angle
# SLEEP_TIME = 5          # seconds before sleep detection

# # -------- STATE --------
# counter_start = None
# state = "Awake"


# def calculate_angle(a, b):
#     """
#     Angle between vertical and line (shoulder -> nose)
#     """
#     dx = b[0] - a[0]
#     dy = a[1] - b[1]   # invert axis

#     angle = np.degrees(np.arctan2(dx, dy))
#     return abs(angle)


# while True:
#     ret, frame = cap.read()
#     if not ret:
#         break

#     status = state  # keep previous state by default

#     # YOLO Pose inference
#     results = model(frame, verbose=False)

#     for r in results:

#         if r.keypoints is None:
#             continue

#         for person in r.keypoints.xy:

#             # COCO keypoints
#             nose = person[0]
#             l_sh = person[5]
#             r_sh = person[6]

#             # Skip if invalid
#             if nose[0] == 0 or l_sh[0] == 0 or r_sh[0] == 0:
#                 continue

#             nose_pt = (int(nose[0]), int(nose[1]))
#             l_sh_pt = (int(l_sh[0]), int(l_sh[1]))
#             r_sh_pt = (int(r_sh[0]), int(r_sh[1]))

#             # Shoulder center
#             center_sh = (
#                 (l_sh_pt[0] + r_sh_pt[0]) // 2,
#                 (l_sh_pt[1] + r_sh_pt[1]) // 2
#             )

#             # Calculate angle
#             angle = calculate_angle(center_sh, nose_pt)

#             # -------- MAIN LOGIC --------
#             if angle > ANGLE_THRESHOLD:

#                 # Start timer if not started
#                 if counter_start is None:
#                     counter_start = time.time()

#                 elapsed = time.time() - counter_start

#                 if elapsed < SLEEP_TIME:
#                     state = f"Head Down ({int(elapsed)}s)"
#                 else:
#                     state = "SLEEPING !!!"

#             else:
#                 # Reset when head comes back
#                 counter_start = None
#                 state = "Awake"

#             status = state

#             # -------- DRAW --------
#             cv2.circle(frame, nose_pt, 5, (0, 0, 255), -1)
#             cv2.circle(frame, center_sh, 5, (255, 0, 0), -1)
#             cv2.line(frame, nose_pt, center_sh, (0, 255, 0), 2)

#             cv2.putText(frame, f"Angle: {angle:.1f}", (30, 100),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)

#             if counter_start:
#                 cv2.putText(frame, f"Time: {int(time.time()-counter_start)}s",
#                             (30, 130),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)

#             break  # only first person

#     # -------- STATUS DISPLAY --------
#     cv2.putText(frame, status, (30, 50),
#                 cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)

#     cv2.imshow("Sleep Detection (YOLO Pose)", frame)

#     if cv2.waitKey(1) & 0xFF == 27:
#         break

# cap.release()
# cv2.destroyAllWindows()







# import cv2
# import numpy as np
# import time
# import pandas as pd
# import os
# from ultralytics import YOLO

# # -------- LOAD MODEL --------
# model = YOLO("yolov8n-pose.pt")
# cap = cv2.VideoCapture(0)

# # -------- SETTINGS --------
# ANGLE_THRESHOLD = 20
# SLEEP_TIME = 5

# CONF_THRESHOLD = 0.6
# MIN_HEIGHT = 120

# EXCEL_FILE = "sleep_data.xlsx"
# EXCEL_UPDATE_INTERVAL = 10  # safer interval

# # -------- RESET EXCEL FILE --------
# df = pd.DataFrame(columns=["Person", "Sleep Time (s)", "Not In Frame Time (s)"])
# df.to_excel(EXCEL_FILE, index=False)

# # -------- STATE --------
# persons = {}
# last_excel_update = 0


# def calculate_angle(a, b):
#     dx = b[0] - a[0]
#     dy = a[1] - b[1]
#     angle = np.degrees(np.arctan2(dx, dy))
#     return abs(angle)


# def update_excel():
#     data = []
#     for pid, info in persons.items():
#         data.append({
#             "Person": pid,
#             "Sleep Time (s)": int(info["sleep_time"]),
#             "Not In Frame Time (s)": int(info["not_in_frame_time"])
#         })

#     df = pd.DataFrame(data)

#     temp_file = "temp_sleep_data.xlsx"

#     # Write safely to temp file
#     df.to_excel(temp_file, index=False)

#     # Atomic replace (prevents corruption)
#     os.replace(temp_file, EXCEL_FILE)


# # -------- MAIN LOOP --------
# while True:
#     ret, frame = cap.read()
#     if not ret:
#         break

#     current_time = time.time()
#     detected_ids = []

#     results = model(frame, verbose=False)

#     for r in results:

#         if r.keypoints is None or r.boxes is None:
#             continue

#         for i, person in enumerate(r.keypoints.xy):

#             # -------- CONFIDENCE FILTER --------
#             conf = float(r.boxes.conf[i])
#             if conf < CONF_THRESHOLD:
#                 continue

#             # -------- BOUNDING BOX FILTER --------
#             x1, y1, x2, y2 = r.boxes.xyxy[i]
#             width = x2 - x1
#             height = y2 - y1

#             if height < MIN_HEIGHT:
#                 continue

#             # -------- KEYPOINTS --------
#             nose = person[0]
#             l_sh = person[5]
#             r_sh = person[6]

#             if nose[0] == 0 or l_sh[0] == 0 or r_sh[0] == 0:
#                 continue

#             # -------- HUMAN STRUCTURE CHECK --------
#             if nose[1] > l_sh[1] or nose[1] > r_sh[1]:
#                 continue

#             nose_pt = (int(nose[0]), int(nose[1]))
#             l_sh_pt = (int(l_sh[0]), int(l_sh[1]))
#             r_sh_pt = (int(r_sh[0]), int(r_sh[1]))

#             center_sh = (
#                 (l_sh_pt[0] + r_sh_pt[0]) // 2,
#                 (l_sh_pt[1] + r_sh_pt[1]) // 2
#             )

#             # -------- IGNORE CEILING AREA --------
#             frame_h = frame.shape[0]
#             if center_sh[1] < frame_h * 0.3:
#                 continue

#             # -------- VALID PERSON --------
#             pid = f"Person {i+1}"
#             detected_ids.append(pid)

#             if pid not in persons:
#                 persons[pid] = {
#                     "state": "Awake",
#                     "sleep_time": 0,
#                     "not_in_frame_time": 0,
#                     "last_seen": current_time,
#                     "counter_start": None,
#                     "last_update": current_time
#                 }

#             info = persons[pid]

#             # -------- ANGLE --------
#             angle = calculate_angle(center_sh, nose_pt)

#             dt = current_time - info["last_update"]
#             info["last_update"] = current_time
#             info["last_seen"] = current_time

#             # -------- SLEEP LOGIC --------
#             if angle > ANGLE_THRESHOLD:

#                 if info["counter_start"] is None:
#                     info["counter_start"] = current_time

#                 elapsed = current_time - info["counter_start"]

#                 if elapsed >= SLEEP_TIME:
#                     info["state"] = "SLEEPING"
#                     info["sleep_time"] += dt
#                 else:
#                     info["state"] = f"Head Down ({int(elapsed)}s)"

#             else:
#                 info["counter_start"] = None
#                 info["state"] = "Awake"

#             # -------- DRAW --------
#             cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)

#             cv2.putText(frame, f"{pid}: {info['state']}",
#                         (int(x1), int(y1) - 10),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

#     # -------- NOT IN FRAME --------
#     for pid, info in persons.items():
#         if pid not in detected_ids:
#             dt = current_time - info["last_update"]
#             info["not_in_frame_time"] += dt
#             info["last_update"] = current_time

#     # -------- UPDATE EXCEL --------
#     if time.time() - last_excel_update > EXCEL_UPDATE_INTERVAL:
#         update_excel()
#         last_excel_update = time.time()

#     cv2.imshow("Sleep Detection (Stable Version)", frame)

#     if cv2.waitKey(1) & 0xFF == 27:
#         break

# # Final save before exit
# update_excel()

# cap.release()
# cv2.destroyAllWindows()





import cv2
import numpy as np
import time
import pandas as pd
import os
import torch
import torchvision.transforms as T
from torchvision.models import resnet18
from ultralytics import YOLO
from deep_sort_realtime.deepsort_tracker import DeepSort
from sklearn.metrics.pairwise import cosine_similarity

# -------- LOAD MODELS --------
detect_model = YOLO("yolov8n.pt")
pose_model = YOLO("yolov8n-pose.pt")

tracker = DeepSort(
    max_age=100,
    n_init=2,
    max_cosine_distance=0.3,
    nn_budget=100
)

# -------- RE-ID MODEL (RESNET18) --------
device = "cuda" if torch.cuda.is_available() else "cpu"

reid_model = resnet18(pretrained=True)
reid_model.fc = torch.nn.Identity()
reid_model = reid_model.to(device)
reid_model.eval()

transform = T.Compose([
    T.ToPILImage(),
    T.Resize((128, 64)),
    T.ToTensor(),
])

# -------- CAMERA --------
cap = cv2.VideoCapture(0)

# -------- SETTINGS --------
ANGLE_THRESHOLD = 20
SLEEP_TIME = 5
REID_THRESHOLD = 0.8

EXCEL_FILE = "sleep_data.xlsx"
EXCEL_UPDATE_INTERVAL = 10

# -------- RESET EXCEL --------
df = pd.DataFrame(columns=["Person ID", "Sleep Time (s)", "Not In Frame Time (s)"])
df.to_excel(EXCEL_FILE, index=False)

# -------- STATE --------
persons = {}
reid_memory = {}
person_counter = 0
last_excel_update = 0


# -------- FUNCTIONS --------
def calculate_angle(a, b):
    dx = b[0] - a[0]
    dy = a[1] - b[1]
    return abs(np.degrees(np.arctan2(dx, dy)))


def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    inter = max(0, xB - xA) * max(0, yB - yA)
    areaA = (boxA[2]-boxA[0]) * (boxA[3]-boxA[1])
    areaB = (boxB[2]-boxB[0]) * (boxB[3]-boxB[1])

    if areaA + areaB - inter == 0:
        return 0

    return inter / (areaA + areaB - inter)


def extract_feature(frame, box):
    x1, y1, x2, y2 = map(int, box)

    crop = frame[y1:y2, x1:x2]
    if crop.size == 0:
        return None

    img = transform(crop).unsqueeze(0).to(device)

    with torch.no_grad():
        feat = reid_model(img)

    feat = feat.cpu().numpy().flatten()
    feat = feat / np.linalg.norm(feat)
    return feat


def match_reid(feature):
    best_id = None
    best_score = 0

    for pid, stored_feat in reid_memory.items():
        score = cosine_similarity([feature], [stored_feat])[0][0]

        if score > best_score:
            best_score = score
            best_id = pid

    if best_score > REID_THRESHOLD:
        return best_id

    return None


def update_excel():
    data = []
    for pid, info in persons.items():
        data.append({
            "Person ID": pid,
            "Sleep Time (s)": int(info["sleep_time"]),
            "Not In Frame Time (s)": int(info["not_in_frame_time"])
        })

    df = pd.DataFrame(data)
    temp_file = "temp.xlsx"
    df.to_excel(temp_file, index=False)
    os.replace(temp_file, EXCEL_FILE)


# -------- MAIN LOOP --------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.resize(frame, (640, 480))
    current_time = time.time()
    detected_ids = []

    # -------- DETECTION --------
    results = detect_model(frame, verbose=False)[0]

    detections = []

    for box, conf, cls in zip(results.boxes.xyxy,
                              results.boxes.conf,
                              results.boxes.cls):

        if int(cls) != 0 or float(conf) < 0.5:
            continue

        x1, y1, x2, y2 = map(int, box)
        detections.append(([x1, y1, x2-x1, y2-y1], float(conf), 'person'))

    # -------- TRACKING --------
    tracks = tracker.update_tracks(detections, frame=frame)

    # -------- POSE --------
    pose_results = pose_model(frame, verbose=False)[0]
    pose_boxes = pose_results.boxes.xyxy if pose_results.boxes else []
    pose_kp = pose_results.keypoints.xy if pose_results.keypoints else []

    for track in tracks:

        if not track.is_confirmed():
            continue

        l, t, w, h = map(int, track.to_ltrb())
        box_track = [l, t, l+w, t+h]

        # -------- RE-ID --------
        feature = extract_feature(frame, box_track)
        if feature is None:
            continue

        pid = match_reid(feature)

        if pid is None:
            person_counter += 1
            pid = f"Person {person_counter}"

        reid_memory[pid] = feature
        detected_ids.append(pid)

        # -------- INIT --------
        if pid not in persons:
            persons[pid] = {
                "state": "Awake",
                "sleep_time": 0,
                "not_in_frame_time": 0,
                "last_update": current_time,
                "counter_start": None
            }

        info = persons[pid]

        # -------- POSE MATCH --------
        best_match = -1
        best_iou = 0

        for j in range(len(pose_boxes)):
            pb = pose_boxes[j].cpu().numpy()
            score = iou(box_track, pb)

            if score > best_iou:
                best_iou = score
                best_match = j

        if best_match == -1 or best_iou < 0.3:
            continue

        kp = pose_kp[best_match]

        nose = kp[0]
        l_sh = kp[5]
        r_sh = kp[6]

        if nose[0] == 0 or l_sh[0] == 0 or r_sh[0] == 0:
            continue

        center_sh = (
            int((l_sh[0] + r_sh[0]) / 2),
            int((l_sh[1] + r_sh[1]) / 2)
        )

        if center_sh[1] < frame.shape[0] * 0.3:
            continue

        angle = calculate_angle(center_sh, (int(nose[0]), int(nose[1])))

        dt = current_time - info["last_update"]
        info["last_update"] = current_time

        # -------- SLEEP LOGIC --------
        if angle > ANGLE_THRESHOLD:

            if info["counter_start"] is None:
                info["counter_start"] = current_time

            elapsed = current_time - info["counter_start"]

            if elapsed >= SLEEP_TIME:
                info["state"] = "SLEEPING"
                info["sleep_time"] += dt
            else:
                info["state"] = f"Head Down ({int(elapsed)}s)"

        else:
            info["state"] = "Awake"
            info["counter_start"] = None

        # -------- DRAW --------
        cv2.rectangle(frame, (l, t), (l+w, t+h), (0,255,0), 2)
        cv2.putText(frame, f"{pid}: {info['state']}",
                    (l, t-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,255), 2)

    # -------- NOT IN FRAME --------
    for pid, info in persons.items():
        if pid not in detected_ids:
            dt = current_time - info["last_update"]
            info["not_in_frame_time"] += dt
            info["last_update"] = current_time

    # -------- EXCEL --------
    if time.time() - last_excel_update > EXCEL_UPDATE_INTERVAL:
        update_excel()
        last_excel_update = time.time()

    cv2.imshow("FINAL ULTIMATE SYSTEM", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

update_excel()
cap.release()
cv2.destroyAllWindows()