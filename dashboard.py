import os
import requests
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API = os.getenv("DASHBOARD_API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="Sanity Go/No-Go", page_icon="🛡️", layout="wide")
st.title("🛡️ Application Test Management")
st.caption("Application setup and execution history for Phase 2 functional tests and Phase 3 regression testing")

def api_get(path):
    response = requests.get(f"{API}{path}", timeout=15)
    response.raise_for_status()
    return response.json()

def api_post(path, payload):
    response = requests.post(f"{API}{path}", json=payload, timeout=30)
    response.raise_for_status()
    return response.json()

try:
    applications = api_get("/applications")
    runs = api_get("/runs")
except Exception as exc:
    st.error(f"Cannot connect to backend at {API}. Start the FastAPI server first. Details: {exc}")
    st.stop()

setup_tab, history_tab, guide_tab = st.tabs(["Application Registry", "Execution History", "Setup Guide"])
with setup_tab:
    st.subheader("Register application")
    with st.form("register_app"):
        name = st.text_input("Application name", placeholder="Customer Portal")
        url = st.text_input("Base URL", placeholder="https://qa.example.com")
        environment = st.selectbox("Environment", ["QA", "UAT", "Development", "Staging", "Production"])
        submitted = st.form_submit_button("Register application", type="primary")
        if submitted:
            if not name.strip() or not url.strip():
                st.error("Application name and base URL are required.")
            else:
                try:
                    created = api_post("/applications", {
                        "name": name.strip(), "base_url": url.strip(),
                        "environment": environment, "api_health_urls": [], "enabled": True,
                    })
                    st.success(f"Registered {created['name']} (ID: {created['id']}).")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Registration failed: {exc}")
    st.divider()
    st.subheader("Registered applications")
    if applications:
        st.dataframe(pd.DataFrame(applications), use_container_width=True, hide_index=True)
    else:
        st.info("No applications registered yet. Register an application to start creating Phase 2 test suites.")
with history_tab:
    st.subheader("Functional and regression execution history")
    if runs:
        st.dataframe(pd.DataFrame(runs), use_container_width=True, hide_index=True)
    else:
        st.info("No Phase 2 or Phase 3 executions recorded yet.")
with guide_tab:
    st.markdown("""
### Workflow
1. Register your QA/UAT application in **Application Registry**.
2. Open `dashboard_phase2.py` to create module suites and functional UI/API test cases.
3. Open `dashboard_phase3.py` to generate API checks, run selective regression, compare builds and inspect failures.

The former Phase 1 smoke-test runner, browser checks and deployment smoke webhook have been removed. This dashboard does not execute tests.
""")
