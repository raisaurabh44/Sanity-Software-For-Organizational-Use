import os, requests, pandas as pd, streamlit as st
from dotenv import load_dotenv
load_dotenv()
API=os.getenv("DASHBOARD_API_URL","http://127.0.0.1:8000")
st.set_page_config(page_title="Saurabh Pvt Ltd",page_icon="🧪",layout="wide")
st.title("Saurabh Pvt Ltd")
st.subheader("Software Quality & Test Management")
st.caption("Application registry, functional test execution, complete results and release history")
def api_get(path):
    r=requests.get(f"{API}{path}",timeout=30); r.raise_for_status(); return r.json()
try:
    applications=api_get("/applications")
    runs=api_get("/runs")
except Exception as exc:
    st.error(f"Cannot connect to the backend at {API}. Details: {exc}")
    st.stop()
st.warning("Authentication is currently disabled. Use demonstration data only; do not enter confidential company or customer information.")
company_apps=[x for x in applications if x["name"]=="Saurabh Pvt Ltd"]
if company_apps:
    st.success("Saurabh Pvt Ltd test application is registered.")
    st.dataframe(pd.DataFrame(company_apps),use_container_width=True,hide_index=True)
    selected=company_apps[0]
    company_runs=[x for x in runs if x.get("application_id")==selected["id"]]
    st.subheader("Latest execution results")
    if company_runs:
        st.dataframe(pd.DataFrame(company_runs),use_container_width=True,hide_index=True)
        run_id=company_runs[0]["run_id"]
        try:
            detail=api_get(f"/runs/{run_id}")
            st.write(f"**Latest run:** #{run_id} | **Decision:** {detail['decision']}")
            st.dataframe(pd.DataFrame(detail.get("results",[])),use_container_width=True,hide_index=True)
        except Exception as exc: st.error(f"Could not load latest run details: {exc}")
    else: st.info("Open Functional Testing and run the configured test cases to display results here.")
else:
    st.info("Open **Functional Testing** from the left navigation and initialize the Saurabh Pvt Ltd test application.")
st.subheader("Registered applications")
if applications: st.dataframe(pd.DataFrame(applications),use_container_width=True,hide_index=True)
else: st.info("No applications are registered yet.")
st.subheader("All execution history")
if runs: st.dataframe(pd.DataFrame(runs),use_container_width=True,hide_index=True)
else: st.info("No test executions have been recorded.")
