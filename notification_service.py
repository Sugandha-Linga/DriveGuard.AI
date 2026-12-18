
import os
from dotenv import load_dotenv

load_dotenv("driveguard_secrets.env")
import smtplib
from email.message import EmailMessage

from twilio.rest import Client

from fleet_database import (
    get_trip_context,
    get_trip_passengers,
    save_notification,
)


# --------------------------------------------------
# 1. LOAD NOTIFICATION SETTINGS
# --------------------------------------------------

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")

MANAGER_PHONE = os.getenv("MANAGER_PHONE")
MANAGER_EMAIL = os.getenv("MANAGER_EMAIL")


def get_twilio_client():
    """Create a Twilio client when credentials are configured."""

    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        return None

    return Client(
        TWILIO_ACCOUNT_SID,
        TWILIO_AUTH_TOKEN
    )


# --------------------------------------------------
# 2. SAVE NOTIFICATION RESULT
# --------------------------------------------------

def log_notification(
    incident_id,
    trip_id,
    recipient_type,
    recipient_name,
    recipient,
    channel,
    message,
    status,
    provider_message_id=None,
    error_message=None
):
    """Save notification result in SQLite."""

    return save_notification(
        incident_id=incident_id,
        trip_id=trip_id,
        recipient_type=recipient_type,
        recipient_name=recipient_name,
        recipient=recipient,
        channel=channel,
        message=message,
        status=status,
        provider_message_id=provider_message_id,
        error_message=error_message
    )


# --------------------------------------------------
# 3. SEND SMS USING TWILIO
# --------------------------------------------------

def send_sms(
    phone,
    message,
    incident_id=None,
    trip_id=None,
    recipient_type="STAFF",
    recipient_name=None
):
    """Send an SMS and record its result."""

    status = "FAILED"
    provider_id = None
    error = None

    try:
        client = get_twilio_client()

        if client is None or not TWILIO_PHONE_NUMBER:
            raise ValueError("Twilio SMS credentials are not configured")

        if not phone:
            raise ValueError("Recipient phone number is missing")

        result = client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=phone
        )

        # SENT means accepted by Twilio, not confirmed delivered.
        status = "SENT"
        provider_id = result.sid

        print("SMS accepted by Twilio:", phone)

    except Exception as exc:
        error = str(exc)
        print("SMS sending failed:", error)

    log_notification(
        incident_id,
        trip_id,
        recipient_type,
        recipient_name,
        phone,
        "SMS",
        message,
        status,
        provider_id,
        error
    )

    return status == "SENT"


# --------------------------------------------------
# 4. SEND WHATSAPP USING TWILIO
# --------------------------------------------------

def send_whatsapp(
    phone,
    message,
    incident_id=None,
    trip_id=None,
    recipient_type="PASSENGER",
    recipient_name=None
):
    """Send a WhatsApp message and record its result."""

    status = "FAILED"
    provider_id = None
    error = None

    try:
        client = get_twilio_client()

        if client is None or not TWILIO_WHATSAPP_NUMBER:
            raise ValueError(
                "Twilio WhatsApp credentials are not configured"
            )

        if not phone:
            raise ValueError("Recipient phone number is missing")

        whatsapp_to = (
            phone if phone.startswith("whatsapp:")
            else "whatsapp:" + phone
        )

        whatsapp_from = (
            TWILIO_WHATSAPP_NUMBER
            if TWILIO_WHATSAPP_NUMBER.startswith("whatsapp:")
            else "whatsapp:" + TWILIO_WHATSAPP_NUMBER
        )

        result = client.messages.create(
            body=message,
            from_=whatsapp_from,
            to=whatsapp_to
        )

        status = "SENT"
        provider_id = result.sid

        print("WhatsApp message accepted:", phone)

    except Exception as exc:
        error = str(exc)
        print("WhatsApp sending failed:", error)

    log_notification(
        incident_id,
        trip_id,
        recipient_type,
        recipient_name,
        phone,
        "WHATSAPP",
        message,
        status,
        provider_id,
        error
    )

    return status == "SENT"


# --------------------------------------------------
# 5. SEND EMAIL USING GMAIL SMTP
# --------------------------------------------------

def send_email(
    email_address,
    subject,
    message,
    incident_id=None,
    trip_id=None,
    recipient_type="STAFF",
    recipient_name=None
):
    """Send an email using Gmail SMTP."""

    status = "FAILED"
    error = None

    try:
        if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
            raise ValueError("Gmail SMTP credentials are not configured")

        if not email_address:
            raise ValueError("Recipient email address is missing")

        email_message = EmailMessage()

        email_message["Subject"] = subject
        email_message["From"] = SMTP_EMAIL
        email_message["To"] = email_address

        email_message.set_content(message)

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
            server.send_message(email_message)

        status = "SENT"
        print("Email accepted by SMTP server:", email_address)

    except Exception as exc:
        error = str(exc)
        print("Email sending failed:", error)

    log_notification(
        incident_id,
        trip_id,
        recipient_type,
        recipient_name,
        email_address,
        "EMAIL",
        message,
        status,
        None,
        error
    )

    return status == "SENT"


# --------------------------------------------------
# 6. NOTIFY DRIVER, CONDUCTOR AND MANAGER
# --------------------------------------------------

def notify_staff(
    incident_id,
    trip_id,
    message
):
    """Send staff SMS and email notifications."""

    trip = get_trip_context(trip_id)

    if not trip:
        raise ValueError("Trip information not found")

    staff_members = [
        {
            "name": trip["driver_name"],
            "phone": trip.get("driver_phone"),
            "email": trip.get("driver_email"),
            "role": "DRIVER"
        },
        {
            "name": trip["conductor_name"],
            "phone": trip.get("conductor_phone"),
            "email": trip.get("conductor_email"),
            "role": "CONDUCTOR"
        }
    ]

    results = []

    for staff in staff_members:

        if staff["phone"]:
            results.append(
                send_sms(
                    staff["phone"],
                    message,
                    incident_id,
                    trip_id,
                    "STAFF",
                    staff["name"]
                )
            )

        if staff["email"]:
            results.append(
                send_email(
                    staff["email"],
                    "DriveGuard AI - Critical Driver Alert",
                    message,
                    incident_id,
                    trip_id,
                    "STAFF",
                    staff["name"]
                )
            )

    # Transport manager contact details come from environment settings.
    if MANAGER_PHONE:
        results.append(
            send_sms(
                MANAGER_PHONE,
                message,
                incident_id,
                trip_id,
                "MANAGER",
                "Transport Manager"
            )
        )

    if MANAGER_EMAIL:
        results.append(
            send_email(
                MANAGER_EMAIL,
                "DriveGuard AI - Critical Driver Alert",
                message,
                incident_id,
                trip_id,
                "MANAGER",
                "Transport Manager"
            )
        )

    return results


# --------------------------------------------------
# 7. NOTIFY PASSENGERS BY SMS
# --------------------------------------------------

def notify_passengers_sms(
    incident_id,
    trip_id,
    message
):
    """Send SMS only to passengers who opted in."""

    passengers = get_trip_passengers(
        trip_id,
        channel="SMS"
    )

    results = []

    for passenger in passengers:

        result = send_sms(
            passenger["phone"],
            message,
            incident_id,
            trip_id,
            "PASSENGER",
            passenger["passenger_name"]
        )

        results.append(result)

    print("Passenger SMS attempts:", len(results))

    return results


# --------------------------------------------------
# 8. NOTIFY PASSENGERS BY WHATSAPP
# --------------------------------------------------

def notify_passengers_whatsapp(
    incident_id,
    trip_id,
    message
):
    """Send WhatsApp only to passengers who opted in."""

    passengers = get_trip_passengers(
        trip_id,
        channel="WHATSAPP"
    )

    results = []

    for passenger in passengers:

        result = send_whatsapp(
            passenger["phone"],
            message,
            incident_id,
            trip_id,
            "PASSENGER",
            passenger["passenger_name"]
        )

        results.append(result)

    print("Passenger WhatsApp attempts:", len(results))

    return results


# --------------------------------------------------
# 9. SEND ALL NOTIFICATIONS FOR A CRITICAL INCIDENT
# --------------------------------------------------

def notify_critical_incident(
    incident_id,
    trip_id
):
    """Send staff and passenger alerts for a critical incident."""

    trip = get_trip_context(trip_id)

    if not trip:
        raise ValueError("Trip information not found")

    staff_message = (
        "DriveGuard AI CRITICAL ALERT\n"
        "A critical driver fatigue event has been detected.\n"
        f"Bus: {trip['registration_number']}\n"
        f"Route: {trip['route_name']}\n"
        f"Driver: {trip['driver_name']}\n"
        f"Trip: {trip['trip_code']}\n"
        "Please take appropriate safety action."
    )

    passenger_message = (
        "DriveGuard AI SAFETY NOTICE\n"
        "A driver safety concern has been detected. "
        "The bus team is checking the situation. "
        "Please remain seated and follow the conductor's instructions."
    )

    print("\nSending staff notifications...")

    staff_results = notify_staff(
        incident_id,
        trip_id,
        staff_message
    )

    print("\nSending passenger SMS...")

    passenger_sms_results = notify_passengers_sms(
        incident_id,
        trip_id,
        passenger_message
    )

    print("\nSending passenger WhatsApp...")

    passenger_whatsapp_results = notify_passengers_whatsapp(
        incident_id,
        trip_id,
        passenger_message
    )

    return {
        "staff": staff_results,
        "passenger_sms": passenger_sms_results,
        "passenger_whatsapp": passenger_whatsapp_results
    }
