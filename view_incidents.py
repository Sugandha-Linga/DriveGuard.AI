
from fleet_database import get_incident_reports

reports = get_incident_reports()

print("\n====== DRIVEGUARD INCIDENT REPORTS ======\n")

if not reports:
    print("No incidents recorded yet.")

for incident in reports:

    print("Incident ID:", incident["incident_id"])
    print("Bus:", incident["registration_number"])
    print("Route:", incident["route_name"])
    print("Driver:", incident["driver_name"])
    print("Fatigue Level:", incident["fatigue_level"])
    print("EAR:", incident["ear"])
    print("PERCLOS:", incident["perclos"])
    print("Closure Duration:", incident["closure_duration"])
    print("Status:", incident["status"])
    print("Created At:", incident["created_at"])
    print("Resolved At:", incident["resolved_at"])
    print("Message:", incident["message"])

    print("-----------------------------------------")
