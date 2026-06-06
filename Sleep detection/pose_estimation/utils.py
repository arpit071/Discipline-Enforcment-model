# utils.py

def get_fake_landmarks(x, y, w, h):
    """
    Approximate 5 face landmarks from bounding box
    """

    left_eye = (x + int(0.3 * w), y + int(0.35 * h))
    right_eye = (x + int(0.7 * w), y + int(0.35 * h))
    nose = (x + int(0.5 * w), y + int(0.55 * h))
    left_mouth = (x + int(0.35 * w), y + int(0.75 * h))
    right_mouth = (x + int(0.65 * w), y + int(0.75 * h))

    return [left_eye, right_eye, nose, left_mouth, right_mouth]