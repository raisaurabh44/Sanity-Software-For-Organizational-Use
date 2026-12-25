from datetime import datetime, timezone
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from ..config import ARTIFACT_DIR
from ..services.phase2_runner import run_visual, run_api, run_python
from ..services.decision_engine import calculate_decisions
router=APIRouter(prefix='/phase2',tags=['Phase 2 Functional Sanity'])
class SuiteIn(BaseModel):
 application_id:int; name:str=Field(min_length=2,max_length=200); module_name:str=Field(min_length=1,max_length=200); suite_type:str='SANITY'
class CaseIn(BaseModel):
 suite_id:int; name:str=Field(min_length=2,max_length=250); check_type:str='UI'; source_type:str='VISUAL'; critical:bool=True; enabled:bool=True; steps:list[dict[str,Any]]=[]; python_code:Optional[str]=None
class RunIn(BaseModel): build_version:str='phase2-manual'
@router.post('/suites')
def create_suite(x:SuiteIn,db:Session=Depends(get_db)):
 if not db.query(models.Application).filter_by(id=x.application_id).first(): raise HTTPException(404,'Application not found')
 s=models.TestSuite(application_id=x.application_id,name=x.name,module_name=x.module_name,suite_type=x.suite_type); db.add(s); db.commit(); db.refresh(s)
 return {'id':s.id,'name':s.name,'module_name':s.module_name}
@router.get('/suites')
def suites(application_id:int,db:Session=Depends(get_db)):
 return [{'id':s.id,'name':s.name,'module_name':s.module_name,'suite_type':s.suite_type,'case_count':len(s.cases)} for s in db.query(models.TestSuite).filter_by(application_id=application_id).all()]
@router.post('/cases')
def create_case(x:CaseIn,db:Session=Depends(get_db)):
 suite=db.query(models.TestSuite).filter_by(id=x.suite_id).first()
 if not suite: raise HTTPException(404,'Suite not found')
 src=x.source_type.upper(); typ=x.check_type.upper()
 if src not in ('VISUAL','PYTHON') or typ not in ('UI','API'): raise HTTPException(400,'source_type must be VISUAL/PYTHON and check_type UI/API')
 if src=='VISUAL' and not x.steps: raise HTTPException(400,'Visual case needs at least one step')
 if src=='PYTHON' and not (x.python_code or '').strip(): raise HTTPException(400,'Python source is required')
 c=models.TestCase(suite_id=x.suite_id,name=x.name,check_type=typ,source_type=src,critical=x.critical,enabled=x.enabled,configuration={})
 db.add(c); db.commit(); db.refresh(c)
 for i,step in enumerate(x.steps,1):
  if not step.get('action') or not isinstance(step.get('configuration',{}),dict): raise HTTPException(400,f'Invalid step {i}')
  db.add(models.TestStep(test_case_id=c.id,step_order=i,action=step['action'],configuration=step.get('configuration',{})))
 c.python_code=x.python_code; db.commit(); db.refresh(c)
 return {'id':c.id,'suite_id':c.suite_id,'name':c.name,'source_type':c.source_type,'check_type':c.check_type}
@router.get('/cases')
def cases(suite_id:int,db:Session=Depends(get_db)):
 cs=db.query(models.TestCase).filter_by(suite_id=suite_id).all()
 return [{'id':c.id,'name':c.name,'check_type':c.check_type,'source_type':c.source_type,'critical':c.critical,'enabled':c.enabled,'steps':[{'order':s.step_order,'action':s.action,'configuration':s.configuration} for s in c.steps]} for c in cs]
def _run_suite(suite,version,db):
 if not any(c.enabled for c in suite.cases): raise HTTPException(400,f'Suite {suite.name} has no enabled test cases')
 app=suite.application; run=models.TestRun(application_id=app.id,build_version=version,trigger_type='phase2',status='RUNNING',go_nogo='PENDING'); db.add(run); db.commit(); db.refresh(run)
 results=[]
 for c in suite.cases:
  if not c.enabled: continue
  steps=[{'action':s.action,'configuration':s.configuration or {}} for s in c.steps]
  if c.source_type=='PYTHON': out=run_python(c.python_code,c.id)
  elif c.check_type=='API': out=run_api(steps)
  else: out=run_visual(app.base_url,steps,ARTIFACT_DIR/f'run_{run.id}',c.id)
  db.add(models.TestResult(run_id=run.id,check_name=c.name,check_type=c.check_type,status=out['status'],critical=c.critical,duration_ms=out['duration_ms'],message=out['message'],evidence_path=out.get('evidence_path'),module_name=suite.module_name,test_case_id=c.id))
  results.append({'check_name':c.name,'check_type':c.check_type,'source_type':c.source_type,'status':out['status'],'critical':c.critical,'module_name':suite.module_name,'duration_ms':out['duration_ms'],'message':out['message'],'evidence_path':out.get('evidence_path')})
 decisions=calculate_decisions(results); run.total_checks=len(results); run.passed_checks=sum(x['status']=='PASS' for x in results); run.failed_checks=run.total_checks-run.passed_checks; run.go_nogo=decisions['application_decision']; run.status='COMPLETED'; run.finished_at=datetime.now(timezone.utc); db.commit()
 return {'run_id':run.id,'application_name':app.name,'build_version':version,**decisions,'results':results}
@router.post('/suites/{suite_id}/run')
def run_suite(suite_id:int,x:RunIn,db:Session=Depends(get_db)):
 s=db.query(models.TestSuite).filter_by(id=suite_id).first()
 if not s: raise HTTPException(404,'Suite not found')
 return _run_suite(s,x.build_version,db)
@router.post('/applications/{application_id}/run')
def run_app(application_id:int,x:RunIn,db:Session=Depends(get_db)):
 app=db.query(models.Application).filter_by(id=application_id).first()
 if not app: raise HTTPException(404,'Application not found')
 ss=db.query(models.TestSuite).filter_by(application_id=application_id,enabled=True).all()
 if not ss: raise HTTPException(400,'No enabled suites configured')
 results=[]; ids=[]
 for s in ss:
  r=_run_suite(s,x.build_version,db); ids.append(r['run_id']); results.extend(r['results'])
 return {'application_id':app.id,'application_name':app.name,'build_version':x.build_version,'run_ids':ids,**calculate_decisions(results),'results':results}


class DeleteApplicationDataIn(BaseModel):
    confirmation: str = Field(min_length=1, max_length=100)

@router.delete('/applications/{application_id}/testing-data')
def delete_application_testing_data(application_id:int, x:DeleteApplicationDataIn, db:Session=Depends(get_db)):
    """Delete one application's functional-testing data only; governance records are never deleted."""
    app=db.query(models.Application).filter_by(id=application_id).first()
    if not app:
        raise HTTPException(404,'Application not found')
    application_name=app.name  # Preserve before deleting; SQLAlchemy expires ORM objects on commit.
    if x.confirmation != f"DELETE TEST DATA FOR {application_name}":
        raise HTTPException(400,'Confirmation text does not match')

    # Preserve governance cases and their application links. If any exist, refuse deletion.
    governance_links=db.query(models.GovernanceCase).filter_by(application_id=application_id).count()
    if governance_links:
        raise HTTPException(409,'Deletion blocked: governance cases are linked to this application. Governance data was not changed.')

    suite_ids=[r[0] for r in db.query(models.TestSuite.id).filter_by(application_id=application_id).all()]
    case_ids=[]
    if suite_ids:
        case_ids=[r[0] for r in db.query(models.TestCase.id).filter(models.TestCase.suite_id.in_(suite_ids)).all()]
    run_ids=[r[0] for r in db.query(models.TestRun.id).filter_by(application_id=application_id).all()]

    counts={}
    try:
        if run_ids:
            counts['test_results']=db.query(models.TestResult).filter(models.TestResult.run_id.in_(run_ids)).delete(synchronize_session=False)
            counts['execution_logs']=db.query(models.ExecutionLog).filter(models.ExecutionLog.run_id.in_(run_ids)).delete(synchronize_session=False)
        if case_ids:
            # Also remove results linked to these cases, even if attached to an older run.
            counts['test_results_for_cases']=db.query(models.TestResult).filter(models.TestResult.test_case_id.in_(case_ids)).delete(synchronize_session=False)
            counts['test_steps']=db.query(models.TestStep).filter(models.TestStep.test_case_id.in_(case_ids)).delete(synchronize_session=False)
            counts['test_cases']=db.query(models.TestCase).filter(models.TestCase.id.in_(case_ids)).delete(synchronize_session=False)
        counts['test_generations']=db.query(models.TestGeneration).filter_by(application_id=application_id).delete(synchronize_session=False)
        if suite_ids:
            counts['test_suites']=db.query(models.TestSuite).filter(models.TestSuite.id.in_(suite_ids)).delete(synchronize_session=False)
        counts['build_comparisons']=db.query(models.BuildComparison).filter_by(application_id=application_id).delete(synchronize_session=False)
        counts['test_runs']=db.query(models.TestRun).filter_by(application_id=application_id).delete(synchronize_session=False)
        counts['builds']=db.query(models.Build).filter_by(application_id=application_id).delete(synchronize_session=False)
        counts['application']=db.query(models.Application).filter_by(id=application_id).delete(synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(500,'Deletion failed; transaction rolled back.')
    return {'status':'deleted','application_id':application_id,'application_name':application_name,'deleted_records':counts,'governance_records_preserved':True}

@router.delete('/cases/{case_id}')
def delete_case(case_id:int,db:Session=Depends(get_db)):
    """Delete a single test case and its step/result rows while retaining run history."""
    case=db.query(models.TestCase).filter_by(id=case_id).first()
    if not case:
        raise HTTPException(404,'Test case not found')
    case_id_value=case.id
    try:
        db.query(models.TestResult).filter_by(test_case_id=case_id_value).delete(synchronize_session=False)
        db.query(models.TestStep).filter_by(test_case_id=case_id_value).delete(synchronize_session=False)
        db.delete(case)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(500,'Test case deletion failed; transaction rolled back.')
    return {'status':'deleted','id':case_id_value}
