from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from .database import Base, engine, get_db
from . import models, schemas
from .security import current_user

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Sanity Go/No-Go API",
    description="Application registry and functional test orchestration for Phases 2 and 3",
    version="0.2.0",
)

@app.get("/health")
def health():
    return {"status": "healthy", "service": "Sanity Go/No-Go API"}

@app.post("/applications", response_model=schemas.ApplicationOut)
def create_application(payload: schemas.ApplicationCreate, db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    item = models.Application(
        name=payload.name,
        base_url=str(payload.base_url),
        environment=payload.environment,
        api_health_urls=[str(x) for x in payload.api_health_urls],
        enabled=payload.enabled,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

@app.get("/applications", response_model=list[schemas.ApplicationOut])
def list_applications(db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    return db.query(models.Application).order_by(models.Application.name).all()

# Shared run history is retained for Phase 2 functional and Phase 3 regression runs.
@app.get("/runs")
def list_runs(limit: int = 50, db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    limit = max(1, min(limit, 200))
    runs = db.query(models.TestRun).order_by(desc(models.TestRun.id)).limit(limit).all()
    return [{
        "run_id": r.id, "application_id": r.application_id,
        "application_name": r.application.name, "build_version": r.build_version,
        "trigger_type": r.trigger_type, "status": r.status, "decision": r.go_nogo,
        "total_checks": r.total_checks, "passed_checks": r.passed_checks,
        "failed_checks": r.failed_checks, "started_at": r.started_at,
        "finished_at": r.finished_at,
    } for r in runs]

@app.get("/runs/{run_id}")
def run_detail(run_id: int, db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    run = db.query(models.TestRun).filter(models.TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "run_id": run.id, "application_id": run.application_id,
        "application_name": run.application.name, "build_version": run.build_version,
        "trigger_type": run.trigger_type, "status": run.status, "decision": run.go_nogo,
        "total_checks": run.total_checks, "passed_checks": run.passed_checks,
        "failed_checks": run.failed_checks,
        "results": [{
            "check_name": x.check_name, "check_type": x.check_type,
            "status": x.status, "critical": x.critical,
            "duration_ms": x.duration_ms, "message": x.message,
            "evidence_path": x.evidence_path,
        } for x in run.results],
    }

from .routers.phase2 import router as phase2_router
app.include_router(phase2_router, dependencies=[Depends(current_user)])
from .routers.phase3 import router as phase3_router
app.include_router(phase3_router, dependencies=[Depends(current_user)])

from .routers.governance import router as governance_router
app.include_router(governance_router, dependencies=[Depends(current_user)])

from .routers.auth import router as auth_router
app.include_router(auth_router)
