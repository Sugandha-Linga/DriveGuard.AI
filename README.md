# 🚌 DriveGuard AI – Intelligent Driver Fatigue Detection & Fleet Safety System

**An AI-powered driver monitoring and fleet safety platform designed to detect driver fatigue in real time, generate critical safety alerts, and help transport departments manage fleet operations efficiently.**

---

## 📌 Project Overview

DriveGuard AI is a real-time driver fatigue detection and fleet safety management application developed to improve road safety, particularly in public transportation and commercial vehicle operations.

Driver fatigue, prolonged eye closure, repeated yawning, and loss of alertness can increase the risk of road accidents. Traditional monitoring methods often depend on manual supervision, which may not identify fatigue-related warning signs early enough.

To address this problem, DriveGuard AI uses computer vision and facial landmark-based monitoring to observe driver behavior through a live webcam.

When critical fatigue conditions are detected, the system generates alerts, records incidents in a database, and attempts to notify the concerned personnel through configured communication channels.

The platform also provides separate dashboards for transport departments, driver monitoring, fleet analytics, and conductors.

## 🎯 Project Objectives

- Detect driver fatigue through real-time facial monitoring.
- Identify prolonged eye closure and repeated yawning.
- Monitor whether the driver's face remains visible.
- Generate automatic audio alerts during critical situations.
- Record and manage safety incidents.
- Notify concerned personnel through email and SMS integrations when configured.
- Provide fleet management facilities for transport departments.
- Maintain incident history and display fleet safety analytics.

## ✨ Key Features

### 1. Real-Time Driver Monitoring
- Live webcam-based driver monitoring.
- Facial landmark-based fatigue analysis.
- Eye Aspect Ratio (EAR) monitoring.
- Mouth Aspect Ratio (MAR) monitoring.
- PERCLOS-based eye closure analysis.
- Driver status classification:
  - NORMAL
  - DROWSY
  - CRITICAL
  - NO FACE

### 2. Intelligent Fatigue Detection

The application monitors multiple driver behaviors to identify potential fatigue conditions.

| Detection condition | Alert threshold |
|---|---|
| Continuous eye closure | 3 seconds |
| Repeated yawning | 3 yawns within 60 seconds |
| Driver face not detected | 15 seconds |

When any of these critical conditions occur:
- A critical incident is created.
- An audio warning is activated.
- Incident information is stored in the database.
- Notification delivery is attempted through the configured notification service.

### 3. Transport Department Dashboard

Provides fleet administration facilities:

- Register and manage buses.
- Register drivers and conductors.
- Store staff contact details.
- Create and manage routes.
- Schedule bus trips.
- Assign buses, drivers, and conductors to trips.
- View fleet statistics.

### 4. Analytics Dashboard

Provides insights into fleet safety and incident records.

- Total recorded alerts.
- Critical incidents.
- Active incidents.
- Drivers involved in incidents.
- Daily incident trends.
- Incident type distribution.
- Prototype driver safety indicators.
- Recent incident history.

Analytics can be filtered by:
- Last 7 days.
- Last 30 days.
- All time.

### 5. Conductor Dashboard

Allows conductors to participate in incident management.

- View active incidents.
- View incident history.
- Verify conductor staff codes.
- Acknowledge incidents.
- Monitor unacknowledged and critical incidents.

### 6. Automated Notification System

The notification module supports:

- Email notifications through Gmail SMTP.
- SMS notifications through Twilio.
- WhatsApp integration through Twilio.

Notification services require the corresponding credentials and configuration.

### 7. Audio Alert System

- Automatic sound alerts during critical fatigue conditions.
- Continuous alert sound while a critical condition remains active.
- Manual sound testing.
- Stop alert sound functionality.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Streamlit | Interactive web application and dashboards |
| OpenCV | Video frame processing |
| MediaPipe / Facial Landmarks | Facial feature monitoring |
| EAR | Eye closure analysis |
| MAR | Mouth movement and yawning analysis |
| PERCLOS | Eye closure percentage analysis |
| Streamlit-WebRTC | Live webcam streaming |
| Pandas | Data processing and analytics |
| SQLite | Fleet and incident database |
| SMTP | Email notifications |
| Twilio | SMS and WhatsApp integration |
| HTML & CSS | Dashboard styling |

## 🏗️ System Architecture

```text
             LIVE DRIVER WEBCAM
                     |
                     v
             VIDEO STREAMING
              (WebRTC)
                     |
                     v
           FACIAL LANDMARK DETECTION
                     |
                     v
          DRIVER FATIGUE ANALYSIS
                     |
          +----------+----------+
          |          |          |
          v          v          v
       EAR/MAR    PERCLOS    FACE STATUS
          |          |          |
          +----------+----------+
                     |
                     v
             FATIGUE STATE
                ANALYSIS
                     |
          +----------+----------+
          |                     |
          v                     v
       NORMAL              CRITICAL
          |                     |
          v                     v
     CONTINUE              AUDIO ALERT
     MONITORING                  |
                                v
                         INCIDENT DATABASE
                                |
                                v
                        NOTIFICATION SERVICE
                                |
                      +---------+---------+
                      |         |         |
                      v         v         v
                    EMAIL      SMS     WHATSAPP
```

## 📂 Project Structure

```text
DriveGuard-AI/
│
├── app.py
│
├── driveguard_processor.py
├── driveguard_state.py
├── fleet_database.py
├── notification_service.py
│
├── alert.wav
│
├── requirements.txt
├── .env.example
├── .gitignore
│
└── README.md
```

**Note:** Keep all supporting Python modules required by the application in the repository. The structure above represents the main application files.

## ⚙️ Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/DriveGuard-AI.git
```

### Step 2: Navigate to the Project Directory

```bash
cd DriveGuard-AI
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .env
```

Activate the environment on Windows:

```bash
.env\Scripts\activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file in the project directory.

Add the required notification configuration:

```env
# Gmail SMTP Configuration
SMTP_EMAIL=your_email@gmail.com
SMTP_APP_PASSWORD=your_gmail_app_password

# Twilio SMS Configuration
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=your_twilio_number

# Twilio WhatsApp Configuration
TWILIO_WHATSAPP_NUMBER=your_whatsapp_sender
```

Only configure the services you intend to use.

**Important:** Never upload your actual `.env` file, passwords, API tokens, or credentials to GitHub.

### Step 6: Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access DriveGuard AI.

## 🚀 Application Workflow

1. The transport department registers buses, drivers, conductors, and routes.
2. A trip is created by assigning the required fleet and staff details.
3. The driver monitoring dashboard allows the user to select a scheduled trip.
4. The webcam captures the driver's face through a live video stream.
5. Facial features are analyzed to monitor eye closure, yawning, and face visibility.
6. The fatigue state manager evaluates the driver's condition.
7. When a critical condition is identified, the system generates an alert and records an incident.
8. The notification service attempts to send alerts through configured communication channels.
9. The conductor can view and acknowledge incidents.
10. The analytics dashboard provides an overview of recorded fleet safety incidents.

## 🔐 Security and Privacy

- Store sensitive credentials in environment variables.
- Do not commit API keys or passwords to GitHub.
- Obtain appropriate driver consent before webcam monitoring.
- Restrict access to sensitive fleet and staff information in production deployments.
- Follow applicable privacy and data protection requirements.

## ⚠️ Limitations

- The application is currently a prototype.
- Webcam access and a suitable camera are required for live monitoring.
- Notification delivery depends on external service configuration and availability.
- Audio playback behavior may vary depending on the operating system and deployment environment.
- Facial landmark monitoring can be affected by lighting, camera quality, face angle, and occlusion.
- The prototype safety score is an illustrative calculation, not a validated driver safety assessment.

**DriveGuard AI is designed as a driver safety assistance system and should not replace professional driver supervision or certified vehicle safety systems.**

## 🔮 Future Enhancements

- Integration with vehicle-mounted CCTV cameras.
- GPS-based live vehicle tracking.
- Advanced deep learning-based fatigue classification.
- Mobile application for transport authorities.
- Real-time fleet location visualization.
- Advanced reporting and predictive analytics.
- Role-based authentication and access control.
- Integration with emergency response systems.

## 👩‍💻 Project Information

**Project Name:** DriveGuard AI

**Domain:** Artificial Intelligence | Computer Vision | Road Safety | Fleet Management

**Project Type:** AI-Powered Web Application

**Primary Language:** Python

**Purpose:** To improve driver safety through real-time fatigue monitoring and intelligent fleet incident management.

---

### ⭐ Conclusion

DriveGuard AI combines computer vision, real-time monitoring, automated alerts, incident management, and fleet analytics into a single platform.

By identifying potential fatigue indicators and helping transport personnel respond to critical incidents, the system aims to contribute towards safer and smarter transportation.

**DriveGuard AI – Monitor Smart. Drive Safe. Save Lives.** 🚌
