
import cv2
import time
import math
import mediapipe as mp

from collections import deque
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class DriveGuardProcessor:

    def __init__(self):

        model_path = "models/face_landmarker.task"

        base_options = python.BaseOptions(
            model_asset_path=model_path
        )

        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.VIDEO,
            num_faces=1,
            output_face_blendshapes=True
        )

        self.landmarker = vision.FaceLandmarker.create_from_options(
            options
        )

        self.last_timestamp_ms = 0

        # EAR settings
        self.EAR_THRESHOLD = 0.21
        self.BLINK_THRESHOLD = 0.65

        self.eye_closed_start_time = None

        # MAR settings
        self.MAR_THRESHOLD = 0.60

        # PERCLOS settings
        self.PERCLOS_WINDOW = 60
        self.perclos_samples = deque()
        self.last_frame_time = None

        print("MediaPipe model loaded successfully!")

    # --------------------------------
    # PROCESS CAMERA FRAME
    # --------------------------------

    def process_frame(self, frame):

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        timestamp_ms = time.monotonic_ns() // 1_000_000

        if timestamp_ms <= self.last_timestamp_ms:
            timestamp_ms = self.last_timestamp_ms + 1

        self.last_timestamp_ms = timestamp_ms

        results = self.landmarker.detect_for_video(
            mp_image,
            timestamp_ms
        )

        if results.face_landmarks:

            for point in results.face_landmarks[0]:

                h, w, _ = frame.shape

                x = int(point.x * w)
                y = int(point.y * h)

                cv2.circle(
                    frame,
                    (x, y),
                    1,
                    (0, 255, 0),
                    -1
                )

            cv2.putText(
                frame,
                "FACE DETECTED",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

        else:

            cv2.putText(
                frame,
                "NO FACE DETECTED",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 0, 255),
                2
            )

        return frame, results

    # --------------------------------
    # EXTRACT EYE DATA
    # --------------------------------

    def extract_eye_data(self, results):

        eye_data = {
            "left_eye": [],
            "right_eye": [],
            "eyeBlinkLeft": 0.0,
            "eyeBlinkRight": 0.0
        }

        if results.face_landmarks:

            landmarks = results.face_landmarks[0]

            left_eye_indices = [
                362, 385, 387, 263, 373, 380
            ]

            right_eye_indices = [
                33, 160, 158, 133, 153, 144
            ]

            for index in left_eye_indices:

                point = landmarks[index]

                eye_data["left_eye"].append(
                    (point.x, point.y)
                )

            for index in right_eye_indices:

                point = landmarks[index]

                eye_data["right_eye"].append(
                    (point.x, point.y)
                )

        if results.face_blendshapes:

            blendshapes = results.face_blendshapes[0]

            for category in blendshapes:

                if category.category_name == "eyeBlinkLeft":

                    eye_data["eyeBlinkLeft"] = category.score

                elif category.category_name == "eyeBlinkRight":

                    eye_data["eyeBlinkRight"] = category.score

        return eye_data

    # --------------------------------
    # CALCULATE EAR
    # --------------------------------

    def calculate_ear(self, eye_points):

        if len(eye_points) != 6:
            return 0.0

        d1 = math.dist(
            eye_points[1],
            eye_points[5]
        )

        d2 = math.dist(
            eye_points[2],
            eye_points[4]
        )

        d3 = math.dist(
            eye_points[0],
            eye_points[3]
        )

        if d3 == 0:
            return 0.0

        return (d1 + d2) / (2 * d3)

    # --------------------------------
    # CALCULATE BOTH EYES EAR
    # --------------------------------

    def calculate_both_eyes_ear(self, eye_data):

        left_ear = self.calculate_ear(
            eye_data["left_eye"]
        )

        right_ear = self.calculate_ear(
            eye_data["right_eye"]
        )

        average_ear = (left_ear + right_ear) / 2

        return left_ear, right_ear, average_ear

    # --------------------------------
    # DETECT EYE CLOSED
    # --------------------------------

    def detect_eye_closed(self, average_ear, eye_data):

        blendshape_closed = (
            eye_data["eyeBlinkLeft"] > self.BLINK_THRESHOLD
            and
            eye_data["eyeBlinkRight"] > self.BLINK_THRESHOLD
        )

        eye_closed = (
            average_ear < self.EAR_THRESHOLD
            or blendshape_closed
        )

        return eye_closed

    # --------------------------------
    # CLOSURE DURATION
    # --------------------------------

    def calculate_closure_duration(self, eye_closed):

        current_time = time.monotonic()

        if eye_closed:

            if self.eye_closed_start_time is None:

                self.eye_closed_start_time = current_time

            duration = (
                current_time - self.eye_closed_start_time
            )

        else:

            self.eye_closed_start_time = None
            duration = 0.0

        return duration

    # --------------------------------
    # CALCULATE MAR / YAWNING
    # --------------------------------

    def calculate_mar(self, results):

        if not results.face_landmarks:

            return None, False

        landmarks = results.face_landmarks[0]

        upper_lip = landmarks[13]
        lower_lip = landmarks[14]

        left_mouth = landmarks[78]
        right_mouth = landmarks[308]

        vertical_distance = math.dist(
            (upper_lip.x, upper_lip.y),
            (lower_lip.x, lower_lip.y)
        )

        horizontal_distance = math.dist(
            (left_mouth.x, left_mouth.y),
            (right_mouth.x, right_mouth.y)
        )

        if horizontal_distance == 0:

            return 0.0, False

        mar = vertical_distance / horizontal_distance

        possible_yawning = mar > self.MAR_THRESHOLD

        return mar, possible_yawning

    # --------------------------------
    # CALCULATE PERCLOS
    # --------------------------------

    def calculate_perclos(self, eye_closed):

        current_time = time.monotonic()

        if self.last_frame_time is None:

            dt = 0.0

        else:

            dt = current_time - self.last_frame_time
            dt = min(max(dt, 0.0), 0.2)

        self.last_frame_time = current_time

        self.perclos_samples.append(
            (current_time, dt, eye_closed)
        )

        cutoff_time = current_time - self.PERCLOS_WINDOW

        while (
            self.perclos_samples
            and self.perclos_samples[0][0] < cutoff_time
        ):

            self.perclos_samples.popleft()

        total_time = sum(
            sample[1] for sample in self.perclos_samples
        )

        closed_time = sum(
            sample[1]
            for sample in self.perclos_samples
            if sample[2]
        )

        if total_time == 0:

            return 0.0

        perclos = (closed_time / total_time) * 100

        return perclos

    # --------------------------------
    # HANDLE NO FACE
    # --------------------------------

    def handle_no_face(self):

        self.eye_closed_start_time = None
        self.last_frame_time = None
        self.perclos_samples.clear()

    # --------------------------------
    # CALCULATE ALL METRICS
    # --------------------------------

    def calculate_all_metrics(self, results):

        if not results.face_landmarks:

            self.handle_no_face()

            return {
                "left_ear": None,
                "right_ear": None,
                "average_ear": None,
                "eye_closed": False,
                "closure_duration": 0.0,
                "mar": None,
                "possible_yawning": False,
                "perclos": 0.0
            }

        eye_data = self.extract_eye_data(results)

        left_ear, right_ear, average_ear = (
            self.calculate_both_eyes_ear(eye_data)
        )

        eye_closed = self.detect_eye_closed(
            average_ear,
            eye_data
        )

        closure_duration = self.calculate_closure_duration(
            eye_closed
        )

        mar, possible_yawning = self.calculate_mar(results)

        perclos = self.calculate_perclos(eye_closed)

        return {
            "left_ear": left_ear,
            "right_ear": right_ear,
            "average_ear": average_ear,
            "eye_closed": eye_closed,
            "closure_duration": closure_duration,
            "mar": mar,
            "possible_yawning": possible_yawning,
            "perclos": perclos
        }

    # --------------------------------
    # CLOSE MODEL
    # --------------------------------

    def close(self):

        self.landmarker.close()
