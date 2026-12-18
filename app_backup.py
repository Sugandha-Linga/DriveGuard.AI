import streamlit as st
import pandas as pd

from fleet_database import (
    initialize_database,
    get_connection,
    get_incident_reports,
    get_active_incidents,
    acknowledge_incident,
)

st.set_page_config(
    page_title="DriveGuard AI | Conductor Dashboard",
    page_icon="🚌",
    layout="wide",
)

# Ensure the existing SQLite tables are available.
initialize_database()

st.title("🚌 DriveGuard AI")
st.subheader("Conductor Dashboard")
st.caption("Monitor driver safety incidents and acknowledge alerts.")

# Manual refresh keeps the dashboard simple and avoids adding dependencies.
col_refresh, col_note = st.columns([1, 4])
with col_refresh:
    if st.button("🔄 Refresh incidents", use_container_width=True):
        st.rerun()
with col_note:
    st.caption("Click Refresh incidents to load the latest camera-monitoring events.")

# Load active incident IDs and their joined display information.
active_rows = get_active_incidents()
all_reports = get_incident_reports(limit=500)

# Build a lookup from the active-incident rows. These rows include trip_id,
# which is needed to verify that the acknowledging conductor is assigned
# to the incident's trip.
active_by_id = {row["incident_id"]: row for row in active_rows}
active_ids = set(active_by_id.keys())
active_reports = [row for row in all_reports if row["incident_id"] in active_ids]

for row in active_reports:
    row["trip_id"] = active_by_id[row["incident_id"]].get("trip_id")

# Summary cards
active_count = len(active_reports)
unacknowledged_count = sum(1 for row in active_reports if row.get("acknowledged_at") is None)
critical_count = sum(1 for row in active_reports if str(row.get("fatigue_level", "")).upper() == "CRITICAL")

m1, m2, m3 = st.columns(3)
m1.metric("Active incidents", active_count)
m2.metric("Awaiting acknowledgement", unacknowledged_count)
m3.metric("Critical incidents", critical_count)

st.divider()
st.header("Active incidents")

if not active_reports:
    st.success("There are currently no active incidents in the database.")
else:
    display_rows = []
    for incident in active_reports:
        display_rows.append({
            "Incident ID": incident.get("incident_id"),
            "Alert type": incident.get("fatigue_level"),
            "Bus": incident.get("registration_number"),
            "Route": incident.get("route_name"),
            "Driver": incident.get("driver_name"),
            "Detected at": incident.get("created_at"),
            "Acknowledged by": incident.get("acknowledged_by_name") or "Not acknowledged",
            "Acknowledged at": incident.get("acknowledged_at") or "—",
            "Message": incident.get("message") or "—",
        })
    st.dataframe(pd.DataFrame(display_rows), use_container_width=True, hide_index=True)

    st.subheader("Acknowledge an incident")
    incident_options = {
        f'#{row["incident_id"]} — {row.get("fatigue_level", "ALERT")} — {row.get("registration_number") or "Unknown bus"}': row
        for row in active_reports
        if row.get("acknowledged_at") is None
    }

    if not incident_options:
        st.info("All current active incidents have already been acknowledged. They remain active until the monitoring system resolves them.")
    else:
        selected_label = st.selectbox("Select an incident", list(incident_options.keys()))
        conductor_code = st.text_input("Conductor staff code", placeholder="Example: CON001").strip().upper()

        if st.button("Acknowledge selected incident", type="primary"):
            if not conductor_code:
                st.error("Enter your conductor staff code.")
            else:
                connection = get_connection()
                conductor = connection.execute(
                    "SELECT staff_id, staff_name FROM staff WHERE staff_code = ? AND role = 'CONDUCTOR'",
                    (conductor_code,),
                ).fetchone()

                selected_incident = incident_options[selected_label]
                assignment = None
                if conductor is not None:
                    assignment = connection.execute(
                        "SELECT conductor_id FROM trip_assignments WHERE trip_id = ?",
                        (selected_incident.get("trip_id"),),
                    ).fetchone()
                connection.close()

                if conductor is None:
                    st.error("Conductor code not found. Check the code and try again.")
                elif assignment is None or assignment["conductor_id"] != conductor["staff_id"]:
                    st.error("This incident is not assigned to the conductor code entered.")
                else:
                    try:
                        saved = acknowledge_incident(
                            selected_incident["incident_id"],
                            conductor["staff_id"],
                        )
                        if saved:
                            st.success(f"Incident acknowledged by {conductor['staff_name']}.")
                            st.info("Acknowledgement is recorded separately. The incident remains ACTIVE until it is resolved by the monitoring system.")
                            st.rerun()
                        else:
                            st.warning("This incident may already be acknowledged or resolved. Refresh and check its status.")
                    except ValueError as error:
                        st.error(str(error))

st.divider()
st.header("Recent incident history")
history = get_incident_reports(limit=100)
if history:
    history_rows = []
    for incident in history:
        history_rows.append({
            "Incident ID": incident.get("incident_id"),
            "Alert type": incident.get("fatigue_level"),
            "Bus": incident.get("registration_number"),
            "Route": incident.get("route_name"),
            "Driver": incident.get("driver_name"),
            "Status": incident.get("status"),
            "Detected at": incident.get("created_at"),
            "Resolved at": incident.get("resolved_at") or "—",
            "Acknowledged by": incident.get("acknowledged_by_name") or "—",
            "Acknowledged at": incident.get("acknowledged_at") or "—",
        })
    st.dataframe(pd.DataFrame(history_rows), use_container_width=True, hide_index=True)
else:
    st.info("No incidents have been recorded yet.")

st.caption("Prototype dashboard. Acknowledgement confirms that the conductor has seen an alert; it does not confirm that the driver is safe.")
