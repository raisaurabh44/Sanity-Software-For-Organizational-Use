"""Sequential governance workflow and auditable decision rules."""
from datetime import datetime, timezone

STAGES = [
    "USER_CUSTOMER",
    "ORIGINATING_SYSTEM",
    "RULE_ENGINE",
    "MANAGEMENT_SYSTEM",
    "INTERNAL_RISK_AUDIT",
    "EXTERNAL_INSPECTOR_AUDITOR",
    "LEGAL_OBLIGATION_CLOSURE",
]

ALLOWED = {"PENDING", "IN_PROGRESS", "APPROVED", "REJECTED", "RETURNED", "NOT_APPLICABLE"}
TERMINAL_APPROVAL = {"APPROVED", "NOT_APPLICABLE"}


def utcnow():
    return datetime.now(timezone.utc)


def stage_gate(case, stage_name):
    """Only permit a stage to start after all preceding stages are approved."""
    index = STAGES.index(stage_name)
    for prior in STAGES[:index]:
        record = next((x for x in case.stages if x.stage_name == prior), None)
        if record is None or record.status not in TERMINAL_APPROVAL:
            return False, f"Blocked: {prior} must be APPROVED before {stage_name}."
    return True, "Stage gate passed."


def evaluate_rule_engine(rule_payload):
    """Generic configurable BRF-style rules; no proprietary Laxium integration implied."""
    rules = (rule_payload or {}).get("rules", [])
    if not rules:
        return {"decision": "REVIEW_REQUIRED", "matched": [], "failed": [],
                "message": "No rules configured. A human rule-owner must review and approve."}
    matched, failed = [], []
    for rule in rules:
        name = str(rule.get("name", "Unnamed rule"))
        passed = bool(rule.get("passed", False))
        (matched if passed else failed).append({"name": name, "critical": bool(rule.get("critical", True)),
                                                "detail": str(rule.get("detail", ""))})
    critical_failures = [x for x in failed if x["critical"]]
    if critical_failures:
        decision = "REJECTED"
    elif failed:
        decision = "CONDITIONAL_APPROVAL"
    else:
        decision = "APPROVED"
    return {"decision": decision, "matched": matched, "failed": failed,
            "message": "Rule evaluation completed; approval remains subject to subsequent governance stages."}
