from types import SimpleNamespace
from sanity_app.services.phase3_intelligence import analyze_failure, compare_result_sets, select_regression_cases

def test_failure_analysis_identifies_http_500():
    result = analyze_failure('Request failed with HTTP 500 internal server error', 'API')
    assert result['hints'][0]['category'] == 'Application server error'

def test_compare_detects_new_failure_and_recovery():
    old = [SimpleNamespace(test_case_id=1, status='PASS'), SimpleNamespace(test_case_id=2, status='FAIL')]
    new = [SimpleNamespace(test_case_id=1, status='FAIL'), SimpleNamespace(test_case_id=2, status='PASS')]
    result = compare_result_sets(old, new)
    assert result['newly_failed_case_ids'] == [1]
    assert result['recovered_case_ids'] == [2]

def test_regression_selects_critical_and_previously_failed():
    suite = SimpleNamespace(module_name='Users')
    cases = [SimpleNamespace(id=1, critical=True, suite=suite), SimpleNamespace(id=2, critical=False, suite=suite)]
    previous = [SimpleNamespace(test_case_id=2, status='FAIL')]
    selected, reasons = select_regression_cases(cases, previous, [])
    assert {c.id for c in selected} == {1, 2}
    assert reasons[1] == 'critical test'
    assert reasons[2] == 'failed in previous run'
