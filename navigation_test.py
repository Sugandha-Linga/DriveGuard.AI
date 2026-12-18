
import streamlit as st

# Website configuration
st.set_page_config(
    page_title="DriveGuard AI",
    page_icon="🚌",
    layout="wide"
)

# Sidebar
st.sidebar.title("🚍 DriveGuard AI")
st.sidebar.write("Driver Safety Monitoring System")

# Navigation
page = st.sidebar.radio(
    "Main Navigation",
    [
        "Transport Department",
        "Driver Monitoring",
        "Conductor Dashboard"
    ]
)

# Page 1
if page == "Transport Department":

    st.title("🏢 Transport Department Dashboard")
    st.write("Welcome to the Transport Department.")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Buses", 0)
    col2.metric("Total Drivers", 0)
    col3.metric("Active Incidents", 0)

# Page 2
elif page == "Driver Monitoring":

    st.title("📷 Driver Monitoring")
    st.info("Driver camera monitoring will be integrated here.")

    if st.button("Start Monitoring"):
        st.success("Monitoring button tested.")

    if st.button("Stop Monitoring"):
        st.warning("Monitoring stopped.")

# Page 3
elif page == "Conductor Dashboard":

    st.title("🔔 Conductor Dashboard")
    st.info("Your existing conductor incident management will be integrated here.")
