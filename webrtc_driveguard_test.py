
import streamlit as st
import cv2
import av

from streamlit_webrtc import (
    webrtc_streamer,
    VideoProcessorBase,
)

from driveguard_processor import DriveGuardProcessor
from driveguard_state import FatigueStateManager


# ----------------------------------
# PAGE CONFIGURATION
# ----------------------------------

st.set_page_config(
    page_title="DriveGuard AI - Live Monitoring",
    page_icon="🚌",
    layout="wide",
)

st.title("🚌 DriveGuard AI")
st.subheader("Live Driver Fatigue Detection")

st.write(
    "This page connects your laptop webcam to the "
    "MediaPipe fatigue detection processor."
)


# ----------------------------------
# DRIVEGUARD VIDEO PROCESSOR
# ----------------------------------

class DriveGuardVideoProcessor(VideoProcessorBase):

    def __init__(self):
        self.processor = DriveGuardProcessor()
        self.state_manager = FatigueStateManager()

    def recv(self, frame):

        # Convert WebRTC frame to OpenCV format
        image = frame.to_ndarray(format="bgr24")

        # Process facial landmarks
        annotated_frame, results = self.processor.process_frame(image)

        # Check whether a face is detected
        face_detected = (
            results is not None
            and results.face_landmarks is not None
            and len(results.face_landmarks) > 0
        )

        if face_detected:

            # Calculate fatigue metrics
            metrics = self.processor.calculate_all_metrics(results)

            # Update driver status
            status, state_changed = self.state_manager.update_state(
                True,
                metrics["closure_duration"]
            )

            ear = metrics["average_ear"]
            mar = metrics["mar"]
            perclos = metrics["perclos"]
            closure = metrics["closure_duration"]
            yawn = metrics["possible_yawning"]

        else:

            # Reset measurements when no face is detected
            self.processor.handle_no_face()

            status, state_changed = self.state_manager.update_state(
                False,
                0
            )

            ear = 0
            mar = 0
            perclos = 0
            closure = 0
            yawn = False

        # ----------------------------------
        # STATUS COLORS
        # ----------------------------------

        status_colors = {
            "NORMAL": (0, 255, 0),
            "DROWSY": (0, 165, 255),
            "CRITICAL": (0, 0, 255),
            "NO FACE": (255, 255, 255),
        }

        status_color = status_colors.get(
            status,
            (255, 255, 255)
        )

        # ----------------------------------
        # DISPLAY DRIVER INFORMATION
        # ----------------------------------

        # Driver status
        # Moved down to avoid overlapping existing processor text
        cv2.putText(
            annotated_frame,
            f"DRIVER STATUS: {status}",
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            status_color,
            2
        )

        # EAR
        cv2.putText(
            annotated_frame,
            f"EAR: {ear:.3f}",
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        # MAR
        cv2.putText(
            annotated_frame,
            f"MAR: {mar:.3f}",
            (20, 155),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        # PERCLOS
        cv2.putText(
            annotated_frame,
            f"PERCLOS: {perclos:.2f}%",
            (20, 190),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        # Eye closure duration
        cv2.putText(
            annotated_frame,
            f"Eye Closure: {closure:.2f} sec",
            (20, 225),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        # Yawning
        cv2.putText(
            annotated_frame,
            f"Yawning: {'YES' if yawn else 'NO'}",
            (20, 260),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2
        )

        # ----------------------------------
        # WARNING MESSAGE
        # ----------------------------------

        if status == "DROWSY":
            warning = "WARNING: DRIVER DROWSY!"

        elif status == "CRITICAL":
            warning = "CRITICAL: DRIVER FATIGUE!"

        elif status == "NO FACE":
            warning = "WARNING: NO DRIVER FACE!"

        else:
            warning = "Driver is alert"

        cv2.putText(
            annotated_frame,
            warning,
            (20, 305),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            status_color,
            2
        )

        # ----------------------------------
        # RETURN PROCESSED VIDEO
        # ----------------------------------

        return av.VideoFrame.from_ndarray(
            annotated_frame,
            format="bgr24"
        )

    def __del__(self):
        try:
            self.processor.close()
        except Exception:
            pass


# ----------------------------------
# CENTERED SMALLER LIVE CAMERA
# ----------------------------------

st.subheader("Live Driver Monitoring")

left_space, camera_column, right_space = st.columns([1, 2, 1])

with camera_column:

    webrtc_streamer(
        key="driveguard-live-monitoring-v2",

        video_processor_factory=DriveGuardVideoProcessor,

        rtc_configuration={
            "iceServers": [
                {"urls": ["stun:stun.l.google.com:19302"]}
            ]
        },

        media_stream_constraints={
            "video": True,
            "audio": False,
        },
    )


# ----------------------------------
# INFORMATION
# ----------------------------------

st.info(
    "Live camera displays facial landmarks, driver status, "
    "EAR, MAR, PERCLOS, eye closure duration and fatigue warnings."
)
