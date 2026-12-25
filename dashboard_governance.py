import os, requests, pandas as pd, streamlit as st
from dotenv import load_dotenv
load_dotenv(); API=os.getenv('DASHBOARD_API_URL','http://127.0.0.1:8000')
st.set_page_config(page_title='Governance Workflow', page_icon='⚖️', layout='wide')
st.title('⚖️ Governance, Risk, Audit & Legal Compliance')
st.caption('Customer → Originating System → Rule Engine → Management → Internal Risk Audit → External Inspector/Auditor → Legal Closure')

st.sidebar.subheader('Stage administrator sign-in')
with st.sidebar.form('stage_admin_login'):
 username=st.text_input('Administrator username')
 password=st.text_input('Password',type='password')
 otp=st.text_input('Authenticator code (6 digits)',max_chars=6)
 submitted=st.form_submit_button('Sign in')
 if submitted:
  try:
   lr=requests.post(API+'/auth/login',json={'username':username,'password':password,'otp':otp},timeout=15); lr.raise_for_status()
   st.session_state['gov_token']=lr.json()['access_token']; st.session_state['gov_user']=lr.json()['username']; st.session_state['gov_role']=lr.json()['role']; st.success('Signed in')
  except Exception as e: st.error(f'Sign-in failed: {e}')
if st.session_state.get('gov_token'):
 st.sidebar.success(f"Signed in: {st.session_state.get('gov_user')} ({st.session_state.get('gov_role')})")
 if st.sidebar.button('Sign out'):
  st.session_state.pop('gov_token',None); st.session_state.pop('gov_user',None); st.session_state.pop('gov_role',None); st.rerun()
def get(p):
 r=requests.get(API+p,timeout=30); r.raise_for_status(); return r.json()
def post(p,b):
 token=st.session_state.get('gov_token')
 if not token: raise RuntimeError('Sign in with the administrator account for the relevant stage first.')
 r=requests.post(API+p,json=b,headers={'Authorization':f'Bearer {token}'},timeout=60); r.raise_for_status(); return r.json()
try: cases=get('/governance/cases')
except Exception as e: st.error(f'Backend unavailable: {e}'); st.stop()
tabs=st.tabs(['Create case','Case workflow','Legal obligations','Audit report'])
with tabs[0]:
 st.subheader('Register a new governance case')
 with st.form('new_case'):
  ref=st.text_input('Unique case / request reference')
  subject=st.text_input('Request / transaction subject')
  customer=st.text_input('User / customer name or organisation')
  origin=st.text_input('Originating system')
  creator=st.text_input('Created by / user ID')
  desc=st.text_area('Description and business purpose')
  if st.form_submit_button('Create governance case',type='primary'):
   try:
    x=post('/governance/cases',{'reference':ref,'subject':subject,'customer_name':customer,'originating_system':origin,'created_by':creator,'description':desc})
    st.success(f"Created case #{x['id']} — {x['reference']}")
   except Exception as e: st.error(str(e))
with tabs[1]:
 if not cases: st.info('No cases registered yet.')
 else:
  labels={f"{x['reference']} | {x['subject']} | #{x['id']}":x['id'] for x in cases}
  cid=labels[st.selectbox('Select case',list(labels))]
  c=get(f'/governance/cases/{cid}')
  st.metric('Overall status',c['overall_status']); st.write('Current stage:',c['current_stage'])
  st.dataframe(pd.DataFrame(c['stages']),use_container_width=True,hide_index=True)
  stage=st.selectbox('Stage to update',[x['stage_name'] for x in c['stages']])
  with st.form('stage_update'):
   st.caption('Your authenticated administrator identity is recorded automatically.')
   status=st.selectbox('New status',['IN_PROGRESS','APPROVED','REJECTED','RETURNED'])
   notes=st.text_area('Decision notes / findings')
   evidence=st.text_input('Evidence reference (required for risk, external audit and legal approval)')
   rule_json=st.text_area('Rule payload JSON (required for Rule Engine approval)','{"rules":[{"name":"Example business rule","passed":true,"critical":true}]}')
   if st.form_submit_button('Record stage decision'):
    import json
    body={'status':status,'notes':notes,'evidence_reference':evidence}
    if stage=='RULE_ENGINE':
     try: body['rule_payload']=json.loads(rule_json)
     except Exception as e: st.error(f'Invalid rule JSON: {e}'); st.stop()
    try: post(f'/governance/cases/{cid}/stages/{stage}/transition',body); st.success('Stage decision recorded.'); st.rerun()
    except Exception as e: st.error(str(e))
with tabs[2]:
 if cases:
  labels={f"{x['reference']} | #{x['id']}":x['id'] for x in cases}; cid=labels[st.selectbox('Case for obligation',list(labels),key='oblcase')]
  with st.form('add_obligation'):
   stage=st.selectbox('Related governance stage',['USER_CUSTOMER','ORIGINATING_SYSTEM','RULE_ENGINE','MANAGEMENT_SYSTEM','INTERNAL_RISK_AUDIT','EXTERNAL_INSPECTOR_AUDITOR','LEGAL_OBLIGATION_CLOSURE'])
   code=st.text_input('Legal / policy obligation code')
   description=st.text_area('Obligation description')
   jurisdiction=st.text_input('Jurisdiction / regulator')
   st.caption('Your authenticated administrator identity is recorded automatically.')
   mandatory=st.checkbox('Mandatory',value=True)
   if st.form_submit_button('Add obligation'):
    try: post(f'/governance/cases/{cid}/obligations',{'stage_name':stage,'obligation_code':code,'description':description,'jurisdiction':jurisdiction,'mandatory':mandatory}); st.success('Obligation added.'); st.rerun()
    except Exception as e: st.error(str(e))
  current=get(f'/governance/cases/{cid}')
  if current['obligations']:
   st.dataframe(pd.DataFrame(current['obligations']),use_container_width=True,hide_index=True)
   open_items=[o for o in current['obligations'] if o['status']!='CLOSED']
   if open_items:
    olabels={f"{o['obligation_code']} | {o['description'][:55]} | #{o['id']}":o['id'] for o in open_items}
    oid=olabels[st.selectbox('Obligation to close',list(olabels))]
    with st.form('close_obligation'):
     ev=st.text_input('Evidence reference'); note=st.text_input('Verification note')
     if st.form_submit_button('Verify and close obligation'):
      try: post(f'/governance/cases/{cid}/obligations/{oid}/close',{'evidence_reference':ev,'notes':note}); st.success('Obligation closed.'); st.rerun()
      except Exception as e: st.error(str(e))
with tabs[3]:
 if cases:
  labels={f"{x['reference']} | #{x['id']}":x['id'] for x in cases}; cid=labels[st.selectbox('Case report',list(labels),key='reportcase')]
  report=get(f'/governance/cases/{cid}/report')
  st.metric('Stage completion',f"{report['stage_completion']} / {report['stage_total']}")
  st.metric('Mandatory obligations still open',report['mandatory_obligations_open'])
  st.write('Final compliance:',report['final_compliance_status'])
  st.subheader('External Inspector / Auditor report evidence')
  st.write(report['external_auditor_report'] or 'No external auditor report recorded yet.')
  st.subheader('Full audit trail')
  st.dataframe(pd.DataFrame(report['case']['audit_events']),use_container_width=True,hide_index=True)
  st.download_button('Download case report JSON',data=__import__('json').dumps(report,indent=2,default=str),file_name=f"governance_case_{cid}_report.json",mime='application/json')
