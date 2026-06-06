# pose_estimator.py

import cv2
import numpy as np

def get_head_pose(landmarks, img_w, img_h):
    """
    Estimate head pose using 5 landmarks
    """

    image_points = np.array(landmarks, dtype="double")

    # 3D face model (approximate)
    model_points = np.array([
        (-30.0, 0.0, -30.0),   # left eye
        (30.0, 0.0, -30.0),    # right eye
        (0.0, 0.0, 0.0),       # nose
        (-25.0, -30.0, -30.0), # left mouth
        (25.0, -30.0, -30.0)   # right mouth
    ])

    focal_length = img_w
    center = (img_w / 2, img_h / 2)

    camera_matrix = np.array([
        [focal_length, 0, center[0]],
        [0, focal_length, center[1]],
        [0, 0, 1]
    ], dtype="double")

    dist_coeffs = np.zeros((4, 1))

    success, rotation_vector, _ = cv2.solvePnP(
    model_points,
    image_points,
    camera_matrix,
    dist_coeffs,
    flags=cv2.SOLVEPNP_EPNP   # 🔥 FIX
)

    if not success:
        return 0, 0, 0

    rmat, _ = cv2.Rodrigues(rotation_vector)
    angles, _, _, _, _, _ = cv2.RQDecomp3x3(rmat)

    pitch, yaw, roll = angles

    return pitch * 360, yaw * 360, roll * 360