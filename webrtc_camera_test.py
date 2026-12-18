
import streamlit as st
import av

from streamlit_webrtc import (
    webrtc_streamer,
    VideoProcessorBase,
)

st.set_page_config(
    page_title="DriveGuard AI Camera Test",
    page_icon="🚌",
    layout="wide",
)

st.title("🚌 DriveGuard AI")
st.subheader("Live Webcam Connection Test")

st.write("Allow camera permission when your browser asks.")

class CameraProcessor(VideoProcessorBase):

    def recv(self, frame):

        image = frame.to_ndarray(format="bgr24")

        return av.VideoFrame.from_ndarray(
            image,
            format="bgr24"
        )

webrtc_streamer(
    key="driveguard-camera-test",
    video_processor_factory=CameraProcessor,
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

st.info("If your webcam video appears above, the connection is successful.")
