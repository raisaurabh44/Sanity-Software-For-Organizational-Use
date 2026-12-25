# Phase 2 data model
- applications 1:N test_suites
- test_suites 1:N test_cases
- test_cases 1:N test_steps (ordered action configuration)
- test_runs 1:N test_results
- test_cases 1:N test_results (optional traceability)

Key fields: test_suites.module_name; test_cases.source_type (VISUAL/PYTHON); test_cases.check_type (UI/API); test_cases.python_code; test_steps.action/configuration; test_results.module_name/test_case_id.

Decision hierarchy: critical failed case => module NO-GO; non-critical failed case only => CONDITIONAL GO; all passed => GO. Any module NO-GO => application NO-GO; otherwise any conditional module => application CONDITIONAL GO.
