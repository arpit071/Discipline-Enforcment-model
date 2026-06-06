# # # sleep_detector.py

# # import numpy as np
# # from collections import deque
# # import config


# # class SleepDetector:
# #     def __init__(self):
# #         self.pose_buffer = deque(maxlen=config.BUFFER_SIZE)
# #         self.sleep_counter = 0

# #     def update(self, pitch, yaw):

# #         self.pose_buffer.append((pitch, yaw))

# #         if len(self.pose_buffer) < 10:
# #             return "Initializing"

# #         pitches = [p[0] for p in self.pose_buffer]
# #         yaws = [p[1] for p in self.pose_buffer]

# #         pitch_std = np.std(pitches)
# #         yaw_std = np.std(yaws)

# #         # Head Down
# #         if pitch > config.PITCH_DOWN_THRESHOLD:
# #             self.sleep_counter += 1
# #             state = "Head Down"

# #         # Stable (no movement)
# #         elif pitch_std < config.STABLE_STD_THRESHOLD and yaw_std < config.STABLE_STD_THRESHOLD:
# #             self.sleep_counter += 1
# #             state = "Stable"

# #         # Active movement
# #         else:
# #             self.sleep_counter = 0
# #             state = "Active"

# #         # Final Sleep Detection
# #         if self.sleep_counter > config.SLEEP_FRAME_THRESHOLD:
# #             return "SLEEPING !!!"

# #         return state



# # sleep_detector.py

# class SleepDetector:
#     def __init__(self):
#         self.counter = 0

#         self.PITCH_THRESHOLD = 20   # head down angle
#         self.SLEEP_FRAMES = 40      # frames to confirm sleep

#     def update(self, pitch):

#         # Head is down
#         if pitch > self.PITCH_THRESHOLD:
#             self.counter += 1

#             if self.counter < self.SLEEP_FRAMES:
#                 return "Head Down..."

#             else:
#                 return "SLEEPING !!!"

#         # Head is normal
#         else:
#             self.counter = 0
#             return "Awake"



# sleep_detector.py

class SleepDetector:
    def __init__(self):
        # Counter to track how long head stays down
        self.counter = 0

        # Thresholds (you can tune these)
        self.PITCH_THRESHOLD = 20   # degrees (head tilt down)
        self.SLEEP_FRAMES = 40      # number of frames before declaring sleep

    def update(self, pitch):
        """
        Update sleep state based on head pitch
        """

        # Case 1: Head is down
        if pitch > self.PITCH_THRESHOLD:
            self.counter += 1

            if self.counter < self.SLEEP_FRAMES:
                return "Head Down..."

            else:
                return "SLEEPING !!!"

        # Case 2: Head is normal
        else:
            self.counter = 0
            return "Awake"