# Automated Functional Test Platform Report (Phases 2–3)

- **Generated (UTC):** 2026-12-25T15:32:04.757042+00:00
- **Decision:** **NO-GO**
- **Summary:** 4 PASS · 1 FAIL · 3 NOT RUN · 8 total

## Detailed results

| Phase | Check | Status | Duration | Critical | Detail |
|---|---|---:|---:|---|---|
| All phases | Python source compilation | **PASS** | 12 ms | Yes | Compiled sanity_app and scripts. |
| Phase 2 | Phase 2 decision unit tests | **PASS** | 3129 ms | Yes | Command: /opt/pyvenv/bin/python -m pytest -q tests/test_phase2_decisions.py<br>Exit code: 0<br>...                                                                      [100%]<br>3 passed in 0.10s |
| Phase 3 | Phase 3 intelligence unit tests | **PASS** | 4039 ms | Yes | Command: /opt/pyvenv/bin/python -m pytest -q tests/test_phase3_intelligence.py<br>Exit code: 0<br>...                                                                      [100%]<br>3 passed in 0.11s |
| All phases | Backend import, functional routes and smoke-feature removal | **PASS** | 2327 ms | Yes | Command: /opt/pyvenv/bin/python -c from sanity_app.main import app; paths={r.path for r in app.routes}; required={'/health','/applications','/phase2/suites','/phase2/cases','/phase3/compare'}; missing=required-paths; assert not missing, f'Missing routes: {missing}'; forbidden={'/applications/{application_id}/run','/webhooks/deployment'}; assert not (forbidden & paths), f'Legacy smoke routes still present: {forbidden & paths}'; print(f'FastAPI route check PASS; {len(paths)} routes registered')<br>Exit code: 0<br>FastAPI route check PASS; 18 routes registered |
| All phases | Streamlit dashboard dependency | **FAIL** | 913 ms | Yes | Command: /opt/pyvenv/bin/python -c import streamlit; print("Streamlit",streamlit.__version__)<br>Exit code: 1<br>Traceback (most recent call last):<br>  File "<string>", line 1, in <module><br>    import streamlit; print("Streamlit",streamlit.__version__)<br>    ^^^^^^^^^^^^^^^^<br>ModuleNotFoundError: No module named 'streamlit' |
| Phase 2 | Phase 2 live UI/API suite execution | **NOT RUN** | 0 ms | Yes | Requires an authorized QA application, configured suites and test data. |
| Phase 3 | Phase 3 live generation/regression/build comparison | **NOT RUN** | 0 ms | Yes | Requires a registered application, OpenAPI document, regression test data and two completed builds. |
| All phases | SQL Server connectivity | **NOT RUN** | 0 ms | No | Optional integration check; configure DATABASE_URL and an accessible SQL Server with ODBC Driver 18. |

## Failed checks

### All phases – Streamlit dashboard dependency

Command: /opt/pyvenv/bin/python -c import streamlit; print("Streamlit",streamlit.__version__)
Exit code: 1
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import streamlit; print("Streamlit",streamlit.__version__)
    ^^^^^^^^^^^^^^^^
ModuleNotFoundError: No module named 'streamlit'


## Checks not run

- **Phase 2 – Phase 2 live UI/API suite execution:** Requires an authorized QA application, configured suites and test data.
- **Phase 3 – Phase 3 live generation/regression/build comparison:** Requires a registered application, OpenAPI document, regression test data and two completed builds.
- **All phases – SQL Server connectivity:** Optional integration check; configure DATABASE_URL and an accessible SQL Server with ODBC Driver 18.

## GO / NO-GO decision

GO only when every required check passes. Any critical FAIL or required check NOT RUN results in NO-GO / INCOMPLETE.

## Environment

- Python: `3.13.5`
- Platform: `Linux-6.18.64-x86_64-with-glibc2.41`

## Run report

```powershell
python scripts/run_full_test_report.py
```

Reports are written to `reports/` as timestamped Markdown/JSON and `LATEST_TEST_REPORT` copies.
