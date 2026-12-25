from datetime import datetime, timezone
from typing import Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..database import get_db
from .. import models
from ..config import ARTIFACT_DIR, WEBHOOK_TOKEN
from ..services.phase2_runner import run_python, run_api, run_visual
from ..services.decision_engine import calculate_decisions
from ..services.phase3_intelligence import select_regression_cases, analyze_failure, compare_result_sets

router = APIRouter(prefix="/phase3", tags=["Phase 3 - Intelligence & Regression"])

class OpenAPIGenerateRequest(BaseModel):
    application_id: int
    module_name: str = "API"
    suite_name: str = "Generated OpenAPI GET checks"
    document: dict[str, Any]

class RegressionRequest(BaseModel):
    build_version: str = Field(min_length=1, max_length=100)
    changed_modules: list[str] = []

class CompareRequest(BaseModel):
    baseline_run_id: int
    candidate_run_id: int

class FailureAnalysisRequest(BaseModel):
    message: str
    check_type: str = ""


def execute_test_case(case, application, evidence_dir):
    if case.source_type == "PYTHON":
        return run_python(case.python_code, case.id)
    steps = [{"action": step.action, "configuration": step.configuration or {}} for step in case.steps]
    if case.check_type.upper() == "API":
        return run_api(steps)
    return run_visual(application.base_url, steps, evidence_dir, case.id)


def _run_selected(application, build_version, selected_cases, reasons, db, trigger="regression"):
    run = models.TestRun(application_id=application.id, build_version=build_version,
                         trigger_type=trigger, status="RUNNING", go_nogo="PENDING")
    db.add(run); db.commit(); db.refresh(run)
    results = []
    for case in selected_cases:
        outcome = execute_test_case(case, application, ARTIFACT_DIR / f"run_{run.id}")
        module = case.suite.module_name or "General"
        row = models.TestResult(run_id=run.id, check_name=case.name, check_type=case.check_type,
            status=outcome["status"], critical=case.critical, duration_ms=outcome["duration_ms"],
            message=outcome["message"], evidence_path=outcome.get("evidence_path"),
            module_name=module, test_case_id=case.id)
        db.add(row)
        results.append({"test_case_id": case.id, "check_name": case.name, "check_type": case.check_type,
            "source_type": case.source_type, "module_name": module, "status": outcome["status"],
            "critical": case.critical, "selection_reason": reasons.get(case.id, "selected"),
            "duration_ms": outcome["duration_ms"], "message": outcome["message"],
            "evidence_path": outcome.get("evidence_path")})
    decisions = calculate_decisions(results)
    run.total_checks = len(results); run.passed_checks = sum(x["status"] == "PASS" for x in results)
    run.failed_checks = run.total_checks - run.passed_checks
    run.go_nogo = decisions["application_decision"]; run.status = "COMPLETED"
    run.finished_at = datetime.now(timezone.utc); db.commit()
    return {"run_id": run.id, "build_version": build_version, "trigger_type": trigger,
            "application_decision": run.go_nogo, "selected_test_count": len(results),
            "modules": decisions["modules"], "results": results}

@router.post("/generate/openapi")
def generate_from_openapi(payload: OpenAPIGenerateRequest, db: Session = Depends(get_db)):
    """Generate safe, read-only GET endpoint checks from a supplied OpenAPI document."""
    app = db.query(models.Application).filter(models.Application.id == payload.application_id).first()
    if not app:
        raise HTTPException(404, "Application not found")
    paths = payload.document.get("paths", {})
    if not isinstance(paths, dict):
        raise HTTPException(400, "Invalid OpenAPI document: paths must be an object")
    suite = models.TestSuite(application_id=app.id, name=payload.suite_name,
                             module_name=payload.module_name, suite_type="REGRESSION")
    db.add(suite); db.commit(); db.refresh(suite)
    generated = []
    for path, methods in paths.items():
        if not isinstance(methods, dict) or "{" in path:
            continue
        operation = methods.get("get")
        if not isinstance(operation, dict):
            continue
        operation_name = operation.get("operationId") or f"GET {path}"
        expected = 200
        responses = operation.get("responses", {})
        success_codes = [int(code) for code in responses if str(code).isdigit() and 200 <= int(code) < 300]
        if success_codes:
            expected = 204 if 204 in success_codes and 200 not in success_codes else 200
        url = app.base_url.rstrip("/") + "/" + path.lstrip("/")
        case = models.TestCase(suite_id=suite.id, name=f"OpenAPI: {operation_name}",
            check_type="API", source_type="VISUAL", critical=True, enabled=True, configuration={})
        db.add(case); db.commit(); db.refresh(case)
        db.add(models.TestStep(test_case_id=case.id, step_order=1, action="api_request",
                               configuration={"method": "GET", "url": url}))
        db.add(models.TestStep(test_case_id=case.id, step_order=2, action="assert_status",
                               configuration={"expected": expected}))
        generated.append({"test_case_id": case.id, "name": case.name, "method": "GET", "url": url, "expected_status": expected})
    db.add(models.TestGeneration(application_id=app.id, suite_id=suite.id,
        source_format="OPENAPI", source_name=payload.document.get("info", {}).get("title"),
        generated_count=len(generated)))
    db.commit()
    return {"suite_id": suite.id, "suite_name": suite.name, "generated_count": len(generated),
            "generation_mode": "deterministic OpenAPI-based generation", "generated_cases": generated,
            "note": "Only safe GET operations without path parameters are generated. Review generated cases before using them as release gates."}

@router.post("/regression/run/{application_id}")
def run_regression(application_id: int, payload: RegressionRequest, db: Session = Depends(get_db)):
    app = db.query(models.Application).filter(models.Application.id == application_id,
                                               models.Application.enabled == True).first()
    if not app:
        raise HTTPException(404, "Application not found or disabled")
    cases = db.query(models.TestCase).join(models.TestSuite).filter(
        models.TestSuite.application_id == application_id,
        models.TestSuite.enabled == True, models.TestCase.enabled == True).all()
    previous_run = db.query(models.TestRun).filter(models.TestRun.application_id == application_id,
        models.TestRun.status == "COMPLETED").order_by(desc(models.TestRun.id)).first()
    previous_results = previous_run.results if previous_run else []
    selected, reasons = select_regression_cases(cases, previous_results, payload.changed_modules)
    if not selected:
        raise HTTPException(400, "No regression tests selected. Mark critical cases or supply changed_modules.")
    return _run_selected(app, payload.build_version, selected, reasons, db)

@router.post("/deployment/{application_id}")
def deployment_regression(application_id: int, payload: RegressionRequest,
                          x_webhook_token: str = Header(default=""), db: Session = Depends(get_db)):
    if not WEBHOOK_TOKEN or x_webhook_token != WEBHOOK_TOKEN:
        raise HTTPException(401, "Invalid deployment webhook token")
    app = db.query(models.Application).filter(models.Application.id == application_id,
                                               models.Application.enabled == True).first()
    if not app:
        raise HTTPException(404, "Application not found or disabled")
    cases = db.query(models.TestCase).join(models.TestSuite).filter(
        models.TestSuite.application_id == application_id,
        models.TestSuite.enabled == True, models.TestCase.enabled == True).all()
    prior = db.query(models.TestRun).filter(models.TestRun.application_id == application_id,
        models.TestRun.status == "COMPLETED").order_by(desc(models.TestRun.id)).first()
    selected, reasons = select_regression_cases(cases, prior.results if prior else [], payload.changed_modules)
    if not selected:
        raise HTTPException(400, "No regression tests selected for this deployment")
    return _run_selected(app, payload.build_version, selected, reasons, db, trigger="deployment-regression")

@router.post("/compare")
def compare_builds(payload: CompareRequest, db: Session = Depends(get_db)):
    baseline = db.query(models.TestRun).filter(models.TestRun.id == payload.baseline_run_id).first()
    candidate = db.query(models.TestRun).filter(models.TestRun.id == payload.candidate_run_id).first()
    if not baseline or not candidate:
        raise HTTPException(404, "One or both runs not found")
    if baseline.application_id != candidate.application_id:
        raise HTTPException(400, "Runs must belong to the same application")
    summary = compare_result_sets(baseline.results, candidate.results)
    item = models.BuildComparison(application_id=baseline.application_id,
        baseline_run_id=baseline.id, candidate_run_id=candidate.id, summary=summary)
    db.add(item); db.commit(); db.refresh(item)
    return {"comparison_id": item.id, "baseline_run_id": baseline.id,
            "baseline_build": baseline.build_version, "candidate_run_id": candidate.id,
            "candidate_build": candidate.build_version, "summary": summary}

@router.post("/failure-analysis")
def failure_analysis(payload: FailureAnalysisRequest):
    return analyze_failure(payload.message, payload.check_type)

@router.get("/history/{application_id}")
def regression_history(application_id: int, limit: int = 30, db: Session = Depends(get_db)):
    limit = max(1, min(limit, 100))
    runs = db.query(models.TestRun).filter(models.TestRun.application_id == application_id,
        models.TestRun.trigger_type.in_(["regression", "deployment-regression"])).order_by(desc(models.TestRun.id)).limit(limit).all()
    return [{"run_id": r.id, "build_version": r.build_version, "trigger": r.trigger_type,
             "decision": r.go_nogo, "total": r.total_checks, "passed": r.passed_checks,
             "failed": r.failed_checks, "started_at": r.started_at} for r in runs]
