"""Deterministic Phase 3 helpers. No external LLM/API key is required."""
from collections import defaultdict


def select_regression_cases(cases, previous_results, changed_modules=None):
    """Select critical, previously failing, or changed-module test cases."""
    changed = {x.casefold() for x in (changed_modules or [])}
    failed_ids = {r.test_case_id for r in previous_results if r.status == "FAIL" and r.test_case_id}
    selected, reasons = [], {}
    for case in cases:
        module = (case.suite.module_name or "General").casefold()
        if case.critical:
            selected.append(case); reasons[case.id] = "critical test"
        elif case.id in failed_ids:
            selected.append(case); reasons[case.id] = "failed in previous run"
        elif changed and module in changed:
            selected.append(case); reasons[case.id] = "module changed in this deployment"
    return selected, reasons


def analyze_failure(message, check_type=""):
    text = (message or "").lower()
    hints = []
    patterns = [
        (("timeout", "timed out"), "Timeout or slow response", "Check application response time, network latency and configured timeout."),
        (("connection refused", "name or service not known", "connectionerror"), "Connectivity failure", "Verify the target host, port, DNS, service availability and network access."),
        (("404", "not found"), "Resource or route not found", "Verify the endpoint, route, deployment version and resource identifier."),
        (("401", "403", "unauthorized", "forbidden"), "Authentication or authorization failure", "Verify credentials, token expiry, roles and permissions."),
        (("500", "internal server error"), "Application server error", "Inspect server-side logs and exception traces for the failing request."),
        (("strict mode violation", "locator", "selector"), "UI locator mismatch", "Inspect the DOM and prefer stable data-testid or accessible role/name selectors."),
        (("assertion", "expected", "got"), "Expected-versus-actual mismatch", "Compare the test expectation with the current product requirement and response payload."),
    ]
    for needles, title, advice in patterns:
        if any(n in text for n in needles):
            hints.append({"category": title, "recommendation": advice})
    if not hints:
        hints.append({"category": "Unclassified test failure", "recommendation": "Review the complete execution log, screenshot and application logs; reproduce the failure in the same environment."})
    return {"engine": "rule-based diagnostic assistant", "check_type": check_type, "hints": hints,
            "disclaimer": "Diagnostic suggestions are hypotheses, not proof of root cause."}


def compare_result_sets(baseline, candidate):
    old = {r.test_case_id: r for r in baseline if r.test_case_id}
    new = {r.test_case_id: r for r in candidate if r.test_case_id}
    newly_failed, recovered, unchanged_failed, newly_passed = [], [], [], []
    for case_id in sorted(set(old) | set(new)):
        a, b = old.get(case_id), new.get(case_id)
        if a is None and b:
            newly_passed.append(case_id) if b.status == "PASS" else newly_failed.append(case_id)
        elif b is None:
            continue
        elif a.status == "PASS" and b.status == "FAIL":
            newly_failed.append(case_id)
        elif a.status == "FAIL" and b.status == "PASS":
            recovered.append(case_id)
        elif a.status == "FAIL" and b.status == "FAIL":
            unchanged_failed.append(case_id)
    return {"newly_failed_case_ids": newly_failed, "recovered_case_ids": recovered,
            "still_failing_case_ids": unchanged_failed, "new_case_ids_passing": newly_passed,
            "baseline_cases": len(old), "candidate_cases": len(new)}
