
import cv2
import time
import winsound
import os
import uuid
import wave

from driveguard_processor import DriveGuardProcessor
from driveguard_state import FatigueStateManager

from fleet_database import (
    initialize_database,
    seed_demo_data,
    get_trip_id_by_code,
    create_incident,
    update_incident
)

# --------------------------------------------------
# 1. INITIALIZE DATABASE
# --------------------------------------------------

initialize_database()
seed_demo_data()

# Use the demonstration trip for now
TRIP_ID = get_trip_id_by_code("TRIP001")

if TRIP_ID is None:
    raise RuntimeError("Demo trip TRIP001 was not found.")

SESSION_ID = str(uuid.uuid4())

print("Database connected!")
print("Trip ID:", TRIP_ID)
print("Monitoring session:", SESSION_ID)

# --------------------------------------------------
# 2. OPEN CAMERA
# --------------------------------------------------

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera could not be opened!")
    raise SystemExit

processor = DriveGuardProcessor()
state_manager = FatigueStateManager()

# --------------------------------------------------
# 3. ALERT SETTINGS
# --------------------------------------------------

siren_path = os.path.abspath("alert.wav")

if not os.path.exists(siren_path):
    cap.release()
    processor.close()
    raise FileNotFoundError("alert.wav not found!")

NO_FACE_THRESHOLD = 7.0

YAWN_REQUIRED_COUNT = 3
YAWN_COUNT_WINDOW = 60.0
YAWN_ALERT_DURATION = 10.0

no_face_start_time = None

yawn_count = 0
yawn_times = []
previous_yawning = False
yawn_alert_end_time = 0

# Audio state: None, "automatic", or "manual"
sound_mode = None
manual_sound_end_time = 0.0

# Read the WAV duration so the manual test does not need a timer guess.
with wave.open(siren_path, "rb") as wav_file:
    siren_duration = wav_file.getnframes() / float(wav_file.getframerate())

print("Alert sound duration:", round(siren_duration, 2), "seconds")

# Keep separate incident IDs for separate events
fatigue_incident_id = None
no_face_incident_id = None
yawn_incident_id = None

COLORS = {
    "NORMAL": (0, 255, 0),
    "DROWSY": (0, 165, 255),
    "CRITICAL": (0, 0, 255),
    "NO FACE": (255, 255, 255)
}

print("DriveGuard AI started. Press Q to stop.")

# --------------------------------------------------
# 4. CAMERA MONITORING
# --------------------------------------------------

try:

    while True:

        ret, frame = cap.read()

        if not ret:
            print("Camera frame not received!")
            break

        current_time = time.monotonic()

        # Detect face and calculate metrics
        annotated_frame, results = processor.process_frame(frame)
        metrics = processor.calculate_all_metrics(results)

        face_detected = metrics["average_ear"] is not None

        # Get previous and current states
        previous_state = state_manager.current_state

        state, state_changed = state_manager.update_state(
            face_detected,
            metrics["closure_duration"]
        )

        # --------------------------------------------------
        # 5. DROWSY AND CRITICAL INCIDENTS
        # --------------------------------------------------

        if state in ["DROWSY", "CRITICAL"]:

            if fatigue_incident_id is None:

                fatigue_incident_id = create_incident(
                    trip_id=TRIP_ID,
                    monitoring_session=SESSION_ID,
                    fatigue_level=state,
                    ear=metrics["average_ear"],
                    perclos=metrics["perclos"],
                    closure_duration=metrics["closure_duration"],
                    message="Driver fatigue detected"
                )

                print(
                    "FATIGUE INCIDENT CREATED:",
                    fatigue_incident_id
                )

            elif state == "CRITICAL":

                update_incident(
                    incident_id=fatigue_incident_id,
                    fatigue_level="CRITICAL",
                    ear=metrics["average_ear"],
                    perclos=metrics["perclos"],
                    closure_duration=metrics["closure_duration"],
                    message="Critical eye closure detected"
                )

                print("INCIDENT SEVERITY: CRITICAL")

            else:

                update_incident(
                    incident_id=fatigue_incident_id,
                    ear=metrics["average_ear"],
                    perclos=metrics["perclos"],
                    closure_duration=metrics["closure_duration"]
                )

        elif state == "NORMAL" and fatigue_incident_id is not None:

            update_incident(
                incident_id=fatigue_incident_id,
                status="RESOLVED",
                message="Driver eyes reopened"
            )

            print("FATIGUE INCIDENT RESOLVED")

            fatigue_incident_id = None

        # --------------------------------------------------
        # 6. NO FACE FOR 7 SECONDS
        # --------------------------------------------------

        if face_detected:

            no_face_start_time = None

            if no_face_incident_id is not None:

                update_incident(
                    incident_id=no_face_incident_id,
                    status="RESOLVED",
                    message="Driver face detected again"
                )

                print("NO FACE INCIDENT RESOLVED")

                no_face_incident_id = None

            no_face_duration = 0

        else:

            if no_face_start_time is None:
                no_face_start_time = current_time

            no_face_duration = current_time - no_face_start_time

        no_face_alert = (
            not face_detected
            and no_face_duration >= NO_FACE_THRESHOLD
        )

        if no_face_alert and no_face_incident_id is None:

            no_face_incident_id = create_incident(
                trip_id=TRIP_ID,
                monitoring_session=SESSION_ID,
                fatigue_level="NO FACE",
                message="No face detected for 7 seconds"
            )

            print(
                "NO FACE INCIDENT CREATED:",
                no_face_incident_id
            )

        # --------------------------------------------------
        # 7. COUNT THREE SEPARATE YAWNS
        # --------------------------------------------------

        currently_yawning = (
            face_detected
            and metrics["possible_yawning"]
        )

        if currently_yawning and not previous_yawning:

            yawn_times.append(current_time)

            print("YAWN DETECTED!")

        previous_yawning = currently_yawning

        # Keep yawns from the last 60 seconds
        yawn_times = [
            t for t in yawn_times
            if current_time - t <= YAWN_COUNT_WINDOW
        ]

        yawn_count = len(yawn_times)

        # Create an incident after three yawns
        if (
            yawn_count >= YAWN_REQUIRED_COUNT
            and current_time >= yawn_alert_end_time
        ):

            yawn_alert_end_time = (
                current_time + YAWN_ALERT_DURATION
            )

            yawn_times = []
            yawn_count = 0

            if yawn_incident_id is None:

                yawn_incident_id = create_incident(
                    trip_id=TRIP_ID,
                    monitoring_session=SESSION_ID,
                    fatigue_level="YAWNING",
                    ear=metrics["average_ear"],
                    perclos=metrics["perclos"],
                    closure_duration=metrics["closure_duration"],
                    message="Three separate yawns detected"
                )

                print(
                    "YAWNING INCIDENT CREATED:",
                    yawn_incident_id
                )

        yawn_alert = current_time < yawn_alert_end_time

        # Resolve yawning incident after its alert period
        if (
            yawn_incident_id is not None
            and not yawn_alert
        ):

            update_incident(
                incident_id=yawn_incident_id,
                status="RESOLVED",
                message="Yawning alert period completed"
            )

            print("YAWNING INCIDENT RESOLVED")

            yawn_incident_id = None

        # --------------------------------------------------
        # 8. DISPLAY DRIVER STATUS ON CAMERA
        # --------------------------------------------------

        cv2.rectangle(
            annotated_frame,
            (10, 10),
            (480, 80),
            (30, 30, 30),
            -1
        )

        cv2.putText(
            annotated_frame,
            "DRIVER STATUS: " + state,
            (20, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.85,
            COLORS[state],
            2
        )

        cv2.putText(
            annotated_frame,
            "Eye Closed: " + str(
                round(metrics["closure_duration"], 2)
            ) + " sec",
            (20, 115),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.putText(
            annotated_frame,
            "Yawn Count: " + str(yawn_count) + "/3",
            (20, 150),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        if face_detected:

            cv2.putText(
                annotated_frame,
                "EAR: " + str(round(metrics["average_ear"], 3)),
                (20, 185),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

        else:

            cv2.putText(
                annotated_frame,
                "NO FACE: " + str(round(no_face_duration, 1)) + " sec",
                (20, 185),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

        if currently_yawning:
            warning_text = "YAWNING DETECTED!"
        elif state == "CRITICAL":
            warning_text = "CRITICAL FATIGUE!"
        elif state == "DROWSY":
            warning_text = "DRIVER IS DROWSY!"
        elif no_face_alert:
            warning_text = "NO FACE FOR 7 SECONDS!"
        else:
            warning_text = ""

        if warning_text:

            cv2.putText(
                annotated_frame,
                warning_text,
                (20, 225),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2
            )

        # --------------------------------------------------
        # 9. AUTOMATIC ALERT SOUND
        # --------------------------------------------------

        alert_condition = (
            state in ["DROWSY", "CRITICAL"]
            or no_face_alert
            or yawn_alert
        )

        # Automatic alerts take priority over a manual sound test.
        if alert_condition and sound_mode != "automatic":

            winsound.PlaySound(
                siren_path,
                winsound.SND_FILENAME |
                winsound.SND_ASYNC |
                winsound.SND_LOOP
            )

            sound_mode = "automatic"
            print("AUTOMATIC WARNING SOUND STARTED!")

        elif not alert_condition and sound_mode == "automatic":

            winsound.PlaySound(None, winsound.SND_PURGE)

            sound_mode = None
            print("AUTOMATIC WARNING SOUND STOPPED!")

        # A manual one-shot sound ends naturally. Track its expected end.
        if (
            sound_mode == "manual"
            and current_time >= manual_sound_end_time
        ):
            sound_mode = None
            print("MANUAL SOUND TEST COMPLETED!")

        # --------------------------------------------------
        # 10. SHOW CAMERA AND READ KEYBOARD
        # --------------------------------------------------

        cv2.putText(
            annotated_frame,
            "Press T: Sound Test | Q: Quit",
            (20, 265),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 0),
            2
        )

        cv2.imshow(
            "DriveGuard AI - Driver Monitoring",
            annotated_frame
        )

        key = cv2.waitKey(1) & 0xFF

        # Press T to play the WAV once when no automatic alert is active.
        if key == ord("t") or key == ord("T"):

            if alert_condition:
                print(
                    "Automatic alarm is active. "
                    "Manual sound test was not started."
                )

            elif sound_mode is None:
                winsound.PlaySound(
                    siren_path,
                    winsound.SND_FILENAME | winsound.SND_ASYNC
                )

                sound_mode = "manual"
                manual_sound_end_time = current_time + siren_duration
                print("MANUAL SOUND TEST STARTED!")

            else:
                print("Sound is already playing. Please wait.")

        if key == ord("q") or key == ord("Q"):
            break

finally:

    winsound.PlaySound(None, winsound.SND_PURGE)

    cap.release()
    processor.close()
    cv2.destroyAllWindows()

    print("DriveGuard AI stopped.")