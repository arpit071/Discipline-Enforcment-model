import streamlit as st
import cv2
import numpy as np
import time
import os
import torch
import yaml

from ultralytics import YOLO
from facenet_pytorch import InceptionResnetV1, MTCNN
from sklearn.metrics.pairwise import cosine_similarity
from deep_sort_realtime.deepsort_tracker import DeepSort

# ---------------- CONFIG ----------------
st.set_page_config(layout="wide")
st.title("🧠 AI Sleep Monitoring System (CPU Optimized)")

DEVICE = torch.device('cpu')
REID_THRESHOLD = 0.5
ANGLE_THRESHOLD = 20
SLEEP_TIME = 5
EMA_ALPHA = 0.3

# ---------------- LOAD MODELS ----------------
@st.cache_resource
def load_models():
    detect_model = YOLO("yolov8n.pt")
    pose_model = YOLO("yolov8n-pose.pt")
    detect_model.to("cpu")
    pose_model.to("cpu")

    facenet = InceptionResnetV1(pretrained='vggface2').eval().to(DEVICE)
    mtcnn = MTCNN(keep_all=False, device=DEVICE)

    tracker = DeepSort(max_age=30)

    return detect_model, pose_model, facenet, mtcnn, tracker

detect_model, pose_model, facenet, mtcnn, tracker = load_models()

# ---------------- DATABASE (CACHED) ----------------
@st.cache_data
def load_database():
    db = {}
    os.makedirs("database", exist_ok=True)

    for person in os.listdir("database"):
        path = os.path.join("database", person)
        emb_file = os.path.join(path, "embedding.npy")

        if os.path.exists(emb_file):
            db[person] = np.load(emb_file)
        else:
            feats = []
            for img_file in os.listdir(path):
                img_path = os.path.join(path, img_file)
                img = cv2.imread(img_path)
                if img is None:
                    continue

                face = mtcnn(img)
                if face is None:
                    continue

                with torch.no_grad():
                    emb = facenet(face.unsqueeze(0)).cpu().numpy()[0]
                    feats.append(emb)

            if feats:
                mean_emb = np.mean(feats, axis=0)
                db[person] = mean_emb
                np.save(emb_file, mean_emb)

    st.success(f"Database Loaded: {len(db)} persons")
    return db

database = load_database()

# ---------------- MATCH ----------------
def match_person(feature):
    best_name = "Unknown"
    best_score = 0

    for name, db_feat in database.items():
        score = cosine_similarity([feature], [db_feat])[0][0]
        if score > best_score:
            best_score = score
            best_name = name

    if best_score > REID_THRESHOLD:
        return best_name, float(best_score)
    return "Unknown", float(best_score)

# ---------------- EMA ----------------
def update_ema(prev, new):
    if prev is None:
        return new
    return EMA_ALPHA * new + (1 - EMA_ALPHA) * prev

# ---------------- TRACK STATE ----------------
track_states = {}

def update_state(track_id, name, angle, t):
    if track_id not in track_states:
        track_states[track_id] = {
            "name": name,
            "state": "Awake",
            "start": None,
            "last": t,
            "sleep": 0,
            "angle_ema": None
        }

    info = track_states[track_id]

    # EMA smoothing
    info["angle_ema"] = update_ema(info["angle_ema"], angle)

    dt = t - info["last"]
    info["last"] = t

    if info["angle_ema"] > ANGLE_THRESHOLD:
        if info["start"] is None:
            info["start"] = t

        if t - info["start"] > SLEEP_TIME:
            info["state"] = "SLEEPING"
            info["sleep"] += dt
        else:
            info["state"] = "Head Down"
    else:
        info["state"] = "Awake"
        info["start"] = None

    return info

# ----------------NMS Filter --------------------

def filter_boxes(detections, iou_threshold=0.5):
    if len(detections) == 0:
        return []

    boxes = np.array([d[0] for d in detections])  # [x, y, w, h]
    scores = np.array([d[1] for d in detections])

    x1 = boxes[:,0]
    y1 = boxes[:,1]
    x2 = x1 + boxes[:,2]
    y2 = y1 + boxes[:,3]

    areas = (x2 - x1) * (y2 - y1)
    order = scores.argsort()[::-1]

    keep = []

    while order.size > 0:
        i = order[0]
        keep.append(detections[i])

        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])

        w = np.maximum(0, xx2 - xx1)
        h = np.maximum(0, yy2 - yy1)
        inter = w * h

        iou = inter / (areas[i] + areas[order[1:]] - inter)

        inds = np.where(iou < iou_threshold)[0]
        order = order[inds + 1]

    return keep

# ---------------- PROCESS FRAME ----------------
def process_frame(frame, t):
    detections_yaml = []

    # ---------------- YOLO PERSON DETECTION ONLY ----------------
    res = detect_model(frame)[0]
    detections = []

    for box, conf, cls in zip(res.boxes.xyxy, res.boxes.conf, res.boxes.cls):
        if int(cls) == 0 and conf > 0.4:   # STRICT PERSON FILTER
            x1, y1, x2, y2 = map(int, box)

            # Avoid huge false boxes
            if (x2 - x1) < 50 or (y2 - y1) < 50:
                continue

            # Shrink box (VERY IMPORTANT FIX)
            w = x2 - x1
            h = y2 - y1

            shrink_factor = 0.75   # try 0.7–0.85 if needed

            new_w = int(w * shrink_factor)
            new_h = int(h * shrink_factor)

            cx = x1 + w // 2
            cy = y1 + h // 2

            x1_new = cx - new_w // 2
            y1_new = cy - new_h // 2

            detections.append(([x1_new, y1_new, new_w, new_h], float(conf), "person"))
            
    detections = filter_boxes(detections)

    tracks = tracker.update_tracks(detections, frame=frame)

    # ---------------- POSE ----------------
    pose_res = pose_model(frame)[0]
    keypoints_list = pose_res.keypoints.xy if pose_res.keypoints is not None else []

    for track in tracks:
        if not track.is_confirmed():
            continue

        track_id = track.track_id
        l, t_, w, h = map(int, track.to_ltrb())
        x1, y1, x2, y2 = l, t_, l+w, t_+h

        person_crop = frame[y1:y2, x1:x2]
        if person_crop.size == 0:
            continue

        # ---------------- FACE CROP (IMPORTANT FIX) ----------------
        face = None

        try:
    # Skip very small crops (IMPORTANT)
            if person_crop.shape[0] > 60 and person_crop.shape[1] > 60:
                face = mtcnn(person_crop)
        except:
            face = None

        if face is not None:
            try:
                with torch.no_grad():
                    emb = facenet(face.unsqueeze(0)).cpu().numpy()[0]

                name, score = match_person(emb)

                # Convert face tensor → image (SAFE)
                face_img = face.permute(1,2,0).cpu().numpy()
                face_img = (face_img * 255).astype(np.uint8)

            except:
                name, score = "Unknown", 0.0
                face_img = None
        else:
            name, score = "Unknown", 0.0
            face_img = None
        # ---------------- ANGLE ----------------
        angle = 0
        if len(keypoints_list) > 0:
            kp = keypoints_list[0]
            nose, ls, rs = kp[0], kp[5], kp[6]

            if nose[0] != 0:
                center = ((ls[0]+rs[0])/2, (ls[1]+rs[1])/2)
                angle = abs(np.degrees(np.arctan2(
                    nose[0]-center[0],
                    center[1]-nose[1]
                )))

        info = update_state(track_id, name, angle, t)

        # ---------------- DRAW ONLY PERSON BOX ----------------
        cv2.rectangle(frame, (x1,y1), (x2,y2), (0,255,0), 2)

        # SHOW NAME + CONFIDENCE
        cv2.putText(frame,
                    f"ID:{track_id} {name} ({score:.2f}) {info['state']}",
                    (x1, y1-10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0,0,255),
                    2)

        # ---------------- OPTIONAL FACE DISPLAY ----------------
        if face_img is not None:
            h_face, w_face, _ = face_img.shape
            frame[0:h_face, 0:w_face] = face_img  # top-left overlay

        detections_yaml.append({
            "track_id": int(track_id),
            "person": name,
            "confidence": float(score),
            "state": info["state"],
            "angle": float(angle),
            "timestamp": float(t)
        })

    return frame, detections_yaml
# ---------------- MODES ----------------
mode = st.radio("Mode", ["Camera", "Video", "Frames"])

# =========================================================
# CAMERA
# =========================================================
if mode == "Camera":
    if st.button("Start Camera"):
        cap = cv2.VideoCapture(0)
        frame_box = st.empty()
        yaml_data = []

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            t = time.time()
            frame, det = process_frame(frame, t)
            yaml_data.append({"time": t, "detections": det})

            frame_box.image(frame, channels="BGR")

        cap.release()

        with open("output.yaml","w") as f:
            yaml.dump(yaml_data, f)

# =========================================================
# VIDEO
# =========================================================
elif mode == "Video":
    video_file = st.file_uploader("Upload Video")

    if video_file:
        tfile = open("temp.mp4", "wb")
        tfile.write(video_file.read())

        cap = cv2.VideoCapture("temp.mp4")
        frame_box = st.empty()
        yaml_data = []

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            t = time.time()
            frame, det = process_frame(frame, t)
            yaml_data.append({"time": t, "detections": det})

            frame_box.image(frame, channels="BGR")

        cap.release()

        with open("video.yaml","w") as f:
            yaml.dump(yaml_data, f)

# =========================================================
# FRAMES (FIXED UPLOAD ISSUE)
# =========================================================
elif mode == "Frames":

    uploaded = st.file_uploader(
        "Upload Frames",
        accept_multiple_files=True
    )

    if uploaded:
        uploaded = sorted(uploaded, key=lambda x: x.name)

        st.success(f"Uploaded: {len(uploaded)} frames")

        progress = st.progress(0)
        status = st.empty()
        frame_box = st.empty()

        yaml_data = []

        for i, file in enumerate(uploaded):
            file.seek(0)
            arr = np.asarray(bytearray(file.read()), dtype=np.uint8)
            frame = cv2.imdecode(arr, 1)

            if frame is None:
                continue

            frame = cv2.resize(frame, (640,480))
            t = time.time()

            frame, det = process_frame(frame, t)
            yaml_data.append({"frame": file.name, "detections": det})

            frame_box.image(frame, channels="BGR")

            progress.progress(int((i+1)/len(uploaded)*100))
            status.text(f"{i+1}/{len(uploaded)} frames processed")

        with open("frames.yaml","w") as f:
            yaml.dump(yaml_data, f)

        st.success("Done")