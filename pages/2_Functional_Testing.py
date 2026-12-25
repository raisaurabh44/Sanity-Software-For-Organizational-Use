import os, requests, pandas as pd, streamlit as st
from dotenv import load_dotenv
load_dotenv()
API=os.getenv("DASHBOARD_API_URL","http://127.0.0.1:8000")
FRONTEND_URL=os.getenv("FRONTEND_URL","https://sanity-software-frontend.onrender.com")
st.set_page_config(page_title="Saurabh Pvt Ltd | Functional Testing",page_icon="🧪",layout="wide")
st.title("Saurabh Pvt Ltd")
st.subheader("Functional Testing & Quality Dashboard")
st.caption("Application registration • Test case authoring • Execution • Complete test evidence and GO/NO-GO results")

def get(path):
    r=requests.get(API+path,timeout=30); r.raise_for_status(); return r.json()
def post(path,body):
    r=requests.post(API+path,json=body,timeout=240); r.raise_for_status(); return r.json()

try:
    apps=get("/applications")
except Exception as e:
    st.error(f"Backend unavailable: {e}"); st.stop()

def initialize_demo():
    apps_now=get("/applications")
    app=next((x for x in apps_now if x["name"]=="Saurabh Pvt Ltd"),None)
    if app is None:
        app=post("/applications",{"name":"Saurabh Pvt Ltd","base_url":FRONTEND_URL,"environment":"QA","api_health_urls":[API+"/health"],"enabled":True})
    suites=get(f"/phase2/suites?application_id={app['id']}")
    suite=next((x for x in suites if x["name"]=="Saurabh Pvt Ltd Website & API Sanity"),None)
    if suite is None:
        suite=post("/phase2/suites",{"application_id":app["id"],"name":"Saurabh Pvt Ltd Website & API Sanity","module_name":"Website and API Availability","suite_type":"SANITY"})
    cases=get(f"/phase2/cases?suite_id={suite['id']}")
    existing={x["name"] for x in cases}
    templates=[
      {"name":"Verify homepage loads","url":FRONTEND_URL},
      {"name":"Verify Dashboard page loads","url":FRONTEND_URL+"/dashboard"},
      {"name":"Verify Governance Workflow page loads","url":FRONTEND_URL+"/Governance_Workflow"},
      {"name":"Verify Functional Testing page loads","url":FRONTEND_URL+"/Functional_Testing"},
      {"name":"Verify Regression Intelligence page loads","url":FRONTEND_URL+"/Regression_Intelligence"}
    ]
    for item in templates:
        if item["name"] in existing: continue
        steps=[{"action":"api_request","configuration":{"method":"GET","url":item["url"]}},{"action":"assert_status","configuration":{"expected":200}}]
        if item.get("expect_json"): steps.append({"action":"assert_json_equals","configuration":item["expect_json"]})
        post("/phase2/cases",{"suite_id":suite["id"],"name":item["name"],"check_type":"API","source_type":"VISUAL","critical":True,"enabled":True,"steps":steps})
    return app,suite

st.warning("This deployment currently has authentication disabled. Use demonstration data only.")
matching=[x for x in apps if x["name"]=="Saurabh Pvt Ltd"]
if not matching:
    st.info("The Saurabh Pvt Ltd test application is not initialized. It may have been cleared.")
    if st.button("Initialize Demo Test Pack"):
        try:
            with st.spinner("Creating the demo application and test cases..."):
                initialize_demo()
            st.rerun()
        except Exception as e:
            st.error(f"Initialization failed: {e}")
    st.stop()

app=matching[0]
suites=get(f"/phase2/suites?application_id={app['id']}")
suite=next((x for x in suites if x["name"]=="Saurabh Pvt Ltd Website & API Sanity"),suites[0] if suites else None)
if suite is None:
    st.info("The application exists but has no test suite.")
    if st.button("Recreate Demo Test Pack"):
        try:
            with st.spinner("Creating the demo suite and test cases..."):
                initialize_demo()
            st.rerun()
        except Exception as e:
            st.error(f"Initialization failed: {e}")
    st.stop()

st.session_state["saurabh_app_id"]=app["id"]
st.session_state["saurabh_suite_id"]=suite["id"]
st.caption(f"Application #{app['id']}, Suite #{suite['id']}.")
st.markdown("---")
m1,m2,m3=st.columns(3)
m1.metric("Company",app["name"]); m2.metric("Environment",app["environment"]); m3.metric("Application ID",app["id"])
st.write("**Frontend under test:**",FRONTEND_URL)
st.write("**Backend health endpoint:**",API+"/health")

suites=get(f"/phase2/suites?application_id={app['id']}")
if not suites:
    st.info("No test suite exists yet. Use Initialize above.")
    st.stop()
suite=next((x for x in suites if x["name"]=="Saurabh Pvt Ltd Website & API Sanity"),suites[0])
cases=get(f"/phase2/cases?suite_id={suite['id']}")
tabs=st.tabs(["Test Cases","Run Tests & Results","Execution History","Data Administration"])
with tabs[0]:
    st.subheader("Configured test cases")
    st.write(f"**Suite:** {suite['name']}  |  **Module:** {suite['module_name']}")
    if cases:
        # Keep nested step configurations readable and Arrow-compatible.
        display_cases = [
            {
                "ID": case.get("id"),
                "Test case": case.get("name"),
                "Type": case.get("check_type"),
                "Source": case.get("source_type"),
                "Critical": case.get("critical"),
                "Enabled": case.get("enabled"),
                "Steps": __import__("json").dumps(case.get("steps", []), ensure_ascii=False)
            }
            for case in cases
        ]
        st.dataframe(pd.DataFrame(display_cases),use_container_width=True,hide_index=True)
    else: st.info("No test cases have been created.")
with tabs[1]:
    st.subheader("Execute Saurabh Pvt Ltd sanity tests")
    build=st.text_input("Build / release version","saurabh-demo-1.0.0")
    if st.button("Run all Saurabh Pvt Ltd tests",type="primary"):
        with st.spinner("Running configured frontend and backend checks..."):
            try:
                result=post(f"/phase2/suites/{suite['id']}/run",{"build_version":build})
                st.session_state["saurabh_latest_report"]=result
            except Exception as e: st.error(f"Execution failed: {e}")
    report=st.session_state.get("saurabh_latest_report")
    if report:
        decision=report["application_decision"]
        (st.success if decision=="GO" else st.error if decision=="NO-GO" else st.warning)(f"APPLICATION DECISION: {decision} | Run #{report['run_id']}")
        a,b,c=st.columns(3)
        a.metric("Total checks",len(report["results"]))
        b.metric("Passed",sum(x["status"]=="PASS" for x in report["results"]))
        c.metric("Failed",sum(x["status"]=="FAIL" for x in report["results"]))
        st.subheader("Module decision")
        st.json(report["modules"])
        st.subheader("Complete test result details")
        st.dataframe(pd.DataFrame(report["results"]),use_container_width=True,hide_index=True)
        for result in report["results"]:
            with st.expander(f"{result['status']} — {result['check_name']}"):
                st.write("**Check type:**",result["check_type"])
                st.write("**Critical:**",result["critical"])
                st.write("**Duration (ms):**",result["duration_ms"])
                st.code(result["message"])
                st.write("**Evidence:**",result.get("evidence_path") or "No file evidence generated for this API check.")
        st.download_button("Download complete test report (JSON)",data=__import__("json").dumps(report,indent=2,default=str),file_name=f"saurabh_pvt_ltd_test_run_{report['run_id']}.json",mime="application/json")
with tabs[2]:
    st.subheader("Saved execution history")
    try:
        history=get("/runs")
        history=[x for x in history if x.get("application_id")==app["id"]]
        if history:
            st.dataframe(pd.DataFrame(history),use_container_width=True,hide_index=True)
            run_ids=[x["run_id"] for x in history]
            selected=st.selectbox("View saved run details",run_ids)
            detail=get(f"/runs/{selected}")
            st.subheader(f"Run #{selected} — all saved results")
            st.dataframe(pd.DataFrame(detail.get("results",[])),use_container_width=True,hide_index=True)
            st.download_button("Download saved run JSON",data=__import__("json").dumps(detail,indent=2,default=str),file_name=f"saurabh_pvt_ltd_run_{selected}.json",mime="application/json")
        else: st.info("No executions recorded yet. Run the test cases to populate this history.")
    except Exception as e: st.error(f"Could not load execution history: {e}")

with tabs[3]:
    st.subheader("Delete Functional Testing Data")
    st.warning("This permanently deletes this application's test suites, cases, steps, test results, run history, execution logs, builds, comparisons and application record. Governance cases are preserved; deletion is blocked if a governance case is linked.")
    st.write("Application:", f"{app['name']} (ID {app['id']})")
    confirmation=st.text_input("Type the exact confirmation text to enable deletion",placeholder=f"DELETE TEST DATA FOR {app['name']}")
    expected=f"DELETE TEST DATA FOR {app['name']}"
    if st.button("Permanently Delete Testing Data",type="primary",disabled=(confirmation!=expected)):
        try:
            response=requests.delete(API+f"/phase2/applications/{app['id']}/testing-data",json={"confirmation":confirmation},timeout=60)
            try:
                payload=response.json()
            except ValueError:
                payload=None
            if response.status_code>=400:
                detail=(payload or {}).get("detail") if isinstance(payload,dict) else None
                st.error(f"Deletion not completed (HTTP {response.status_code}): {detail or response.text[:1000] or 'The server returned an empty response.'}")
            elif not isinstance(payload,dict):
                st.error(f"Unexpected server response (HTTP {response.status_code}): {response.text[:1000] or 'The server returned an empty response.'}")
            else:
                result=payload
                st.success("Functional Testing data deleted successfully.")
                st.json(result)
                st.session_state.pop("saurabh_latest_report",None)
                st.rerun()
        except Exception as e:
            st.error(f"Deletion request failed: {e}")
