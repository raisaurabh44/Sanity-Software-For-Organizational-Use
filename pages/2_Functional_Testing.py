import json
import os
import requests
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API = os.getenv("DASHBOARD_API_URL", "http://127.0.0.1:8000").rstrip("/")
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://sanity-software-frontend.onrender.com")
st.set_page_config(page_title="Saurabh Pvt Ltd | Functional Testing", page_icon="🧪", layout="wide")
st.title("Saurabh Pvt Ltd")
st.subheader("Functional Testing & Quality Dashboard")
st.caption("Create, execute, review and delete your own test cases.")

def request_json(method, path, **kwargs):
    response = requests.request(method, API + path, timeout=240, **kwargs)
    try:
        payload = response.json()
    except ValueError:
        payload = {"detail": response.text[:1000] or "Empty server response"}
    if response.status_code >= 400:
        detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
        raise RuntimeError(f"HTTP {response.status_code}: {detail}")
    return payload

def get(path): return request_json("GET", path)
def post(path, body): return request_json("POST", path, json=body)

try:
    apps = get("/applications")
except Exception as exc:
    st.error(f"Backend unavailable: {exc}")
    st.stop()

app = next((item for item in apps if item["name"] == "Saurabh Pvt Ltd"), None)
if app is None:
    st.info("Register the test application to begin.")
    with st.form("register_application"):
        app_name = st.text_input("Application name", "Saurabh Pvt Ltd")
        base_url = st.text_input("Application base URL", FRONTEND_URL)
        environment = st.selectbox("Environment", ["QA", "UAT", "STAGING", "PRODUCTION"])
        health_url = st.text_input("Optional API health URL", API + "/health")
        submitted = st.form_submit_button("Register application")
    if submitted:
        try:
            created = post("/applications", {"name": app_name, "base_url": base_url, "environment": environment,
                "api_health_urls": [health_url] if health_url.strip() else [], "enabled": True})
            st.success(f"Application registered (ID {created['id']}). Refresh the page.")
        except Exception as exc: st.error(str(exc))
    st.stop()

suites = get(f"/phase2/suites?application_id={app['id']}")
suite = next((item for item in suites if item["name"] == "Custom Functional Tests"), None)
if suite is None:
    suite = post("/phase2/suites", {"application_id": app["id"], "name": "Custom Functional Tests",
        "module_name": "User-defined checks", "suite_type": "CUSTOM"})
    st.rerun()

st.warning("Authentication is currently disabled on this deployment. Use public/demo endpoints only; do not enter credentials, tokens or confidential data.")
m1, m2, m3 = st.columns(3)
m1.metric("Application", app["name"]); m2.metric("Environment", app["environment"]); m3.metric("Application ID", app["id"])
st.write("**Base URL:**", app["base_url"])
st.caption(f"Test suite: {suite['name']} (ID {suite['id']})")
cases = get(f"/phase2/cases?suite_id={suite['id']}")
tabs = st.tabs(["Create Test Case", "Test Cases", "Run Tests & Results", "Execution History"])

with tabs[0]:
    st.subheader("Enter test details, save, and run automatically")
    st.caption("When you submit this form, the test case is saved, every enabled test case across the application is executed, and the result is recorded before opening the Results page.")
    with st.form("create_api_case", clear_on_submit=True):
        case_name = st.text_input("Test case name", placeholder="Verify external API returns post")
        endpoint = st.text_input("Full API URL", value="https://jsonplaceholder.typicode.com/posts/1")
        method = st.selectbox("HTTP method", ["GET", "POST", "PUT", "PATCH", "DELETE"])
        expected_status = st.number_input("Expected HTTP status", min_value=100, max_value=599, value=200)
        critical = st.checkbox("Critical test (failure can cause NO-GO)", value=True)
        enabled = st.checkbox("Enable this test case", value=True)
        build = st.text_input("Build / release version", "manual-test-1.0")
        with st.expander("Optional request settings"):
            headers_text = st.text_area("Request headers (JSON)", value="{}", height=90)
            body_text = st.text_area("JSON request body (optional)", value="", height=110)
        create_and_run = st.form_submit_button("Save Details & Run All Tests", type="primary")
    if create_and_run:
        try:
            if not case_name.strip(): raise ValueError("Enter a test case name.")
            if not endpoint.strip().startswith(("https://", "http://")): raise ValueError("Enter a full URL beginning with http:// or https://.")
            headers = json.loads(headers_text or "{}")
            if not isinstance(headers, dict): raise ValueError("Request headers must be a JSON object.")
            body = json.loads(body_text) if body_text.strip() else None
            steps = [{"action":"api_request","configuration":{"method":method,"url":endpoint.strip(),"headers":headers,"json":body}},
                     {"action":"assert_status","configuration":{"expected":int(expected_status)}}]
            with st.spinner("Saving test case and executing all enabled application tests..."):
                saved = post("/phase2/cases", {"suite_id":suite["id"],"name":case_name.strip(),"check_type":"API",
                    "source_type":"VISUAL","critical":critical,"enabled":enabled,"steps":steps})
                if enabled:
                    report = post(f"/phase2/applications/{app['id']}/run", {"build_version":build})
                    st.session_state["sanity_latest_app_report"] = report
                    st.session_state["sanity_latest_app_report"]["new_test_case_id"] = saved["id"]
                    st.session_state["sanity_latest_app_report"]["new_test_case_name"] = saved["name"]
                    st.switch_page("pages/3_Test_Results.py")
                else:
                    st.warning(f"Test case #{saved['id']} was saved but is disabled, so no run was started.")
                    st.rerun()
        except Exception as exc:
            st.error(f"Save or execution failed: {exc}")

with tabs[1]:
    st.subheader("Your configured test cases")
    if not cases: st.info("No test cases yet. Open Create Test Case to add your first test.")
    else:
        st.dataframe(pd.DataFrame([{"ID":c["id"],"Test case":c["name"],"Type":c["check_type"],
            "Source":c["source_type"],"Critical":c["critical"],"Enabled":c["enabled"],
            "Steps":json.dumps(c.get("steps",[]),ensure_ascii=False)} for c in cases]), use_container_width=True, hide_index=True)
        st.divider(); st.markdown("**Delete a test case**")
        labels = {f"#{c['id']} — {c['name']}":c for c in cases}
        selected_label = st.selectbox("Select test case to delete", list(labels))
        confirm_delete = st.checkbox("I understand saved result rows for this case will also be deleted. Run history remains.")
        if st.button("Delete selected test case", disabled=not confirm_delete):
            try:
                removed = request_json("DELETE", f"/phase2/cases/{labels[selected_label]['id']}")
                st.success(f"Deleted test case #{removed['id']}."); st.rerun()
            except Exception as exc: st.error(f"Deletion failed: {exc}")

with tabs[2]:
    st.subheader("Execute your test cases")
    enabled_cases = [c for c in cases if c.get("enabled")]
    st.caption(f"{len(enabled_cases)} enabled test case(s) will run in this suite.")
    build = st.text_input("Build / release version", "manual-test-1.0")
    if st.button("Run Enabled Test Cases", type="primary", disabled=not enabled_cases):
        try:
            with st.spinner("Executing test cases..."):
                st.session_state["custom_latest_report"] = post(f"/phase2/suites/{suite['id']}/run", {"build_version":build})
        except Exception as exc: st.error(f"Execution failed: {exc}")
    report = st.session_state.get("custom_latest_report")
    if report:
        decision = report.get("application_decision","UNKNOWN")
        (st.success if decision=="GO" else st.error if decision=="NO-GO" else st.warning)(f"APPLICATION DECISION: {decision} | Run #{report['run_id']}")
        a,b,c = st.columns(3)
        a.metric("Total checks",len(report.get("results",[]))); b.metric("Passed",sum(x.get("status")=="PASS" for x in report.get("results",[]))); c.metric("Failed",sum(x.get("status")=="FAIL" for x in report.get("results",[])))
        st.subheader("Detailed results")
        if report.get("results"):
            st.dataframe(pd.DataFrame(report["results"]),use_container_width=True,hide_index=True)
            for result in report["results"]:
                with st.expander(f"{result['status']} — {result['check_name']}"):
                    st.write("**Duration:**",result.get("duration_ms"),"ms"); st.code(result.get("message",""))
                    st.write("**Evidence:**",result.get("evidence_path") or "No file evidence for this API check.")
        st.download_button("Download test report (JSON)",json.dumps(report,indent=2,default=str),file_name=f"sanity_run_{report['run_id']}.json",mime="application/json")

with tabs[3]:
    st.subheader("Saved execution history")
    try:
        history = [r for r in get("/runs") if r.get("application_id")==app["id"]]
        if not history: st.info("No runs saved yet.")
        else:
            st.dataframe(pd.DataFrame(history),use_container_width=True,hide_index=True)
            run_id = st.selectbox("Select run",[r["run_id"] for r in history])
            detail = get(f"/runs/{run_id}")
            st.subheader(f"Run #{run_id} results")
            st.dataframe(pd.DataFrame(detail.get("results",[])),use_container_width=True,hide_index=True)
            st.download_button("Download saved run JSON",json.dumps(detail,indent=2,default=str),file_name=f"sanity_run_{run_id}.json",mime="application/json")
    except Exception as exc: st.error(f"Could not load execution history: {exc}")
