from types import SimpleNamespace
from sanity_app.services.governance import STAGES, stage_gate, evaluate_rule_engine

def test_stage_gate_blocks_until_previous_stage_approved():
    case = SimpleNamespace(stages=[SimpleNamespace(stage_name=s, status=("APPROVED" if i == 0 else "PENDING")) for i,s in enumerate(STAGES)])
    assert stage_gate(case, STAGES[1])[0] is True
    assert stage_gate(case, STAGES[2])[0] is False

def test_rule_engine_rejects_critical_failure():
    out = evaluate_rule_engine({"rules":[{"name":"KYC","passed":False,"critical":True}]})
    assert out["decision"] == "REJECTED"

def test_rule_engine_conditional_on_noncritical_failure():
    out = evaluate_rule_engine({"rules":[{"name":"Optional check","passed":False,"critical":False}]})
    assert out["decision"] == "CONDITIONAL_APPROVAL"

def test_rule_engine_requires_human_review_when_no_rules():
    assert evaluate_rule_engine({})["decision"] == "REVIEW_REQUIRED"
