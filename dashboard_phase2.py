import os,json,requests,pandas as pd,streamlit as st
from dotenv import load_dotenv
load_dotenv(); API=os.getenv('DASHBOARD_API_URL','http://127.0.0.1:8000')
st.set_page_config(page_title='Sanity Go/No-Go Phase 2',page_icon='🛡️',layout='wide')
st.title('🛡️ Automated Sanity Testing — Phase 2'); st.caption('Visual + Python authoring | UI + API execution | Module + application decisions')
def get(p):
 r=requests.get(API+p,timeout=20); r.raise_for_status(); return r.json()
def post(p,b):
 r=requests.post(API+p,json=b,timeout=240); r.raise_for_status(); return r.json()
try: apps=get('/applications')
except Exception as e: st.error(f'Backend unavailable: {e}'); st.stop()
if not apps: st.warning('Register an application in Application Registry first.'); st.stop()
mp={f"{a['name']} | {a['environment']} | #{a['id']}":a for a in apps}; app=mp[st.selectbox('Application',list(mp))]
t1,t2,t3=st.tabs(['Test Builder','Execute & Report','Action Reference'])
with t1:
 st.subheader('Create module suite')
 with st.form('suite'):
  sn=st.text_input('Suite name','Users Management Sanity'); mn=st.text_input('Module name','Users Management'); stype=st.selectbox('Suite type',['SANITY','REGRESSION']); ok=st.form_submit_button('Create suite')
 if ok:
  try: st.session_state['suite_id']=post('/phase2/suites',{'application_id':app['id'],'name':sn,'module_name':mn,'suite_type':stype})['id']; st.success('Suite created')
  except Exception as e: st.error(str(e))
 try: ss=get(f"/phase2/suites?application_id={app['id']}")
 except Exception as e: ss=[]; st.error(str(e))
 if ss:
  sm={f"{s['name']} | {s['module_name']} | #{s['id']}":s for s in ss}; suite=sm[st.selectbox('Select suite',list(sm))]
  st.subheader('Add test case'); method=st.radio('Authoring method',['Visual workflow','Python / Pytest'],horizontal=True)
  with st.form('case'):
   name=st.text_input('Test case name','Verify dashboard heading'); typ=st.selectbox('Execution engine',['UI','API']); critical=st.checkbox('Critical — failure blocks GO',True)
   if method=='Visual workflow':
    st.caption('Enter an ordered list of no-code actions. Each step has an action and its configuration.')
    default_steps='''[
  {"action":"navigate","configuration":{"url":"/login"}},
  {"action":"expect_visible","configuration":{"selector":"#login-form"}}
]'''
    steps_text=st.text_area('Workflow steps (JSON array)', default_steps, height=220)
   else: code=st.text_area('Pytest code', 'def test_example():\n    assert 1 + 1 == 2',height=220)
   save=st.form_submit_button('Save test case')
  if save:
   try:
    payload={'suite_id':suite['id'],'name':name,'check_type':typ,'critical':critical,'source_type':'VISUAL' if method=='Visual workflow' else 'PYTHON'}
    if method=='Visual workflow': payload['steps']=json.loads(steps_text or '[]')
    else: payload['python_code']=code
    post('/phase2/cases',payload); st.success('Test case saved'); st.rerun()
   except Exception as e: st.error(f'Could not save: {e}')
  st.subheader('Configured cases'); cs=get(f"/phase2/cases?suite_id={suite['id']}")
  if cs: st.dataframe(pd.DataFrame(cs),use_container_width=True,hide_index=True)
  else: st.info('No cases configured yet.')
with t2:
 st.subheader('Execute all enabled suites')
 build=st.text_input('Build / release version','release-2.0.0')
 if st.button('Run application sanity tests',type='primary'):
  with st.spinner('Executing test cases...'):
   try: st.session_state['report']=post(f"/phase2/applications/{app['id']}/run",{'build_version':build})
   except Exception as e: st.error(str(e))
 r=st.session_state.get('report')
 if r:
  d=r['application_decision']
  (st.success if d=='GO' else st.error if d=='NO-GO' else st.warning)(f"APPLICATION {d}")
  st.subheader('Module decisions'); st.dataframe(pd.DataFrame([{'Module':k,**v} for k,v in r['modules'].items()]),use_container_width=True,hide_index=True)
  st.subheader('Test results'); st.dataframe(pd.DataFrame(r['results']),use_container_width=True,hide_index=True)
  for x in r['results']:
   if x['status']=='FAIL':
    with st.expander(f"Failure: {x['module_name']} — {x['check_name']}"): st.code(x['message']); st.caption(str(x.get('evidence_path') or 'No screenshot evidence'))
with t3:
 st.markdown("""### UI actions
- `navigate`: `{"url":"/login"}`
- `click`: `{"selector":"button[type=submit]"}`
- `fill`: `{"selector":"#email","value":"qa@example.com"}`
- `expect_visible`: `{"selector":"#dashboard"}`
- `expect_text`: `{"selector":"h1","expected":"Welcome"}`
- `wait`: `{"milliseconds":500}`

### API actions
- `api_request`: `{"method":"GET","url":"https://host/api/items"}`
- `api_request` POST: `{"method":"POST","url":"https://host/api/items","json":{"name":"Test"}}`
- `assert_status`: `{"expected":201}`
- `assert_json_equals`: `{"json_path":"status","expected":"created"}`

Python cases are regular Pytest scripts. Only trusted scripts should be executed; the child-process timeout is not a hardened sandbox.""")
