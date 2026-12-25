import os, json, requests, pandas as pd, streamlit as st
from dotenv import load_dotenv
load_dotenv(); API=os.getenv('DASHBOARD_API_URL','http://127.0.0.1:8000')
st.set_page_config(page_title='Sanity Go/No-Go Phase 3', page_icon='🧠', layout='wide')
st.title('🧠 Sanity Go/No-Go — Phase 3')
st.caption('Regression selection • OpenAPI test generation • Build comparison • Failure diagnostics • Deployment gate')
def get(path):
 r=requests.get(API+path,timeout=30); r.raise_for_status(); return r.json()
def post(path,body,headers=None):
 r=requests.post(API+path,json=body,headers=headers,timeout=300); r.raise_for_status(); return r.json()
try: apps=get('/applications')
except Exception as e: st.error(f'Backend unavailable: {e}'); st.stop()
if not apps: st.warning('Register an application in Application Registry first.'); st.stop()
mp={f"{a['name']} | {a['environment']} | #{a['id']}":a for a in apps}; app=mp[st.selectbox('Application',list(mp))]
t1,t2,t3,t4=st.tabs(['Regression','OpenAPI generator','Build comparison','Failure analysis'])
with t1:
 st.subheader('Selective regression execution')
 st.write('Selects all critical tests, tests that failed in the previous run, and tests in modules changed by the deployment.')
 build=st.text_input('Candidate build version','release-3.0.0',key='reg_build')
 modules=st.text_input('Changed modules (comma-separated)','Users Management, Reports')
 if st.button('Run selected regression tests',type='primary'):
  with st.spinner('Selecting and executing regression tests...'):
   try:
    result=post(f"/phase3/regression/run/{app['id']}",{'build_version':build,'changed_modules':[x.strip() for x in modules.split(',') if x.strip()]})
    st.session_state['phase3_regression']=result
   except Exception as e: st.error(str(e))
 result=st.session_state.get('phase3_regression')
 if result:
  decision=result['application_decision']
  (st.success if decision=='GO' else st.error if decision=='NO-GO' else st.warning)(f"REGRESSION DECISION: {decision} | Run #{result['run_id']}")
  st.dataframe(pd.DataFrame([{'Module':k,**v} for k,v in result['modules'].items()]),use_container_width=True,hide_index=True)
  st.dataframe(pd.DataFrame(result['results']),use_container_width=True,hide_index=True)
 st.subheader('Regression history')
 try:
  history=get(f"/phase3/history/{app['id']}")
  if history: st.dataframe(pd.DataFrame(history),use_container_width=True,hide_index=True)
  else: st.info('No regression runs recorded yet.')
 except Exception as e: st.caption(str(e))
with t2:
 st.subheader('Generate safe API checks from OpenAPI')
 st.info('Paste an OpenAPI JSON document. The generator creates read-only GET checks only; it skips templated paths that need path parameters.')
 spec=st.text_area('OpenAPI JSON',height=300,placeholder='{"openapi":"3.0.0","info":{"title":"Example API"},"paths":{"/health":{"get":{"operationId":"health","responses":{"200":{"description":"OK"}}}}}')
 module=st.text_input('Module name','API')
 if st.button('Generate test cases'):
  try:
   doc=json.loads(spec)
   result=post('/phase3/generate/openapi',{'application_id':app['id'],'module_name':module,'document':doc})
   st.success(f"Created suite #{result['suite_id']} with {result['generated_count']} test cases.")
   st.json(result)
  except Exception as e: st.error(f'Generation failed: {e}')
with t3:
 st.subheader('Compare two test runs')
 col1,col2=st.columns(2)
 baseline=col1.number_input('Baseline run ID',min_value=1,step=1,value=1)
 candidate=col2.number_input('Candidate run ID',min_value=1,step=1,value=2)
 if st.button('Compare builds'):
  try:
   result=post('/phase3/compare',{'baseline_run_id':int(baseline),'candidate_run_id':int(candidate)})
   s=result['summary']
   st.write(f"Baseline: {result['baseline_build']} → Candidate: {result['candidate_build']}")
   c1,c2,c3=st.columns(3); c1.metric('New failures',len(s['newly_failed_case_ids'])); c2.metric('Recovered',len(s['recovered_case_ids'])); c3.metric('Still failing',len(s['still_failing_case_ids']))
   st.json(result)
  except Exception as e: st.error(str(e))
with t4:
 st.subheader('Failure diagnostic assistant')
 msg=st.text_area('Paste test failure, API response or traceback',height=180)
 typ=st.selectbox('Failure type',['UI','API','PYTHON'])
 if st.button('Analyze failure'):
  if not msg.strip(): st.warning('Enter a failure message first.')
  else:
   try: st.json(post('/phase3/failure-analysis',{'message':msg,'check_type':typ}))
   except Exception as e: st.error(str(e))
 st.caption('Current diagnostic engine uses explainable rules. It does not claim a verified root cause or require an LLM API key.')
