import streamlit as st
import cv2
import numpy as np
import time
import pandas as pd
from ultralytics import YOLO

# -------- PAGE CONFIG --------
st.set_page_config(layout="wide")
st.title("😴 Multi-Person Sleep Detection Dashboard")

# -------- LOAD MODEL --------
model = YOLO("yolov8n-pose.pt")

# -------- SETTINGS --------
ANGLE_THRESHOLD = 20
SLEEP_TIME = 5

# -------- STATE --------
persons = {}

def calculate_angle(a, b):
    dx = b[0] - a[0]
    dy = a[1] - b[1]
    return abs(np.degrees(np.arctan2(dx, dy)))

# -------- STREAM --------
run = st.checkbox("Start Camera")

FRAME_WINDOW = st.image([])
table_placeholder = st.empty()

cap = cv2.VideoCapture(0)

last_update = time.time()

while run:
    ret, frame = cap.read()
    if not ret:
        st.write("Camera error")
        break

    current_time = time.time()
    detected_ids = []

    results = model.track(frame, persist=True, verbose=False)

    for r in results:

        if r.keypoints is None or r.boxes is None:
            continue

        keypoints = r.keypoints.xy
        boxes = r.boxes.xyxy
        ids = r.boxes.id

        if ids is None:
            continue

        for i in range(len(ids)):

            track_id = int(ids[i])
            pid = f"Person {track_id}"
            detected_ids.append(pid)

            if pid not in persons:
                persons[pid] = {
                    "state": "Awake",
                    "sleep_time": 0,
                    "not_in_frame_time": 0,
                    "last_seen": current_time,
                    "counter_start": None,
                    "last_update": current_time
                }

            info = persons[pid]
            person = keypoints[i]

            nose = person[0]
            l_sh = person[5]
            r_sh = person[6]

            if nose[0] == 0 or l_sh[0] == 0 or r_sh[0] == 0:
                continue

            if nose[1] > l_sh[1] or nose[1] > r_sh[1]:
                continue

            nose_pt = (int(nose[0]), int(nose[1]))
            l_sh_pt = (int(l_sh[0]), int(l_sh[1]))
            r_sh_pt = (int(r_sh[0]), int(r_sh[1]))

            center_sh = (
                (l_sh_pt[0] + r_sh_pt[0]) // 2,
                (l_sh_pt[1] + r_sh_pt[1]) // 2
            )

            if center_sh[1] < frame.shape[0] * 0.3:
                continue

            angle = calculate_angle(center_sh, nose_pt)

            dt = current_time - info["last_update"]
            info["last_update"] = current_time
            info["last_seen"] = current_time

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
                info["counter_start"] = None
                info["state"] = "Awake"

            # DRAW
            x1, y1, x2, y2 = map(int, boxes[i])

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)

            cv2.putText(frame, f"{pid}: {info['state']}",
                        (x1, y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,255), 2)

    # -------- NOT IN FRAME --------
    for pid, info in persons.items():
        if pid not in detected_ids:
            dt = current_time - info["last_update"]
            info["not_in_frame_time"] += dt
            info["last_update"] = current_time

    # -------- DISPLAY FRAME --------
    FRAME_WINDOW.image(frame, channels="BGR")

    # -------- DISPLAY TABLE --------
    data = []
    for pid, info in persons.items():
        data.append({
            "Person": pid,
            "State": info["state"],
            "Sleep Time (s)": int(info["sleep_time"]),
            "Not In Frame (s)": int(info["not_in_frame_time"])
        })

    df = pd.DataFrame(data)
    table_placeholder.dataframe(df)

cap.release()