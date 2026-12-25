import json
import os
import requests
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API = os.getenv("DASHBOARD_API_URL", "http://127.0.0.1:8000").rstrip("/")
st.set_page_config(page_title="Saurabh Pvt Ltd | Test Results", page_icon="📊", layout="wide")
st.title("Saurabh Pvt Ltd")
st.subheader("Automated Test Results")
st.caption("Persisted execution outcomes for application test runs.")

def get(path):
    response = requests.get(API + path, timeout=120)
    try:
        payload = response.json()
    except ValueError:
        payload = {"detail": response.text[:1000] or "Empty server response"}
    if response.status_code >= 400:
        raise RuntimeError(f"HTTP {response.status_code}: {payload.get('detail', payload)}")
    return payload

report = st.session_state.get("sanity_latest_app_report")
if report:
    st.success(f"Latest execution completed — Application decision: {report.get('application_decision', 'UNKNOWN')}")
    if report.get("new_test_case_name"):
        st.write(f"**Newly saved test:** {report['new_test_case_name']} (ID {report.get('new_test_case_id')})")
    st.write(f"**Build:** {report.get('build_version', 'Not specified')}")
    st.write(f"**Run IDs:** {', '.join(map(str, report.get('run_ids', [])))}")
    results = report.get("results", [])
    total = len(results)
    passed = sum(x.get("status") == "PASS" for x in results)
    failed = sum(x.get("status") == "FAIL" for x in results)
    skipped = total - passed - failed
    a, b, c, d = st.columns(4)
    a.metric("Total checks", total)
    b.metric("Passed", passed)
    c.metric("Failed", failed)
    d.metric("Not passed / other", skipped)
    if report.get("module_decisions"):
        st.subheader("Module decisions")
        st.dataframe(pd.DataFrame(report["module_decisions"]), use_container_width=True, hide_index=True)
    st.subheader("Detailed test results")
    if results:
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
        for item in results:
            with st.expander(f"{item.get('status', 'UNKNOWN')} — {item.get('check_name', 'Unnamed check')}"):
                st.write("**Type:**", item.get("check_type"))
                st.write("**Critical:**", item.get("critical"))
                st.write("**Duration:**", item.get("duration_ms"), "ms")
                st.write("**Message:**", item.get("message", ""))
                st.write("**Evidence:**", item.get("evidence_path") or "No file evidence generated for this check.")
    st.download_button("Download latest result (JSON)", json.dumps(report, indent=2, default=str),
        file_name="sanity_latest_test_results.json", mime="application/json")
else:
    st.info("No result is stored in this browser session yet. Select a saved run below to view its persisted results.")

st.divider()
st.subheader("Saved run history")
try:
    history = get("/runs?limit=200")
    if not history:
        st.info("No execution history has been recorded.")
    else:
        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
        choices = {f"Run #{r['run_id']} — {r.get('application_name', '')} — {r.get('decision', '')}": r["run_id"] for r in history}
        selected = st.selectbox("Open a saved run", list(choices))
        detail = get(f"/runs/{choices[selected]}")
        st.write(f"**Application:** {detail.get('application_name')}  |  **Decision:** {detail.get('decision')}  |  **Build:** {detail.get('build_version')}")
        if detail.get("results"):
            st.dataframe(pd.DataFrame(detail["results"]), use_container_width=True, hide_index=True)
        st.download_button("Download selected saved run (JSON)", json.dumps(detail, indent=2, default=str),
            file_name=f"sanity_run_{choices[selected]}.json", mime="application/json")
except Exception as exc:
    st.error(f"Could not load saved results: {exc}")

st.warning("A test run records only checks that actually execute. Disabled tests are not run and must not be interpreted as PASS. Authentication is currently disabled on this deployment; use demo/public endpoints only and do not enter secrets or confidential data.")
