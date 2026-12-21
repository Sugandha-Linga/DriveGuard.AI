
import os
import base64
import threading
import time
import uuid
from collections import deque
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components
from streamlit_autorefresh import st_autorefresh
import pandas as pd
import cv2
import av

from streamlit_webrtc import webrtc_streamer, VideoProcessorBase

from driveguard_processor import DriveGuardProcessor
from driveguard_state import FatigueStateManager
from notification_service import notify_critical_incident

from fleet_database import (
    initialize_database,
    get_connection,
    get_incident_reports,
    get_active_incidents,
    acknowledge_incident,
    create_incident,
    update_incident,
)


# ==================================================
# 1. WEBSITE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="DriveGuard AI",
    page_icon="🚌",
    layout="wide",
)

initialize_database()

ALERT_SOUND_FILE = os.path.abspath("alert.wav")


# ==================================================
# 2. MODERN THREE-COLOUR THEME
# ==================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --dg-teal: #477C78;
    --dg-sage: #DCE5DF;
    --dg-gold: #D6A85F;
    --dg-bg: #F4F6F2;
    --dg-white: #FFFFFF;
    --dg-text: #293A38;
    --dg-muted: #64736E;
    --dg-border: #E1E8E2;
}

.stApp {
    background: var(--dg-bg);
    color: var(--dg-text);
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stHeader"] {
    background: rgba(244,246,242,0.92);
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: var(--dg-text) !important;
    letter-spacing: -0.035em;
}

h1 {
    font-size: 2.1rem !important;
    font-weight: 700 !important;
}

h2 {
    font-size: 1.55rem !important;
}

h3 {
    font-size: 1.15rem !important;
}

p, label, .stCaption {
    color: var(--dg-muted);
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: var(--dg-sage);
    border-right: 1px solid var(--dg-border);
}

[data-testid="stSidebar"] * {
    color: var(--dg-text);
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 10px 12px;
    border-radius: 12px;
    transition: all 0.25s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: white;
    transform: translateX(4px);
}

/* METRIC CARDS */

[data-testid="stMetric"] {
    background: var(--dg-white);
    border: 1px solid var(--dg-border);
    border-radius: 18px;
    padding: 19px;
    box-shadow: 0 5px 18px rgba(50,75,65,0.07);
    transition: transform 0.25s ease, box-shadow 0.25s ease;
    animation: cardAppear 0.6s ease both;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 25px rgba(71,124,120,0.15);
}

[data-testid="stMetricLabel"] {
    color: var(--dg-muted) !important;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    color: var(--dg-teal) !important;
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700;
}

/* BUTTONS */

.stButton > button,
.stFormSubmitButton > button {
    background: var(--dg-teal);
    color: white;
    border: 1px solid var(--dg-teal);
    border-radius: 12px;
    min-height: 43px;
    font-weight: 700;
    transition: all 0.25s ease;
    box-shadow: 0 4px 12px rgba(71,124,120,0.14);
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: var(--dg-gold);
    border-color: var(--dg-gold);
    color: var(--dg-text);
    transform: translateY(-2px);
}

/* INPUTS */

input, textarea,
[data-baseweb="select"] > div {
    background: white !important;
    color: var(--dg-text) !important;
    border-color: var(--dg-border) !important;
    border-radius: 10px !important;
}

/* TABS */

[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid var(--dg-border);
}

[data-testid="stTabs"] [data-baseweb="tab"] {
    background: var(--dg-sage);
    border-radius: 10px 10px 0 0;
    padding: 10px 16px;
    color: var(--dg-text);
}

[data-testid="stTabs"] [aria-selected="true"] {
    background: var(--dg-teal) !important;
    color: white !important;
}

/* TABLES AND ALERTS */

[data-testid="stDataFrame"] {
    border: 1px solid var(--dg-border);
    border-radius: 14px;
    overflow: hidden;
    background: white;
}

[data-testid="stAlert"] {
    border-radius: 14px;
}

hr {
    border-color: var(--dg-border) !important;
}

/* HERO BANNER */

.dg-hero {
    padding: 27px 30px;
    margin-bottom: 25px;
    border-radius: 22px;
    background: var(--dg-teal);
    color: white;
    position: relative;
    overflow: hidden;
    box-shadow: 0 12px 28px rgba(71,124,120,0.18);
    animation: heroAppear 0.8s ease;
}

.dg-hero:after {
    content: '🚌';
    position: absolute;
    right: 45px;
    top: 20px;
    font-size: 75px;
    opacity: 0.18;
    animation: busFloat 3s ease-in-out infinite;
}

.dg-kicker {
    color: var(--dg-sage);
    text-transform: uppercase;
    letter-spacing: 0.15em;
    font-size: 0.75rem;
    font-weight: 800;
}

.dg-title {
    color: white;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2.1rem;
    font-weight: 700;
    margin-top: 7px;
}

.dg-subtitle {
    color: white;
    margin-top: 5px;
    font-size: 0.95rem;
}

.dg-pill {
    display: inline-block;
    margin-top: 14px;
    padding: 6px 13px;
    border-radius: 30px;
    background: var(--dg-gold);
    color: var(--dg-text);
    font-size: 0.75rem;
    font-weight: 800;
}

.dg-live-dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--dg-gold);
    margin-right: 8px;
    animation: livePulse 1.5s infinite;
}

/* ANIMATIONS */

@keyframes cardAppear {
    from {
        opacity: 0;
        transform: translateY(15px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes heroAppear {
    from {
        opacity: 0;
        transform: translateY(-15px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes busFloat {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-9px); }
}

@keyframes livePulse {
    0% { box-shadow: 0 0 0 0 rgba(214,168,95,0.65); }
    70% { box-shadow: 0 0 0 9px rgba(214,168,95,0); }
    100% { box-shadow: 0 0 0 0 rgba(214,168,95,0); }
}

@media(max-width:700px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .dg-title {
        font-size: 1.6rem;
    }

    h1 {
        font-size: 1.8rem !important;
    }
}

</style>

<div class="dg-hero">
    <div class="dg-kicker">Intelligent Fleet Safety Platform</div>
    <div class="dg-title">✦ DriveGuard AI</div>
    <div class="dg-subtitle">
        Real-time Driver Monitoring · Fleet Operations · Smart Incident Management
    </div>
    <span class="dg-pill">
        <span class="dg-live-dot"></span> SMART SAFETY CONSOLE
    </span>
</div>
""", unsafe_allow_html=True)


# ==================================================
# 3. SOUND FUNCTIONS
# ==================================================

def play_manual_sound_test():
    """Request a browser-side sound test (never play audio on the server)."""
    st.session_state["dg_manual_sound_test"] = True


def stop_manual_sound():
    """Hide the browser audio player on the next Streamlit rerun."""
    st.session_state["dg_manual_sound_test"] = False


# ==================================================
# 4. LIVE DRIVER VIDEO PROCESSOR
# ==================================================

class DriveGuardVideoProcessor(VideoProcessorBase):

    def __init__(self, trip_id=None):

        self.processor = DriveGuardProcessor()
        self.state_manager = FatigueStateManager()

        self.trip_id = trip_id
        self.monitoring_session = str(uuid.uuid4())

        self.current_incident_id = None
        self.incident_lock = threading.Lock()

        # Shared read-only status consumed by the Streamlit UI thread.
        # Audio is played in the user's browser, never on the Linux server.
        self.alert_active = False
        self.alert_reason = ""

        self.last_status = "NO FACE"
        self.no_face_start_time = None

        self.yawn_times = deque()
        self.was_yawning = False
        self.last_yawn_event_time = 0.0

    def _send_incident_notifications(self, incident_id, trip_id):

        # Run notifications in a background thread so SMS/email delivery
        # does not interrupt live webcam frame processing.
        try:
            results = notify_critical_incident(
                incident_id=incident_id,
                trip_id=trip_id,
            )
            print(
                f"Notification attempt completed for incident "
                f"#{incident_id}: {results}"
            )
        except Exception as error:
            print(
                f"Notification error for incident #{incident_id}: {error}"
            )

    def _start_incident(self, message, ear, perclos, closure):

        if self.trip_id is None:
            print("No trip selected; incident cannot be linked.")
            return

        with self.incident_lock:

            if self.current_incident_id is not None:
                return

            try:
                incident_id = create_incident(
                    trip_id=self.trip_id,
                    monitoring_session=self.monitoring_session,
                    fatigue_level="CRITICAL",
                    ear=ear,
                    perclos=perclos,
                    closure_duration=closure,
                    message=message,
                )

                self.current_incident_id = incident_id

                print(f"Critical incident #{incident_id} saved.")

                # Start exactly one notification attempt for this newly
                # created incident. current_incident_id prevents repeated
                # calls while the same incident remains active.
                notification_thread = threading.Thread(
                    target=self._send_incident_notifications,
                    args=(incident_id, self.trip_id),
                    daemon=True,
                )
                notification_thread.start()

            except Exception as error:
                print(f"Could not save critical incident: {error}")

    def _resolve_incident(self):

        with self.incident_lock:

            if self.current_incident_id is None:
                return

            incident_id = self.current_incident_id
            self.current_incident_id = None

            try:
                update_incident(incident_id, status="RESOLVED")
                print(f"Incident #{incident_id} marked RESOLVED.")

            except Exception as error:
                print(f"Could not resolve incident: {error}")

    def recv(self, frame):

        now = time.monotonic()

        image = frame.to_ndarray(format="bgr24")
        annotated_frame, results = self.processor.process_frame(image)

        face_detected = (
            results is not None
            and results.face_landmarks is not None
            and len(results.face_landmarks) > 0
        )

        if face_detected:

            self.no_face_start_time = None
            no_face_duration = 0.0

            metrics = self.processor.calculate_all_metrics(results)

            status, state_changed = self.state_manager.update_state(
                True,
                metrics["closure_duration"]
            )

            ear = metrics["average_ear"]
            mar = metrics["mar"]
            perclos = metrics["perclos"]
            closure = metrics["closure_duration"]

            yawn = bool(metrics["possible_yawning"])

            if yawn and not self.was_yawning:

                if now - self.last_yawn_event_time >= 2.0:
                    self.yawn_times.append(now)
                    self.last_yawn_event_time = now

            self.was_yawning = yawn

        else:

            self.processor.handle_no_face()

            status, state_changed = self.state_manager.update_state(
                False, 0
            )

            if self.no_face_start_time is None:
                self.no_face_start_time = now

            no_face_duration = now - self.no_face_start_time

            ear = mar = perclos = closure = 0.0
            yawn = False
            self.was_yawning = False

        while self.yawn_times and now - self.yawn_times[0] > 60.0:
            self.yawn_times.popleft()

        yawn_count = len(self.yawn_times)

        eyes_closed_alert = face_detected and closure >= 3.0
        yawn_alert = face_detected and yawn_count >= 3
        no_face_alert = (
            not face_detected and no_face_duration >= 15.0
        )

        any_critical_alert = (
            eyes_closed_alert or yawn_alert or no_face_alert
        )

        # "All" alert mode: browser sound for DROWSY, CRITICAL, and
        # NO FACE states. NO FACE alerts immediately in this mode.
        browser_alert_reasons = []
        if status == "DROWSY":
            browser_alert_reasons.append("Driver is drowsy")
        if status == "CRITICAL":
            browser_alert_reasons.append("Critical driver fatigue")
        if yawn_alert:
            browser_alert_reasons.append("3 yawns detected within 60 seconds")
        if not face_detected:
            browser_alert_reasons.append("Driver face not detected")

        self.alert_active = bool(browser_alert_reasons)
        self.alert_reason = "; ".join(browser_alert_reasons)

        if any_critical_alert:

            reasons = []

            if eyes_closed_alert:
                reasons.append("Eyes continuously closed for 3 seconds")

            if yawn_alert:
                reasons.append("3 yawns detected within 60 seconds")

            if no_face_alert:
                reasons.append("Driver face not detected for 15 seconds")

            incident_message = (
                "CRITICAL DRIVER ALERT: " + "; ".join(reasons)
            )

            self._start_incident(
                incident_message, ear, perclos, closure
            )


        else:
            self._resolve_incident()

        self.last_status = status

        status_colors = {
            "NORMAL": (0, 180, 100),
            "DROWSY": (0, 165, 255),
            "CRITICAL": (0, 0, 255),
            "NO FACE": (255, 255, 255),
        }

        status_color = status_colors.get(
            status, (255, 255, 255)
        )

        overlay_lines = [
            (f"DRIVER STATUS: {status}", 100, 0.8),
            (f"EAR: {ear:.3f}", 140, 0.6),
            (f"MAR: {mar:.3f}", 175, 0.6),
            (f"PERCLOS: {perclos:.2f}%", 210, 0.6),
            (f"Eye Closure: {closure:.2f} sec", 245, 0.6),
            (
                f"Yawn: {'YES' if yawn else 'NO'} | Count (60s): {yawn_count}",
                280,
                0.55
            ),
        ]

        for text, y, scale in overlay_lines:

            cv2.putText(
                annotated_frame,
                text,
                (20, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                scale,
                status_color if y == 100 else (255, 255, 0),
                2
            )

        if not face_detected:
            warning = f"NO FACE: {no_face_duration:.1f}/15 sec"

        elif eyes_closed_alert:
            warning = "CRITICAL: EYES CLOSED 3+ SECONDS!"

        elif yawn_alert:
            warning = "CRITICAL: 3 YAWNS IN 60 SECONDS!"

        elif status == "DROWSY":
            warning = "WARNING: DRIVER DROWSY!"

        elif status == "CRITICAL":
            warning = "CRITICAL: DRIVER FATIGUE!"

        else:
            warning = "Driver is alert"

        cv2.putText(
            annotated_frame,
            warning,
            (20, 325),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            status_color,
            2
        )

        return av.VideoFrame.from_ndarray(
            annotated_frame,
            format="bgr24"
        )

    def stop(self):

        self.alert_active = False
        self.alert_reason = ""
        self._resolve_incident()

        try:
            self.processor.close()
        except Exception:
            pass

    def __del__(self):

        try:
            self.alert_active = False
            self.processor.close()
        except Exception:
            pass


# ==================================================
# END OF PART 1
# PART 2 WILL CONTINUE BELOW THIS LINE
# ==================================================

# ==================================================
# 5. SIDEBAR NAVIGATION
# ==================================================

st.sidebar.markdown("""
<div style="padding:12px 5px 18px 5px;">
    <div style="font-size:25px;font-weight:800;color:#477C78;">
        🚌 DriveGuard AI
    </div>
    <div style="font-size:12px;letter-spacing:2px;color:#64736E;">
        FLEET SAFETY CONSOLE
    </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("---")

st.sidebar.markdown("### 🛡️ Navigation")

page = st.sidebar.radio(
    "Select Dashboard",
    [
        "Transport Department",
        "Driver Monitoring",
        "Analytics Dashboard",
        "Conductor Dashboard",
    ],
    label_visibility="collapsed"
)

st.sidebar.markdown("---")

st.sidebar.markdown("### SYSTEM STATUS")

st.sidebar.markdown("""
<div style="
    background:white;
    padding:14px;
    border-radius:14px;
    border:1px solid #E1E8E2;
">
    <span style="color:#477C78;font-weight:700;">
        ● SYSTEM READY
    </span>
    <div style="font-size:12px;color:#64736E;margin-top:6px;">
        DriveGuard monitoring platform
    </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("---")

current_time = datetime.now()

st.sidebar.markdown(
    f"""
    <div style="
        background:#FFFFFF;
        padding:14px;
        border-radius:14px;
        text-align:center;
    ">
        <div style="font-size:12px;color:#64736E;">
            CURRENT DATE
        </div>
        <div style="font-size:17px;font-weight:700;color:#477C78;">
            {current_time.strftime("%d %b %Y")}
        </div>
        <div style="font-size:22px;font-weight:800;color:#293A38;">
            {current_time.strftime("%I:%M:%S %p")}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.caption("DriveGuard AI | Prototype Version")


# ==================================================
# 6. REUSABLE DASHBOARD HEADER
# ==================================================

def dashboard_header(icon, title, description):

    st.markdown(
        f"""
        <div style="
            background:#FFFFFF;
            padding:22px 25px;
            border-radius:18px;
            border-left:6px solid #477C78;
            margin-bottom:20px;
            box-shadow:0 5px 18px rgba(50,75,65,0.06);
        ">
            <div style="
                font-size:25px;
                font-weight:800;
                color:#293A38;
            ">
                {icon} {title}
            </div>
            <div style="
                color:#64736E;
                margin-top:6px;
                font-size:14px;
            ">
                {description}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==================================================
# 7. TRANSPORT DEPARTMENT DASHBOARD
# ==================================================

if page == "Transport Department":

    dashboard_header(
        "🏢",
        "Transport Department",
        "Manage buses, drivers, conductors, routes and scheduled trips."
    )

    connection = get_connection()

    try:

        total_buses = connection.execute(
            "SELECT COUNT(*) FROM buses"
        ).fetchone()[0]

        total_drivers = connection.execute(
            "SELECT COUNT(*) FROM staff WHERE role='DRIVER'"
        ).fetchone()[0]

        total_conductors = connection.execute(
            "SELECT COUNT(*) FROM staff WHERE role='CONDUCTOR'"
        ).fetchone()[0]

        total_routes = connection.execute(
            "SELECT COUNT(*) FROM routes"
        ).fetchone()[0]

        active_incidents = connection.execute(
            "SELECT COUNT(*) FROM incidents WHERE status='ACTIVE'"
        ).fetchone()[0]

        total_trips = connection.execute(
            "SELECT COUNT(*) FROM trip_assignments"
        ).fetchone()[0]

    finally:
        connection.close()

    st.subheader("📊 Fleet Overview")

    c1, c2, c3 = st.columns(3)

    c1.metric("🚌 Total Buses", total_buses)
    c2.metric("👨‍✈️ Drivers", total_drivers)
    c3.metric("⚠️ Active Incidents", active_incidents)

    c4, c5, c6 = st.columns(3)

    c4.metric("👥 Conductors", total_conductors)
    c5.metric("🛣️ Routes", total_routes)
    c6.metric("📅 Scheduled Trips", total_trips)

    st.divider()

    tab1, tab2, tab3, tab4 = st.tabs([
        "🚌 Bus Registry",
        "👥 Staff Management",
        "🛣️ Route Management",
        "📅 Trip Assignments",
    ])

    # --------------------------------------------------
    # TAB 1: BUS REGISTRY
    # --------------------------------------------------

    with tab1:

        st.subheader("Register a New Bus")

        with st.form("bus_form"):

            registration = st.text_input(
                "Bus Registration Number",
                placeholder="Example: TS01AB1234"
            ).strip().upper()

            bus_model = st.text_input(
                "Bus Model",
                placeholder="Example: Volvo"
            ).strip()

            capacity = st.number_input(
                "Seating Capacity",
                min_value=1,
                max_value=100,
                value=50
            )

            add_bus = st.form_submit_button(
                "➕ Add Bus",
                type="primary",
                use_container_width=True
            )

            if add_bus:

                if not registration or not bus_model:

                    st.error("Please enter all bus details.")

                else:

                    connection = None

                    try:

                        connection = get_connection()

                        connection.execute(
                            """
                            INSERT INTO buses
                            (registration_number, bus_model, capacity)
                            VALUES (?, ?, ?)
                            """,
                            (registration, bus_model, capacity)
                        )

                        connection.commit()

                        st.success("Bus registered successfully!")
                        st.rerun()

                    except Exception as error:

                        st.error(f"Could not register bus: {error}")

                    finally:

                        if connection is not None:
                            connection.close()

        st.divider()

        st.subheader("🚌 Registered Buses")

        connection = get_connection()

        try:

            buses_table = pd.read_sql_query(
                "SELECT * FROM buses ORDER BY bus_id DESC",
                connection
            )

        finally:

            connection.close()

        st.dataframe(
            buses_table,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------
    # TAB 2: STAFF MANAGEMENT
    # --------------------------------------------------

    with tab2:

        st.subheader("Register Driver or Conductor")

        with st.form("staff_form"):

            staff_code = st.text_input(
                "Staff Code",
                placeholder="Example: DRV002"
            ).strip().upper()

            staff_name = st.text_input(
                "Staff Name"
            ).strip()

            role = st.selectbox(
                "Staff Role",
                ["DRIVER", "CONDUCTOR"]
            )

            phone = st.text_input(
                "Phone Number",
                placeholder="+91XXXXXXXXXX"
            ).strip()

            email = st.text_input(
                "Email Address"
            ).strip()

            add_staff = st.form_submit_button(
                "➕ Add Staff",
                type="primary",
                use_container_width=True
            )

            if add_staff:

                if not staff_code or not staff_name:

                    st.error("Enter staff code and name.")

                else:

                    connection = None

                    try:

                        connection = get_connection()

                        connection.execute(
                            """
                            INSERT INTO staff
                            (staff_code, staff_name, role, phone, email)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (
                                staff_code,
                                staff_name,
                                role,
                                phone,
                                email
                            )
                        )

                        connection.commit()

                        st.success("Staff registered successfully!")
                        st.rerun()

                    except Exception as error:

                        st.error(f"Could not register staff: {error}")

                    finally:

                        if connection is not None:
                            connection.close()

        st.divider()

        st.subheader("👥 Registered Staff")

        connection = get_connection()

        try:

            staff_table = pd.read_sql_query(
                "SELECT * FROM staff ORDER BY staff_id DESC",
                connection
            )

        finally:

            connection.close()

        st.dataframe(
            staff_table,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Update Staff Contact Details")

        contact_connection = get_connection()

        try:

            contact_staff = [
                dict(row)
                for row in contact_connection.execute(
                    """
                    SELECT staff_id, staff_name, staff_code,
                           role, phone, email
                    FROM staff
                    ORDER BY staff_name
                    """
                ).fetchall()
            ]

        finally:

            contact_connection.close()

        if contact_staff:

            contact_labels = {
                f"{row['staff_name']} ({row['staff_code']}) - {row['role']}": row
                for row in contact_staff
            }

            chosen_contact_label = st.selectbox(
                "Choose staff member",
                list(contact_labels.keys()),
                key="contact_staff_choice"
            )

            chosen_contact = contact_labels[chosen_contact_label]

            with st.form("update_staff_contact_form"):

                updated_phone = st.text_input(
                    "Phone Number",
                    value=chosen_contact.get("phone") or ""
                ).strip()

                updated_email = st.text_input(
                    "Email Address",
                    value=chosen_contact.get("email") or ""
                ).strip()

                save_contact = st.form_submit_button(
                    "💾 Save Contact Details",
                    type="primary",
                    use_container_width=True
                )

                if save_contact:

                    contact_connection = get_connection()

                    try:

                        contact_connection.execute(
                            """
                            UPDATE staff
                            SET phone = ?, email = ?
                            WHERE staff_id = ?
                            """,
                            (
                                updated_phone,
                                updated_email,
                                chosen_contact["staff_id"]
                            )
                        )

                        contact_connection.commit()

                        st.success("Contact details updated.")
                        st.rerun()

                    finally:

                        contact_connection.close()

        else:

            st.info("Register staff members first.")

    # --------------------------------------------------
    # TAB 3: ROUTE MANAGEMENT
    # --------------------------------------------------

    with tab3:

        st.subheader("Create a New Route")

        with st.form("route_form"):

            route_name = st.text_input(
                "Route Name",
                placeholder="Example: Hyderabad - Karimnagar"
            ).strip()

            origin = st.text_input(
                "Starting Location",
                placeholder="Hyderabad"
            ).strip()

            destination = st.text_input(
                "Destination",
                placeholder="Karimnagar"
            ).strip()

            add_route = st.form_submit_button(
                "➕ Add Route",
                type="primary",
                use_container_width=True
            )

            if add_route:

                if not route_name or not origin or not destination:

                    st.error("Please complete all route details.")

                else:

                    connection = None

                    try:

                        connection = get_connection()

                        connection.execute(
                            """
                            INSERT INTO routes
                            (route_name, origin, destination)
                            VALUES (?, ?, ?)
                            """,
                            (route_name, origin, destination)
                        )

                        connection.commit()

                        st.success("Route added successfully!")
                        st.rerun()

                    except Exception as error:

                        st.error(f"Could not add route: {error}")

                    finally:

                        if connection is not None:
                            connection.close()

        st.divider()

        st.subheader("🛣️ Available Routes")

        connection = get_connection()

        try:

            routes_table = pd.read_sql_query(
                "SELECT * FROM routes ORDER BY route_id DESC",
                connection
            )

        finally:

            connection.close()

        st.dataframe(
            routes_table,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------
    # TAB 4: TRIP ASSIGNMENTS
    # --------------------------------------------------

    with tab4:

        st.subheader("Schedule a New Trip")

        connection = get_connection()

        try:

            buses = [
                dict(row)
                for row in connection.execute(
                    """
                    SELECT bus_id, registration_number
                    FROM buses
                    """
                ).fetchall()
            ]

            routes = [
                dict(row)
                for row in connection.execute(
                    """
                    SELECT route_id, route_name
                    FROM routes
                    """
                ).fetchall()
            ]

            drivers = [
                dict(row)
                for row in connection.execute(
                    """
                    SELECT staff_id, staff_name, staff_code
                    FROM staff
                    WHERE role='DRIVER'
                    """
                ).fetchall()
            ]

            conductors = [
                dict(row)
                for row in connection.execute(
                    """
                    SELECT staff_id, staff_name, staff_code
                    FROM staff
                    WHERE role='CONDUCTOR'
                    """
                ).fetchall()
            ]

        finally:

            connection.close()

        if not buses or not routes or not drivers or not conductors:

            st.warning(
                "Register at least one bus, route, driver and conductor "
                "before creating a trip."
            )

        else:

            with st.form("trip_form"):

                trip_code = st.text_input(
                    "Trip Code",
                    placeholder="Example: TRIP002"
                ).strip().upper()

                bus_choice = st.selectbox(
                    "Select Bus",
                    buses,
                    format_func=lambda x: x["registration_number"]
                )

                route_choice = st.selectbox(
                    "Select Route",
                    routes,
                    format_func=lambda x: x["route_name"]
                )

                driver_choice = st.selectbox(
                    "Select Driver",
                    drivers,
                    format_func=lambda x:
                    x["staff_name"] + " (" + x["staff_code"] + ")"
                )

                conductor_choice = st.selectbox(
                    "Select Conductor",
                    conductors,
                    format_func=lambda x:
                    x["staff_name"] + " (" + x["staff_code"] + ")"
                )

                service_date = st.date_input("Service Date")

                departure_time = st.time_input("Departure Time")

                arrival_time = st.time_input("Arrival Time")

                add_trip = st.form_submit_button(
                    "📅 Create Trip Assignment",
                    type="primary",
                    use_container_width=True
                )

                if add_trip:

                    if not trip_code:

                        st.error("Enter a trip code.")

                    elif arrival_time <= departure_time:

                        st.error(
                            "Arrival time must be later than departure time."
                        )

                    else:

                        connection = None

                        try:

                            connection = get_connection()

                            connection.execute(
                                """
                                INSERT INTO trip_assignments
                                (
                                    trip_code,
                                    bus_id,
                                    route_id,
                                    driver_id,
                                    conductor_id,
                                    service_date,
                                    departure_time,
                                    arrival_time
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    trip_code,
                                    bus_choice["bus_id"],
                                    route_choice["route_id"],
                                    driver_choice["staff_id"],
                                    conductor_choice["staff_id"],
                                    str(service_date),
                                    departure_time.strftime("%H:%M"),
                                    arrival_time.strftime("%H:%M")
                                )
                            )

                            connection.commit()

                            st.success(
                                "Trip assignment created successfully!"
                            )

                            st.rerun()

                        except Exception as error:

                            st.error(f"Could not create trip: {error}")

                        finally:

                            if connection is not None:
                                connection.close()

        st.divider()

        st.subheader("📋 Scheduled Trips")

        connection = get_connection()

        try:

            trips_table = pd.read_sql_query(
                """
                SELECT
                    t.trip_code,
                    b.registration_number,
                    r.route_name,
                    d.staff_name AS driver,
                    c.staff_name AS conductor,
                    t.service_date,
                    t.departure_time,
                    t.arrival_time
                FROM trip_assignments t
                JOIN buses b ON t.bus_id = b.bus_id
                JOIN routes r ON t.route_id = r.route_id
                JOIN staff d ON t.driver_id = d.staff_id
                JOIN staff c ON t.conductor_id = c.staff_id
                ORDER BY t.trip_id DESC
                """,
                connection
            )

        finally:

            connection.close()

        st.dataframe(
            trips_table,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# END OF PART 2
# PART 3 WILL CONTINUE BELOW THIS LINE
# ==================================================

# ============================================================
# PART 3: DRIVER MONITORING + ANALYTICS DASHBOARD
# ============================================================


# ------------------------------------------------------------
# 1. DRIVER MONITORING PAGE
# ------------------------------------------------------------

elif page == "Driver Monitoring":

    dashboard_header(
        "📷",
        "Driver Monitoring",
        "Live driver fatigue detection and safety monitoring."
    )

    st.markdown("### 🚌 Select a Trip")

    conn = get_connection()

    try:
        trips_df = pd.read_sql_query(
            "SELECT * FROM trip_assignments",
            conn
        )
    finally:
        conn.close()

    if trips_df.empty:

        st.warning(
            "No trips are available. Please create a trip "
            "assignment in the Transport Department page first."
        )

    else:

        if "trip_id" not in trips_df.columns:

            st.error(
                "The trip_assignments table does not contain "
                "a trip_id column."
            )

        else:

            trip_ids = trips_df["trip_id"].tolist()

            def format_trip(trip_id):
                trip_row = trips_df[
                    trips_df["trip_id"] == trip_id
                ].iloc[0]

                details = [f"Trip ID: {trip_id}"]

                for column in [
                    "bus_id",
                    "driver_id",
                    "route_id",
                    "service_date",
                    "departure_time"
                ]:
                    if (
                        column in trips_df.columns
                        and pd.notna(trip_row[column])
                    ):
                        details.append(
                            f"{column.replace('_', ' ').title()}: "
                            f"{trip_row[column]}"
                        )

                return " | ".join(details)

            selected_trip_id = st.selectbox(
                "Choose the trip to monitor",
                options=trip_ids,
                format_func=format_trip
            )

            st.divider()

            # Webcam monitoring
            st.markdown("### 📹 Live Driver Camera")
            st.info(
                "Allow camera permission in your browser when prompted. "
                "Keep your face clearly visible to the camera."
            )

            # Refresh the displayed WebRTC status without changing detection logic.
            st_autorefresh(interval=3000, key="driveguard-alert-state-poll")

            webrtc_ctx = webrtc_streamer(
                key="driveguard-main-dashboard-camera",
                video_processor_factory=lambda: DriveGuardVideoProcessor(
                    selected_trip_id
                ),
                rtc_configuration={
                    "iceServers": [
                        {"urls": ["stun:stun.l.google.com:19302"]}
                    ]
                },
                media_stream_constraints={"video": True, "audio": False},
            )

            # Read the latest alert flag produced by the WebRTC worker.
            video_processor = getattr(webrtc_ctx, "video_processor", None)
            browser_alert_active = bool(
                getattr(video_processor, "alert_active", False)
            )
            browser_alert_reason = getattr(
                video_processor, "alert_reason", ""
            )

            if browser_alert_active:
                st.error("🚨 DRIVER WARNING: " + (browser_alert_reason or "Check driver status"))
            else:
                st.success("Driver status is normal. No active warning.")

            # Browser-side persistent audio controls. The audio element is
            # stored in the parent page so Streamlit reruns do not destroy it.
            st.markdown("### 🔊 Browser Alert Sound")

            if os.path.isfile(ALERT_SOUND_FILE):
                try:
                    with open(ALERT_SOUND_FILE, "rb") as sound_file:
                        audio_b64 = base64.b64encode(
                            sound_file.read()
                        ).decode("ascii")

                    alert_active_js = "true" if browser_alert_active else "false"
                    alert_reason_js = browser_alert_reason or "Driver warning detected"

                    audio_html = f"""
                    <div style="font-family:Arial,sans-serif;padding:8px;
                                border:1px solid #DCE5DF;border-radius:12px;">
                      <button id="dgEnableSound" type="button"
                        style="background:#477C78;color:white;border:0;
                        border-radius:8px;padding:11px 14px;font-weight:bold;
                        cursor:pointer;margin-right:6px;">
                        🔊 Enable Sound Alerts / Test
                      </button>
                      <button id="dgStopSound" type="button"
                        style="background:#64736E;color:white;border:0;
                        border-radius:8px;padding:11px 14px;cursor:pointer;">
                        🔇 Stop Sound
                      </button>
                      <div id="dgSoundStatus" style="margin-top:9px;font-size:13px;">
                        Click Enable Sound Alerts once to allow browser audio.
                      </div>
                    </div>
                    <script>
                    (() => {{
                      const status = document.getElementById("dgSoundStatus");
                      const enableButton = document.getElementById("dgEnableSound");
                      const stopButton = document.getElementById("dgStopSound");
                      const alertActive = {alert_active_js};
                      const alertReason = {alert_reason_js!r};
                      const audioSource = "data:audio/wav;base64,{audio_b64}";
                      let audio;
                      let parentWindow;
                      try {{
                        parentWindow = window.parent;
                        const parentDocument = parentWindow.document;
                        audio = parentDocument.getElementById("driveguardPersistentAudio");
                        if (!audio) {{
                          audio = parentDocument.createElement("audio");
                          audio.id = "driveguardPersistentAudio";
                          audio.preload = "auto";
                          audio.src = audioSource;
                          audio.style.display = "none";
                          parentDocument.body.appendChild(audio);
                        }}
                      }} catch (error) {{
                        status.textContent = "Could not initialize browser audio. Open the app directly in Chrome.";
                        return;
                      }}

                      enableButton.addEventListener("click", async () => {{
                        parentWindow.__driveguardSoundEnabled = true;
                        audio.loop = alertActive;
                        try {{
                          audio.currentTime = 0;
                          await audio.play();
                          status.textContent = alertActive
                            ? "Alert sound playing: " + alertReason
                            : "Sound test started. Alerts are enabled.";
                        }} catch (error) {{
                          status.textContent = "Browser blocked audio. Check Chrome site sound permissions and click Enable again.";
                        }}
                      }});

                      stopButton.addEventListener("click", () => {{
                        parentWindow.__driveguardSoundEnabled = false;
                        audio.pause();
                        audio.currentTime = 0;
                        status.textContent = "Sound stopped and disabled.";
                      }});

                      const enabled = Boolean(parentWindow.__driveguardSoundEnabled);
                      const wasAlertActive = Boolean(parentWindow.__driveguardAlertWasActive);
                      if (alertActive) {{
                        status.textContent = "DRIVER WARNING: " + alertReason;
                        if (enabled) {{
                          audio.loop = true;
                          if (audio.paused) {{
                            audio.play().catch(() => {{
                              status.textContent += " — click Enable Sound Alerts to permit playback.";
                            }});
                          }}
                        }} else {{
                          status.textContent += " — click Enable Sound Alerts to hear the warning.";
                        }}
                      }} else if (wasAlertActive) {{
                        audio.pause();
                        audio.currentTime = 0;
                        status.textContent = "Warning ended. Sound alerts are waiting.";
                      }} else if (enabled && audio.paused) {{
                        status.textContent = "Sound alerts enabled and waiting for a warning.";
                      }}
                      parentWindow.__driveguardAlertWasActive = alertActive;
                    }})();
                    </script>
                    """
                    components.html(audio_html, height=105, scrolling=False)

                except Exception as audio_error:
                    st.error(f"Could not load alert.wav: {audio_error}")
            else:
                st.error("alert.wav is missing. Place it in the same folder as app.py.")

            st.caption(
                "Monitoring checks for prolonged eye closure, repeated "
                "yawning, and face-not-detected conditions."
            )

            st.warning(
                "Prototype notice: This system supports driver monitoring "
                "and should not replace proper driver supervision."
            )


# ------------------------------------------------------------
# 2. ANALYTICS DASHBOARD PAGE
# ------------------------------------------------------------

elif page == "Analytics Dashboard":

    dashboard_header(
        "📊",
        "Analytics Dashboard",
        "Understand fleet safety, incident history, and driver performance."
    )

    # Select analytics period
    period = st.selectbox(
        "Select Analytics Period",
        [
            "Last 7 days",
            "Last 30 days",
            "All time"
        ]
    )

    # Fetch incident records
    conn = get_connection()

    try:
        incidents_df = pd.read_sql_query(
            "SELECT * FROM incidents",
            conn
        )
    finally:
        conn.close()

    if incidents_df.empty:

        st.info(
            "No incidents have been recorded yet. "
            "Start driver monitoring to generate incident data."
        )

    else:

        # ----------------------------------------------------
        # Prepare incident data
        # ----------------------------------------------------

        incidents_df = incidents_df.copy()

        # Find the timestamp column
        timestamp_column = None

        for column in [
            "created_at",
            "incident_time",
            "timestamp",
            "created_on"
        ]:
            if column in incidents_df.columns:
                timestamp_column = column
                break

        if timestamp_column:

            # Parse all timestamps as timezone-aware UTC values.
            # This prevents comparisons between timezone-aware and
            # timezone-naive pandas timestamps.
            incidents_df["_date"] = pd.to_datetime(
                incidents_df[timestamp_column],
                errors="coerce",
                utc=True
            )

        else:

            incidents_df["_date"] = pd.to_datetime(
                pd.Series([pd.NaT] * len(incidents_df)),
                utc=True
            )

        # Apply selected period
        if period != "All time":

            if incidents_df["_date"].notna().any():

                days = 7 if period == "Last 7 days" else 30

                cutoff_date = (
                    pd.Timestamp.now(tz="UTC") -
                    pd.Timedelta(days=days)
                )

                incidents_df = incidents_df[
                    incidents_df["_date"] >= cutoff_date
                ].copy()

            else:

                st.warning(
                    "Incident timestamps are unavailable. "
                    "Showing all recorded incidents."
                )

        # Normalize text columns
        if "severity" in incidents_df.columns:

            incidents_df["_severity"] = (
                incidents_df["severity"]
                .astype(str)
                .str.strip()
                .str.upper()
            )

        else:

            incidents_df["_severity"] = "UNKNOWN"

        if "status" in incidents_df.columns:

            incidents_df["_status"] = (
                incidents_df["status"]
                .astype(str)
                .str.strip()
                .str.upper()
            )

        else:

            incidents_df["_status"] = "UNKNOWN"

        # ----------------------------------------------------
        # Calculate main metrics
        # ----------------------------------------------------

        total_alerts = len(incidents_df)

        critical_incidents = len(
            incidents_df[
                incidents_df["_severity"] == "CRITICAL"
            ]
        )

        active_incidents = len(
            incidents_df[
                incidents_df["_status"] == "ACTIVE"
            ]
        )

        if "driver_id" in incidents_df.columns:

            drivers_monitored = incidents_df[
                "driver_id"
            ].nunique()

        else:

            drivers_monitored = 0

        st.markdown("### 📌 Fleet Safety Overview")

        metric1, metric2, metric3, metric4 = st.columns(4)

        metric1.metric(
            "Total Alerts",
            total_alerts
        )

        metric2.metric(
            "Critical Incidents",
            critical_incidents
        )

        metric3.metric(
            "Active Incidents",
            active_incidents
        )

        metric4.metric(
            "Drivers Involved",
            drivers_monitored
        )

        st.divider()

        # ----------------------------------------------------
        # Daily incident trend
        # ----------------------------------------------------

        st.markdown("### 📈 Daily Incident Trends")

        if incidents_df["_date"].notna().any():

            daily_data = incidents_df.dropna(
                subset=["_date"]
            ).copy()

            daily_data["_day"] = (
                daily_data["_date"].dt.date
            )

            daily_trend = (
                daily_data.groupby("_day")
                .size()
                .reset_index(name="Incidents")
            )

            daily_trend = daily_trend.set_index("_day")

            st.line_chart(
                daily_trend,
                use_container_width=True
            )

        else:

            st.info(
                "Daily trends will appear after valid incident "
                "timestamps are recorded."
            )

        st.divider()

        # ----------------------------------------------------
        # Incident type chart
        # ----------------------------------------------------

        st.markdown("### 📊 Incident Types")

        incident_type_column = None

        for column in [
            "incident_type",
            "event_type",
            "alert_type",
            "type"
        ]:
            if column in incidents_df.columns:
                incident_type_column = column
                break

        if incident_type_column:

            type_data = (
                incidents_df[incident_type_column]
                .fillna("Unknown")
                .astype(str)
                .value_counts()
            )

            st.bar_chart(
                type_data,
                use_container_width=True
            )

        else:

            st.info(
                "Incident type information is not available "
                "in the current database records."
            )

        st.divider()

        # ----------------------------------------------------
        # Driver safety scores
        # ----------------------------------------------------

        st.markdown("### 🛡️ Driver Safety Indicators")

        st.caption(
            "Prototype calculation only: 100 points are reduced "
            "by 10 for each critical incident and 4 for each "
            "other incident. This is not a validated safety score."
        )

        if "driver_id" in incidents_df.columns:

            score_data = incidents_df.copy()

            score_data["_penalty"] = (
                score_data["_severity"]
                .apply(
                    lambda severity:
                    10 if severity == "CRITICAL" else 4
                )
            )

            driver_scores = (
                score_data.groupby("driver_id")
                .agg(
                    Total_Incidents=("driver_id", "size"),
                    Total_Penalty=("_penalty", "sum")
                )
                .reset_index()
            )

            driver_scores["Safety_Score"] = (
                100 - driver_scores["Total_Penalty"]
            ).clip(0, 100)

            driver_scores = driver_scores[
                [
                    "driver_id",
                    "Total_Incidents",
                    "Safety_Score"
                ]
            ]

            driver_scores = driver_scores.rename(
                columns={
                    "driver_id": "Driver ID",
                    "Total_Incidents": "Total Incidents",
                    "Safety_Score": "Prototype Safety Score"
                }
            )

            st.dataframe(
                driver_scores,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Driver IDs are not available for calculating "
                "driver safety indicators."
            )

        st.divider()

        # ----------------------------------------------------
        # Recent incident history
        # ----------------------------------------------------

        st.markdown("### 🕒 Recent Incident Records")

        recent_incidents = incidents_df.copy()

        if "_date" in recent_incidents.columns:

            recent_incidents = recent_incidents.sort_values(
                by="_date",
                ascending=False,
                na_position="last"
            )

        # Remove internal helper columns
        recent_incidents = recent_incidents.drop(
            columns=[
                "_date",
                "_severity",
                "_status"
            ],
            errors="ignore"
        )

        st.dataframe(
            recent_incidents.head(20),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Analytics are calculated from the incident records "
            "currently stored in your DriveGuard AI database."
        )

# ============================================================
# END OF PART 3
# PART 4: CONDUCTOR DASHBOARD WILL CONTINUE BELOW THIS LINE
# ============================================================

# ============================================================
# PART 4: CONDUCTOR DASHBOARD
# ============================================================

elif page == "Conductor Dashboard":

    dashboard_header(
        "🧑‍✈️",
        "Conductor Dashboard",
        "View safety alerts, verify incidents, and acknowledge them."
    )

    # --------------------------------------------------------
    # Refresh incident records
    # --------------------------------------------------------

    refresh_col, info_col = st.columns([1, 3])

    with refresh_col:

        if st.button(
            "🔄 Refresh Incidents",
            use_container_width=True
        ):
            st.rerun()

    with info_col:

        st.caption(
            "Refresh the dashboard to view the latest incident records."
        )

    # --------------------------------------------------------
    # Fetch incidents
    # --------------------------------------------------------

    try:

        active_reports = get_active_incidents()

        all_reports = get_incident_reports(limit=500)

        active_df = pd.DataFrame(active_reports)

        history_df = pd.DataFrame(all_reports)

    except Exception as e:

        st.error(
            f"Unable to load incident records: {e}"
        )

        active_df = pd.DataFrame()

        history_df = pd.DataFrame()

    # --------------------------------------------------------
    # Calculate incident metrics
    # --------------------------------------------------------

    if not history_df.empty:

        if "status" in history_df.columns:

            status_values = (
                history_df["status"]
                .astype(str)
                .str.strip()
                .str.upper()
            )

            unacknowledged_count = len(
                history_df[
                    status_values.isin(
                        ["ACTIVE", "UNACKNOWLEDGED"]
                    )
                ]
            )

        else:

            unacknowledged_count = 0

        if "severity" in history_df.columns:

            severity_values = (
                history_df["severity"]
                .astype(str)
                .str.strip()
                .str.upper()
            )

            critical_count = len(
                history_df[
                    severity_values == "CRITICAL"
                ]
            )

        else:

            critical_count = 0

    else:

        unacknowledged_count = 0

        critical_count = 0

    active_count = len(active_df)

    st.markdown("### 📌 Incident Summary")

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Active Incidents",
        active_count
    )

    metric2.metric(
        "Unacknowledged Incidents",
        unacknowledged_count
    )

    metric3.metric(
        "Critical Incidents",
        critical_count
    )

    st.divider()

    # --------------------------------------------------------
    # Active incidents
    # --------------------------------------------------------

    st.markdown("### 🚨 Active Incidents")

    if active_df.empty:

        st.success(
            "No active incidents at the moment."
        )

    else:

        st.dataframe(
            active_df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # ----------------------------------------------------
        # Incident acknowledgement
        # ----------------------------------------------------

        st.markdown("### ✅ Acknowledge an Incident")

        if "incident_id" not in active_df.columns:

            st.error(
                "The incident_id column is missing from the "
                "active incident records."
            )

        else:

            incident_ids = active_df[
                "incident_id"
            ].tolist()

            selected_incident_id = st.selectbox(
                "Select an incident",
                options=incident_ids,
                key="conductor_selected_incident"
            )

            st.markdown(
                "#### Conductor Verification"
            )

            conductor_code = st.text_input(
                "Enter your conductor staff code",
                type="password",
                placeholder="Enter conductor code",
                key="conductor_staff_code"
            )

            if st.button(
                "✔ Verify and Acknowledge",
                use_container_width=True
            ):

                if not conductor_code.strip():

                    st.warning(
                        "Please enter your conductor staff code."
                    )

                else:

                    # ----------------------------------------
                    # Validate conductor staff code
                    # ----------------------------------------

                    conn = get_connection()

                    try:

                        staff_row = conn.execute(
                            """
                            SELECT *
                            FROM staff
                            WHERE staff_code = ?
                            """,
                            (conductor_code.strip(),)
                        ).fetchone()

                        if staff_row is None:

                            st.error(
                                "Invalid conductor staff code."
                            )

                        else:

                            staff_data = dict(staff_row)

                            role_value = str(
                                staff_data.get("role", "")
                            ).strip().upper()

                            if role_value != "CONDUCTOR":

                                st.error(
                                    "This staff code does not belong "
                                    "to a conductor."
                                )

                            else:

                                # ----------------------------
                                # Validate trip assignment
                                # ----------------------------

                                incident_row = conn.execute(
                                    """
                                    SELECT trip_id
                                    FROM incidents
                                    WHERE incident_id = ?
                                    """,
                                    (selected_incident_id,)
                                ).fetchone()

                                if incident_row is None:

                                    st.error(
                                        "Selected incident was not found."
                                    )

                                else:

                                    incident_data = dict(
                                        incident_row
                                    )

                                    incident_trip_id = (
                                        incident_data.get("trip_id")
                                    )

                                    assignment = conn.execute(
                                        """
                                        SELECT *
                                        FROM trip_assignments
                                        WHERE trip_id = ?
                                          AND conductor_id = ?
                                        """,
                                        (
                                            incident_trip_id,
                                            staff_data.get("staff_id")
                                        )
                                    ).fetchone()

                                    if assignment is None:

                                        st.error(
                                            "This conductor is not assigned "
                                            "to the incident's trip."
                                        )

                                    else:

                                        # --------------------
                                        # Acknowledge incident
                                        # --------------------

                                        try:

                                            acknowledge_incident(
                                                selected_incident_id,
                                                staff_data.get("staff_id")
                                            )

                                            st.success(
                                                "Incident acknowledged "
                                                "successfully!"
                                            )

                                            st.rerun()

                                        except Exception as e:

                                            st.error(
                                                "Unable to acknowledge "
                                                f"the incident: {e}"
                                            )

                    except Exception as e:

                        st.error(
                            f"Verification error: {e}"
                        )

                    finally:

                        conn.close()

    st.divider()

    # --------------------------------------------------------
    # Incident history
    # --------------------------------------------------------

    st.markdown("### 📚 Incident History")

    if history_df.empty:

        st.info(
            "No incident history is available."
        )

    else:

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        "Conductor acknowledgement is recorded in the DriveGuard AI "
        "database. This dashboard is a prototype for demonstration."
    )


# ============================================================
# END OF DRIVEGUARD AI APPLICATION
# ============================================================
