
import sqlite3
from datetime import datetime, date


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DATABASE_NAME = "driveguard.db"


def get_connection():
    """Connect to the SQLite database."""

    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def current_timestamp():
    """Return the current local date and time."""

    return datetime.now().astimezone().isoformat(timespec="seconds")


# --------------------------------------------------
# 1. INITIALIZE DATABASE AND CREATE TABLES
# --------------------------------------------------

def initialize_database():

    connection = get_connection()
    cursor = connection.cursor()

    # BUS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS buses (
            bus_id INTEGER PRIMARY KEY AUTOINCREMENT,
            registration_number TEXT NOT NULL UNIQUE,
            bus_model TEXT,
            capacity INTEGER
        )
    """)

    # STAFF TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS staff (
            staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
            staff_code TEXT NOT NULL UNIQUE,
            staff_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK (
                role IN ('DRIVER', 'CONDUCTOR')
            ),
            phone TEXT,
            email TEXT
        )
    """)

    # Add email column to older databases if missing.
    staff_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(staff)"
        ).fetchall()
    ]

    if "email" not in staff_columns:
        cursor.execute(
            "ALTER TABLE staff ADD COLUMN email TEXT"
        )

    # ROUTES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS routes (
            route_id INTEGER PRIMARY KEY AUTOINCREMENT,
            route_name TEXT NOT NULL UNIQUE,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL
        )
    """)

    # TRIP ASSIGNMENTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trip_assignments (
            trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
            trip_code TEXT NOT NULL UNIQUE,
            bus_id INTEGER NOT NULL,
            route_id INTEGER NOT NULL,
            driver_id INTEGER NOT NULL,
            conductor_id INTEGER NOT NULL,
            service_date TEXT NOT NULL,
            departure_time TEXT,
            arrival_time TEXT,

            FOREIGN KEY (bus_id) REFERENCES buses(bus_id),
            FOREIGN KEY (route_id) REFERENCES routes(route_id),
            FOREIGN KEY (driver_id) REFERENCES staff(staff_id),
            FOREIGN KEY (conductor_id) REFERENCES staff(staff_id)
        )
    """)

    # INCIDENTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
            monitoring_session TEXT,
            trip_id INTEGER,
            bus_id INTEGER,
            route_id INTEGER,
            driver_id INTEGER,

            created_at TEXT NOT NULL,
            resolved_at TEXT,

            fatigue_level TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'ACTIVE',

            ear REAL,
            perclos REAL,
            closure_duration REAL,

            acknowledged_by INTEGER,
            acknowledged_at TEXT,

            message TEXT,

            FOREIGN KEY (trip_id)
                REFERENCES trip_assignments(trip_id),

            FOREIGN KEY (bus_id)
                REFERENCES buses(bus_id),

            FOREIGN KEY (route_id)
                REFERENCES routes(route_id),

            FOREIGN KEY (driver_id)
                REFERENCES staff(staff_id),

            FOREIGN KEY (acknowledged_by)
                REFERENCES staff(staff_id)
        )
    """)

    # --------------------------------------------------
    # NEW: PASSENGERS TABLE
    # --------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS passengers (
            passenger_id INTEGER PRIMARY KEY AUTOINCREMENT,

            passenger_name TEXT NOT NULL,
            phone TEXT NOT NULL,

            trip_id INTEGER NOT NULL,

            sms_consent INTEGER NOT NULL DEFAULT 0,
            whatsapp_consent INTEGER NOT NULL DEFAULT 0,

            is_active INTEGER NOT NULL DEFAULT 1,
            consent_updated_at TEXT,

            FOREIGN KEY (trip_id)
                REFERENCES trip_assignments(trip_id)
        )
    """)

    # --------------------------------------------------
    # NEW: NOTIFICATION HISTORY TABLE
    # --------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notification_logs (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,

            incident_id INTEGER,
            trip_id INTEGER,

            recipient_type TEXT NOT NULL,
            recipient_name TEXT,
            recipient TEXT,

            channel TEXT NOT NULL,
            message TEXT NOT NULL,

            status TEXT NOT NULL DEFAULT 'PENDING',

            provider_message_id TEXT,
            error_message TEXT,

            created_at TEXT NOT NULL,

            FOREIGN KEY (incident_id)
                REFERENCES incidents(incident_id),

            FOREIGN KEY (trip_id)
                REFERENCES trip_assignments(trip_id)
        )
    """)

    connection.commit()
    connection.close()

    print("DriveGuard AI database initialized successfully!")


# --------------------------------------------------
# 2. INSERT BUS DETAILS
# --------------------------------------------------

def insert_bus(registration_number, bus_model, capacity):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO buses (
            registration_number,
            bus_model,
            capacity
        )
        VALUES (?, ?, ?)
    """, (registration_number, bus_model, capacity))

    bus_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return bus_id


# --------------------------------------------------
# 3. INSERT STAFF DETAILS
# --------------------------------------------------

def insert_staff(staff_code, staff_name, role, phone=None, email=None):

    role = role.upper()

    if role not in ["DRIVER", "CONDUCTOR"]:
        raise ValueError("Role must be DRIVER or CONDUCTOR")

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO staff (
            staff_code,
            staff_name,
            role,
            phone,
            email
        )
        VALUES (?, ?, ?, ?, ?)
    """, (staff_code, staff_name, role, phone, email))

    staff_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return staff_id


# --------------------------------------------------
# 4. INSERT ROUTE DETAILS
# --------------------------------------------------

def insert_route(route_name, origin, destination):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO routes (
            route_name,
            origin,
            destination
        )
        VALUES (?, ?, ?)
    """, (route_name, origin, destination))

    route_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return route_id


# --------------------------------------------------
# 5. CREATE A SCHEDULED TRIP
# --------------------------------------------------

def create_trip_assignment(
    trip_code,
    bus_id,
    route_id,
    driver_id,
    conductor_id,
    service_date,
    departure_time,
    arrival_time
):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO trip_assignments (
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
    """, (
        trip_code,
        bus_id,
        route_id,
        driver_id,
        conductor_id,
        service_date,
        departure_time,
        arrival_time
    ))

    trip_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return trip_id


# --------------------------------------------------
# 6. GET TRIP INFORMATION
# --------------------------------------------------

def get_trip_context(trip_id):

    connection = get_connection()

    result = connection.execute("""
        SELECT
            t.trip_id,
            t.trip_code,
            t.service_date,
            t.departure_time,
            t.arrival_time,

            b.bus_id,
            b.registration_number,

            r.route_id,
            r.route_name,
            r.origin,
            r.destination,

            d.staff_id AS driver_id,
            d.staff_name AS driver_name,
            d.phone AS driver_phone,
            d.email AS driver_email,

            c.staff_id AS conductor_id,
            c.staff_name AS conductor_name,
            c.phone AS conductor_phone,
            c.email AS conductor_email

        FROM trip_assignments t

        JOIN buses b ON t.bus_id = b.bus_id
        JOIN routes r ON t.route_id = r.route_id
        JOIN staff d ON t.driver_id = d.staff_id
        JOIN staff c ON t.conductor_id = c.staff_id

        WHERE t.trip_id = ?
    """, (trip_id,)).fetchone()

    connection.close()

    return dict(result) if result else None


# --------------------------------------------------
# 6.1 GET TRIP ID USING TRIP CODE
# --------------------------------------------------

def get_trip_id_by_code(trip_code):

    connection = get_connection()

    result = connection.execute("""
        SELECT trip_id
        FROM trip_assignments
        WHERE trip_code = ?
    """, (trip_code,)).fetchone()

    connection.close()

    return result["trip_id"] if result else None


# --------------------------------------------------
# 7. CREATE A FATIGUE INCIDENT
# --------------------------------------------------

def create_incident(
    trip_id,
    monitoring_session,
    fatigue_level,
    ear=None,
    perclos=None,
    closure_duration=None,
    message=""
):

    connection = get_connection()
    cursor = connection.cursor()

    trip = get_trip_context(trip_id)

    if trip is None:
        connection.close()
        raise ValueError("Scheduled trip not found")

    cursor.execute("""
        INSERT INTO incidents (
            monitoring_session,
            trip_id,
            bus_id,
            route_id,
            driver_id,
            created_at,
            fatigue_level,
            status,
            ear,
            perclos,
            closure_duration,
            message
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        monitoring_session,
        trip_id,
        trip["bus_id"],
        trip["route_id"],
        trip["driver_id"],
        current_timestamp(),
        fatigue_level.upper(),
        "ACTIVE",
        ear,
        perclos,
        closure_duration,
        message
    ))

    incident_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return incident_id


# --------------------------------------------------
# 8. UPDATE AN EXISTING INCIDENT
# --------------------------------------------------

def update_incident(
    incident_id,
    fatigue_level=None,
    ear=None,
    perclos=None,
    closure_duration=None,
    status=None,
    message=None
):

    allowed_statuses = ["ACTIVE", "RESOLVED"]

    if status is not None:
        status = status.upper()

        if status not in allowed_statuses:
            raise ValueError("Status must be ACTIVE or RESOLVED")

    connection = get_connection()
    cursor = connection.cursor()

    updates = []
    values = []

    if fatigue_level is not None:
        updates.append("fatigue_level = ?")
        values.append(fatigue_level.upper())

    if ear is not None:
        updates.append("ear = ?")
        values.append(ear)

    if perclos is not None:
        updates.append("perclos = ?")
        values.append(perclos)

    if closure_duration is not None:
        updates.append("closure_duration = ?")
        values.append(closure_duration)

    if message is not None:
        updates.append("message = ?")
        values.append(message)

    if status is not None:
        updates.append("status = ?")
        values.append(status)

        if status == "RESOLVED":
            updates.append("resolved_at = ?")
            values.append(current_timestamp())

        else:
            updates.append("resolved_at = NULL")

    if not updates:
        connection.close()
        return False

    values.append(incident_id)

    query = (
        "UPDATE incidents SET "
        + ", ".join(updates)
        + " WHERE incident_id = ?"
    )

    cursor.execute(query, values)

    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return updated


# --------------------------------------------------
# 9. SAVE CONDUCTOR ACKNOWLEDGEMENT
# --------------------------------------------------

def acknowledge_incident(incident_id, conductor_id):

    connection = get_connection()
    cursor = connection.cursor()

    conductor = cursor.execute("""
        SELECT staff_id
        FROM staff
        WHERE staff_id = ?
        AND role = 'CONDUCTOR'
    """, (conductor_id,)).fetchone()

    if conductor is None:
        connection.close()
        raise ValueError("Valid conductor ID not found")

    cursor.execute("""
        UPDATE incidents

        SET acknowledged_by = ?,
            acknowledged_at = ?

        WHERE incident_id = ?
        AND status = 'ACTIVE'
        AND acknowledged_at IS NULL
    """, (
        conductor_id,
        current_timestamp(),
        incident_id
    ))

    acknowledged = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return acknowledged


# --------------------------------------------------
# 10. RETRIEVE INCIDENT REPORTS
# --------------------------------------------------

def get_incident_reports(limit=100):

    connection = get_connection()

    reports = connection.execute("""
        SELECT
            i.incident_id,
            i.monitoring_session,
            i.created_at,
            i.resolved_at,
            i.fatigue_level,
            i.status,
            i.ear,
            i.perclos,
            i.closure_duration,
            i.message,
            i.acknowledged_at,

            b.registration_number,

            r.route_name,

            d.staff_name AS driver_name,

            c.staff_name AS acknowledged_by_name

        FROM incidents i

        LEFT JOIN buses b ON i.bus_id = b.bus_id
        LEFT JOIN routes r ON i.route_id = r.route_id
        LEFT JOIN staff d ON i.driver_id = d.staff_id
        LEFT JOIN staff c ON i.acknowledged_by = c.staff_id

        ORDER BY i.incident_id DESC

        LIMIT ?
    """, (limit,)).fetchall()

    connection.close()

    return [dict(row) for row in reports]


# --------------------------------------------------
# 11. GET ACTIVE INCIDENTS
# --------------------------------------------------

def get_active_incidents():

    connection = get_connection()

    reports = connection.execute("""
        SELECT *
        FROM incidents
        WHERE status = 'ACTIVE'
        ORDER BY incident_id DESC
    """).fetchall()

    connection.close()

    return [dict(row) for row in reports]


# --------------------------------------------------
# 12. PASSENGER MANAGEMENT
# --------------------------------------------------

def insert_passenger(
    passenger_name,
    phone,
    trip_id,
    sms_consent=False,
    whatsapp_consent=False
):
    """Register a passenger and their messaging preferences."""

    if not passenger_name or not passenger_name.strip():
        raise ValueError("Passenger name is required")

    if not phone or not phone.strip():
        raise ValueError("Passenger phone number is required")

    connection = get_connection()
    cursor = connection.cursor()

    trip = cursor.execute("""
        SELECT trip_id
        FROM trip_assignments
        WHERE trip_id = ?
    """, (trip_id,)).fetchone()

    if trip is None:
        connection.close()
        raise ValueError("Trip not found")

    cursor.execute("""
        INSERT INTO passengers (
            passenger_name,
            phone,
            trip_id,
            sms_consent,
            whatsapp_consent,
            is_active,
            consent_updated_at
        )
        VALUES (?, ?, ?, ?, ?, 1, ?)
    """, (
        passenger_name.strip(),
        phone.strip(),
        trip_id,
        int(bool(sms_consent)),
        int(bool(whatsapp_consent)),
        current_timestamp()
    ))

    passenger_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return passenger_id


# --------------------------------------------------
# 13. GET PASSENGERS FOR A TRIP
# --------------------------------------------------

def get_trip_passengers(trip_id, channel=None):
    """Get active passengers for a particular trip.

    channel can be SMS, WHATSAPP or None.
    """

    connection = get_connection()

    query = """
        SELECT *
        FROM passengers
        WHERE trip_id = ?
        AND is_active = 1
    """

    if channel:
        channel = channel.upper()

        if channel == "SMS":
            query += " AND sms_consent = 1"

        elif channel == "WHATSAPP":
            query += " AND whatsapp_consent = 1"

        else:
            connection.close()
            raise ValueError(
                "Channel must be SMS, WHATSAPP or None"
            )

    passengers = connection.execute(
        query,
        (trip_id,)
    ).fetchall()

    connection.close()

    return [dict(row) for row in passengers]


# --------------------------------------------------
# 14. UPDATE PASSENGER CONSENT
# --------------------------------------------------

def update_passenger_consent(
    passenger_id,
    sms_consent,
    whatsapp_consent
):
    """Update passenger SMS and WhatsApp permissions."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE passengers

        SET sms_consent = ?,
            whatsapp_consent = ?,
            consent_updated_at = ?

        WHERE passenger_id = ?
    """, (
        int(bool(sms_consent)),
        int(bool(whatsapp_consent)),
        current_timestamp(),
        passenger_id
    ))

    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return updated


# --------------------------------------------------
# 15. DEACTIVATE PASSENGER
# --------------------------------------------------

def deactivate_passenger(passenger_id):
    """Deactivate passenger registration."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE passengers
        SET is_active = 0
        WHERE passenger_id = ?
    """, (passenger_id,))

    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return updated


# --------------------------------------------------
# 16. GET ALL ACTIVE PASSENGERS
# --------------------------------------------------

def get_all_passengers():

    connection = get_connection()

    passengers = connection.execute("""
        SELECT
            p.*,
            t.trip_code

        FROM passengers p

        LEFT JOIN trip_assignments t
            ON p.trip_id = t.trip_id

        WHERE p.is_active = 1

        ORDER BY p.passenger_id DESC
    """).fetchall()

    connection.close()

    return [dict(row) for row in passengers]


# --------------------------------------------------
# 17. SAVE NOTIFICATION HISTORY
# --------------------------------------------------

def save_notification(
    incident_id,
    trip_id,
    recipient_type,
    recipient_name,
    recipient,
    channel,
    message,
    status="PENDING",
    provider_message_id=None,
    error_message=None
):
    """Save notification delivery information."""

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO notification_logs (
            incident_id,
            trip_id,
            recipient_type,
            recipient_name,
            recipient,
            channel,
            message,
            status,
            provider_message_id,
            error_message,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        incident_id,
        trip_id,
        recipient_type,
        recipient_name,
        recipient,
        channel,
        message,
        status,
        provider_message_id,
        error_message,
        current_timestamp()
    ))

    notification_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return notification_id


# --------------------------------------------------
# 18. UPDATE NOTIFICATION STATUS
# --------------------------------------------------

def update_notification_status(
    notification_id,
    status,
    provider_message_id=None,
    error_message=None
):

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        UPDATE notification_logs

        SET status = ?,
            provider_message_id = ?,
            error_message = ?

        WHERE notification_id = ?
    """, (
        status,
        provider_message_id,
        error_message,
        notification_id
    ))

    updated = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return updated


# --------------------------------------------------
# 19. GET NOTIFICATION HISTORY
# --------------------------------------------------

def get_notification_history(limit=100):

    connection = get_connection()

    notifications = connection.execute("""
        SELECT *
        FROM notification_logs

        ORDER BY notification_id DESC

        LIMIT ?
    """, (limit,)).fetchall()

    connection.close()

    return [dict(row) for row in notifications]


# --------------------------------------------------
# 20. GET NOTIFICATION COUNTS
# --------------------------------------------------

def get_notification_counts():

    connection = get_connection()

    result = connection.execute("""
        SELECT
            COUNT(*) AS total_notifications,

            SUM(
                CASE WHEN status = 'SENT'
                THEN 1 ELSE 0 END
            ) AS sent_notifications,

            SUM(
                CASE WHEN status = 'FAILED'
                THEN 1 ELSE 0 END
            ) AS failed_notifications,

            SUM(
                CASE WHEN status = 'PENDING'
                THEN 1 ELSE 0 END
            ) AS pending_notifications

        FROM notification_logs
    """).fetchone()

    connection.close()

    return dict(result)


# --------------------------------------------------
# 21. INSERT DEMONSTRATION DATA
# --------------------------------------------------

def seed_demo_data():

    connection = get_connection()
    cursor = connection.cursor()

    # Demonstration bus
    cursor.execute("""
        INSERT OR IGNORE INTO buses (
            registration_number,
            bus_model,
            capacity
        )
        VALUES (?, ?, ?)
    """, ("TS01AB1234", "Demo Bus", 50))

    # Demonstration driver
    cursor.execute("""
        INSERT OR IGNORE INTO staff (
            staff_code,
            staff_name,
            role,
            phone
        )
        VALUES (?, ?, ?, ?)
    """, ("DRV001", "Driver 01", "DRIVER", None))

    # Demonstration conductor
    cursor.execute("""
        INSERT OR IGNORE INTO staff (
            staff_code,
            staff_name,
            role,
            phone
        )
        VALUES (?, ?, ?, ?)
    """, ("CON001", "Conductor 01", "CONDUCTOR", None))

    # Demonstration route
    cursor.execute("""
        INSERT OR IGNORE INTO routes (
            route_name,
            origin,
            destination
        )
        VALUES (?, ?, ?)
    """, (
        "Hyderabad - Karimnagar",
        "Hyderabad",
        "Karimnagar"
    ))

    # Get demonstration record IDs
    bus_id = cursor.execute("""
        SELECT bus_id
        FROM buses
        WHERE registration_number = ?
    """, ("TS01AB1234",)).fetchone()["bus_id"]

    driver_id = cursor.execute("""
        SELECT staff_id
        FROM staff
        WHERE staff_code = ?
    """, ("DRV001",)).fetchone()["staff_id"]

    conductor_id = cursor.execute("""
        SELECT staff_id
        FROM staff
        WHERE staff_code = ?
    """, ("CON001",)).fetchone()["staff_id"]

    route_id = cursor.execute("""
        SELECT route_id
        FROM routes
        WHERE route_name = ?
    """, ("Hyderabad - Karimnagar",)).fetchone()["route_id"]

    # Create demonstration trip
    cursor.execute("""
        INSERT OR IGNORE INTO trip_assignments (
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
    """, (
        "TRIP001",
        bus_id,
        route_id,
        driver_id,
        conductor_id,
        date.today().isoformat(),
        "08:00",
        "13:00"
    ))

    connection.commit()
    connection.close()

    print("Demonstration fleet data inserted successfully!")


# --------------------------------------------------
# 22. DATABASE TEST
# --------------------------------------------------

if __name__ == "__main__":

    initialize_database()

    seed_demo_data()

    print("\nDATABASE INITIALIZED")
    print("------------------------------")

    trip_id = get_trip_id_by_code("TRIP001")

    trip = get_trip_context(trip_id) if trip_id else None

    if trip:
        print("Demo trip:", trip["trip_code"])
        print("Bus:", trip["registration_number"])
        print("Route:", trip["route_name"])
        print("Driver:", trip["driver_name"])
        print("Conductor:", trip["conductor_name"])

    print("\nExisting incident reports:")

    reports = get_incident_reports()

    for report in reports:
        print(report)

    print("\nNotification counts:")
    print(get_notification_counts())

    print("\nDatabase setup completed!")
