from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from ..database import get_db
from .. import models
from ..services.governance import STAGES, ALLOWED, TERMINAL_APPROVAL, stage_gate, evaluate_rule_engine
from ..security import current_user, require_stage_admin

router = APIRouter(prefix="/governance", tags=["Governance workflow"])
ROLE = {
    "USER_CUSTOMER": "User / Customer",
    "ORIGINATING_SYSTEM": "Originating System Owner",
    "RULE_ENGINE": "Saurabh Pvt Ltd Rule Engine Administrator",
    "MANAGEMENT_SYSTEM": "Management Approver",
    "INTERNAL_RISK_AUDIT": "Internal Risk Audit",
    "EXTERNAL_INSPECTOR_AUDITOR": "External Inspector / Auditor",
    "LEGAL_OBLIGATION_CLOSURE": "Legal & Compliance Owner",
}

def audit(db, case_id, actor, action, stage=None, old=None, new=None, details=None, evidence=None):
    db.add(models.GovernanceAuditEvent(case_id=case_id, actor=actor, action=action,
        stage_name=stage, from_status=old, to_status=new, details=details, evidence_reference=evidence))

def get_case(db, case_id):
    item = db.query(models.GovernanceCase).options(joinedload(models.GovernanceCase.stages),
        joinedload(models.GovernanceCase.obligations), joinedload(models.GovernanceCase.audit_events)).filter(
        models.GovernanceCase.id == case_id).first()
    if not item:
        raise HTTPException(404, "Governance case not found")
    return item

def case_out(c):
    return {"id": c.id, "reference": c.reference, "subject": c.subject, "customer_name": c.customer_name,
        "originating_system": c.originating_system, "description": c.description,
        "overall_status": c.overall_status, "current_stage": c.current_stage, "created_by": c.created_by,
        "created_at": c.created_at, "stages": [{"id":s.id,"stage_name":s.stage_name,"sequence_no":s.sequence_no,
        "status":s.status,"owner_role":s.owner_role,"assigned_to":s.assigned_to,"decision":s.decision,
        "notes":s.notes,"evidence_reference":s.evidence_reference,"evidence_metadata":s.evidence_metadata,
        "completed_at":s.completed_at} for s in c.stages],
        "obligations": [{"id":o.id,"stage_name":o.stage_name,"obligation_code":o.obligation_code,
        "description":o.description,"jurisdiction":o.jurisdiction,"mandatory":o.mandatory,"status":o.status,
        "due_date":o.due_date,"evidence_reference":o.evidence_reference,"verified_by":o.verified_by} for o in c.obligations],
        "audit_events": [{"id":e.id,"stage_name":e.stage_name,"actor":e.actor,"action":e.action,
        "from_status":e.from_status,"to_status":e.to_status,"details":e.details,
        "evidence_reference":e.evidence_reference,"created_at":e.created_at} for e in c.audit_events]}

@router.post("/cases")
def create_case(payload: dict, db: Session = Depends(get_db)):
    required = ["reference", "subject", "customer_name", "originating_system", "created_by"]
    missing = [k for k in required if not str(payload.get(k, "")).strip()]
    if missing: raise HTTPException(400, f"Required fields: {', '.join(missing)}")
    if payload.get("application_id") and not db.query(models.Application).filter_by(id=payload["application_id"]).first():
        raise HTTPException(404, "Application not found")
    if db.query(models.GovernanceCase).filter_by(reference=payload["reference"]).first():
        raise HTTPException(409, "Reference already exists")
    c = models.GovernanceCase(reference=payload["reference"], subject=payload["subject"],
        customer_name=payload["customer_name"], originating_system=payload["originating_system"],
        application_id=payload.get("application_id"), description=payload.get("description"), created_by=payload["created_by"])
    db.add(c); db.flush()
    for i, stage in enumerate(STAGES, 1):
        db.add(models.GovernanceStage(case_id=c.id, stage_name=stage, sequence_no=i,
            status="IN_PROGRESS" if i == 1 else "PENDING", owner_role=ROLE[stage]))
        db.add(models.LegalObligation(case_id=c.id, stage_name=stage,
            obligation_code=f"LEGAL-MAP-{i:02d}",
            description="Map and evidence all applicable statutory, regulatory, contractual, policy, privacy, security and record-retention obligations for this stage. Replace or supplement this mapping with specific obligations for the applicable jurisdiction.",
            jurisdiction="To be confirmed", mandatory=True, status="OPEN"))
    audit(db, c.id, payload["created_by"], "CASE_CREATED", "USER_CUSTOMER", details="Governance case registered with a mandatory legal-obligation mapping checkpoint for every stage.")
    db.commit(); return case_out(get_case(db, c.id))

@router.get("/cases")
def list_cases(db: Session = Depends(get_db)):
    rows = db.query(models.GovernanceCase).order_by(models.GovernanceCase.id.desc()).all()
    return [{"id":x.id,"reference":x.reference,"subject":x.subject,"customer_name":x.customer_name,
        "overall_status":x.overall_status,"current_stage":x.current_stage,"created_at":x.created_at} for x in rows]

@router.get("/cases/{case_id}")
def detail(case_id: int, db: Session = Depends(get_db)):
    return case_out(get_case(db, case_id))

@router.post("/cases/{case_id}/stages/{stage_name}/transition")
def transition(case_id: int, stage_name: str, payload: dict, db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    stage_name = stage_name.upper()
    if stage_name not in STAGES: raise HTTPException(400, "Unknown governance stage")
    require_stage_admin(stage_name, user)
    new = str(payload.get("status", "")).upper()
    if new not in ALLOWED: raise HTTPException(400, f"Status must be one of {sorted(ALLOWED)}")
    actor = user.username
    c = get_case(db, case_id)
    stage = next(s for s in c.stages if s.stage_name == stage_name)
    if stage.status in TERMINAL_APPROVAL: raise HTTPException(409, "This stage is already closed")
    ok, reason = stage_gate(c, stage_name)
    if not ok: raise HTTPException(409, reason)
    if new == "APPROVED":
        stage_open = [o for o in c.obligations if o.stage_name == stage_name and o.mandatory and o.status != "CLOSED"]
        if stage_open:
            raise HTTPException(409, f"Cannot approve {stage_name}: close its {len(stage_open)} mandatory legal-obligation mapping/checkpoint(s) and attach evidence first")
    if new == "APPROVED" and stage_name in {"INTERNAL_RISK_AUDIT", "EXTERNAL_INSPECTOR_AUDITOR", "LEGAL_OBLIGATION_CLOSURE"} and not payload.get("evidence_reference"):
        raise HTTPException(400, "Evidence reference is mandatory for this approval")
    if stage_name == "RULE_ENGINE" and new in {"APPROVED", "REJECTED"}:
        evaluation = evaluate_rule_engine(payload.get("rule_payload", {}))
        if evaluation["decision"] == "REVIEW_REQUIRED": raise HTTPException(409, evaluation["message"])
        if evaluation["decision"] == "REJECTED" and new == "APPROVED": raise HTTPException(409, "Critical rule failure: rule engine cannot approve")
        if evaluation["decision"] == "APPROVED" and new == "REJECTED": raise HTTPException(409, "Rule engine result is APPROVED; use APPROVED or document a manual override outside this automatic evaluation")
        stage.evidence_metadata = evaluation
        stage.decision = evaluation["decision"]
    if stage_name == "LEGAL_OBLIGATION_CLOSURE" and new == "APPROVED":
        open_items = [o for o in c.obligations if o.mandatory and o.status != "CLOSED"]
        if open_items: raise HTTPException(409, f"Cannot close: {len(open_items)} mandatory legal obligation(s) remain open")
    old = stage.status; stage.status = new; stage.assigned_to = payload.get("assigned_to", stage.assigned_to)
    stage.notes = payload.get("notes", stage.notes); stage.evidence_reference = payload.get("evidence_reference", stage.evidence_reference)
    if new in TERMINAL_APPROVAL: stage.completed_at = datetime.now(timezone.utc)
    audit(db, c.id, actor, "STAGE_TRANSITION", stage_name, old, new, stage.notes, stage.evidence_reference)
    if new == "REJECTED": c.overall_status = "REJECTED"
    elif new == "RETURNED": c.overall_status = "RETURNED"
    elif new == "APPROVED":
        next_stage = next((x for x in STAGES if x != stage_name and next((z for z in c.stages if z.stage_name == x)).sequence_no > stage.sequence_no), None)
        if next_stage:
            c.current_stage = next_stage
            next_record = next(z for z in c.stages if z.stage_name == next_stage)
            if next_record.status == "PENDING": next_record.status = "IN_PROGRESS"
        else: c.overall_status = "COMPLIANCE_CLOSED"
    else: c.overall_status = "IN_PROGRESS"
    db.commit(); return case_out(get_case(db, c.id))

@router.post("/cases/{case_id}/obligations")
def add_obligation(case_id: int, payload: dict, db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    c = get_case(db, case_id); stage = str(payload.get("stage_name", "")).upper()
    require_stage_admin(stage, user)
    if stage not in STAGES: raise HTTPException(400, "Valid stage_name is required")
    for k in ("obligation_code", "description"):
        if not str(payload.get(k, "")).strip(): raise HTTPException(400, f"{k} is required")
    o = models.LegalObligation(case_id=c.id, stage_name=stage, obligation_code=payload["obligation_code"],
        description=payload["description"], jurisdiction=payload.get("jurisdiction"),
        mandatory=bool(payload.get("mandatory", True)), due_date=datetime.fromisoformat(payload["due_date"]) if payload.get("due_date") else None,
        evidence_reference=payload.get("evidence_reference"))
    db.add(o); audit(db, c.id, user.username, "LEGAL_OBLIGATION_ADDED", stage, details=payload["description"], evidence=payload.get("evidence_reference"))
    db.commit(); return {"id":o.id,"status":o.status,"obligation_code":o.obligation_code}

@router.post("/cases/{case_id}/obligations/{obligation_id}/close")
def close_obligation(case_id: int, obligation_id: int, payload: dict, db: Session = Depends(get_db), user: models.GovernanceUser = Depends(current_user)):
    c = get_case(db, case_id); o = next((x for x in c.obligations if x.id == obligation_id), None)
    if not o: raise HTTPException(404, "Obligation not found")
    require_stage_admin(o.stage_name, user)
    if not payload.get("evidence_reference"):
        raise HTTPException(400, "evidence_reference is required to close an obligation")
    o.status = "CLOSED"; o.verified_by = user.username; o.verified_at = datetime.now(timezone.utc)
    o.evidence_reference = payload["evidence_reference"]
    audit(db, c.id, user.username, "LEGAL_OBLIGATION_CLOSED", o.stage_name, "OPEN", "CLOSED", payload.get("notes"), o.evidence_reference)
    db.commit(); return {"id":o.id,"status":o.status,"verified_by":o.verified_by}


def validate_stage(c, stage_name):
    """Read-only automatic checklist. Human attestations are never auto-approved."""
    stage = next((s for s in c.stages if s.stage_name == stage_name), None)
    if stage is None:
        return {"stage_name": stage_name, "status": "FAIL", "checks": [{"check":"Stage record exists","status":"FAIL","detail":"Stage record is missing."}]}
    checks = []
    def add(name, ok, detail, pending=False):
        checks.append({"check": name, "status": "PENDING" if pending else ("PASS" if ok else "FAIL"), "detail": detail})
    add("Required case fields", all(str(x or "").strip() for x in [c.reference,c.subject,c.customer_name,c.originating_system,c.created_by]), "Reference, subject, customer, originating system and creator must be present.")
    stage_obligations = [o for o in c.obligations if o.stage_name == stage_name and o.mandatory]
    open_obligations = [o for o in stage_obligations if o.status != "CLOSED"]
    add("Mandatory stage obligations", not open_obligations, f"{len(open_obligations)} mandatory obligation(s) remain open." if open_obligations else "All mandatory obligations for this stage are closed.")
    prior_ok, prior_detail = stage_gate(c, stage_name)
    add("Preceding-stage gate", prior_ok, prior_detail)
    if stage_name == "USER_CUSTOMER":
        add("Submission description", bool((c.description or "").strip()), "Business purpose/description is required.")
    elif stage_name == "ORIGINATING_SYSTEM":
        add("Source-system details", bool((c.originating_system or "").strip()), "Originating system is recorded; source record reconciliation still requires owner verification.", pending=True)
    elif stage_name == "RULE_ENGINE":
        decision = (stage.decision or "").upper()
        add("Rule evaluation", decision in {"APPROVED","CONDITIONAL_APPROVAL"}, f"Recorded rule-engine decision: {decision or 'not evaluated'}.", pending=not decision)
    elif stage_name == "MANAGEMENT_SYSTEM":
        add("Management rationale", bool((stage.notes or "").strip()), "Management decision rationale is required.", pending=not bool((stage.notes or "").strip()))
        add("Management owner", bool((stage.assigned_to or "").strip()), "A responsible management owner must be assigned.", pending=not bool((stage.assigned_to or "").strip()))
    elif stage_name == "INTERNAL_RISK_AUDIT":
        add("Risk audit evidence", bool((stage.evidence_reference or "").strip()), "Risk assessment and mitigation evidence reference is required.", pending=not bool((stage.evidence_reference or "").strip()))
        add("Risk audit findings", bool((stage.notes or "").strip()), "Record risk rating, control findings and mitigation decision.", pending=not bool((stage.notes or "").strip()))
    elif stage_name == "EXTERNAL_INSPECTOR_AUDITOR":
        add("Independent auditor evidence", bool((stage.evidence_reference or "").strip()), "Independent report reference is required.", pending=not bool((stage.evidence_reference or "").strip()))
        add("Auditor findings", bool((stage.notes or "").strip()), "Record auditor identity, scope and findings.", pending=not bool((stage.notes or "").strip()))
    elif stage_name == "LEGAL_OBLIGATION_CLOSURE":
        all_open = [o for o in c.obligations if o.mandatory and o.status != "CLOSED"]
        add("All mandatory obligations closed", not all_open, f"{len(all_open)} mandatory obligation(s) remain open.")
        add("Final compliance evidence", bool((stage.evidence_reference or "").strip()), "Final compliance report/evidence reference is required.", pending=not bool((stage.evidence_reference or "").strip()))
    statuses = {x["status"] for x in checks}
    result = "FAIL" if "FAIL" in statuses else ("PENDING" if "PENDING" in statuses else "PASS")
    return {"stage_name": stage_name, "status": result, "checks": checks,
            "human_approval_required": stage_name in {"MANAGEMENT_SYSTEM","INTERNAL_RISK_AUDIT","EXTERNAL_INSPECTOR_AUDITOR","LEGAL_OBLIGATION_CLOSURE"},
            "stage_status": stage.status, "note": "PASS means automated checks passed only; it does not itself approve the stage."}

@router.get("/cases/{case_id}/validation")
def validate_case(case_id: int, db: Session = Depends(get_db)):
    c = get_case(db, case_id)
    results = [validate_stage(c, name) for name in STAGES]
    return {"case_id": c.id, "reference": c.reference, "stages": results,
            "overall_validation": "FAIL" if any(x["status"] == "FAIL" for x in results) else ("PENDING" if any(x["status"] == "PENDING" for x in results) else "PASS"),
            "automatic_only": True}

@router.get("/cases/{case_id}/report")
def report(case_id: int, db: Session = Depends(get_db)):
    c = get_case(db, case_id)
    return {"report_title":"Governance, Risk, Audit & Legal Compliance Report", "case":case_out(c),
        "stage_completion":sum(1 for s in c.stages if s.status in TERMINAL_APPROVAL), "stage_total":len(STAGES),
        "mandatory_obligations_open":sum(1 for o in c.obligations if o.mandatory and o.status != "CLOSED"),
        "external_auditor_report":next((s.evidence_reference for s in c.stages if s.stage_name == "EXTERNAL_INSPECTOR_AUDITOR"), None),
        "final_compliance_status":"CLOSED" if c.overall_status == "COMPLIANCE_CLOSED" else "OPEN"}
