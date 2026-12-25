"""Run automated checks for the functional testing platform (Phases 2 and 3).

The legacy smoke-test feature has been removed. Exit codes: 0=GO, 1=NO-GO, 2=INCOMPLETE.
"""
from __future__ import annotations
import argparse, compileall, json, os, platform, subprocess, sys, time, traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

def check(name: str, phase: str, status: str, detail: str, critical: bool=True, duration_ms: int=0):
    return {"name": name, "phase": phase, "status": status, "critical": critical,
            "detail": str(detail), "duration_ms": int(duration_ms)}

def run_command(name: str, phase: str, command: list[str], critical: bool=True):
    start=time.perf_counter()
    try:
        proc=subprocess.run(command,cwd=ROOT,text=True,capture_output=True,timeout=300,env=os.environ.copy())
        output=(proc.stdout+"\n"+proc.stderr).strip()
        return check(name,phase,"PASS" if proc.returncode==0 else "FAIL",
                     f"Command: {' '.join(command)}\nExit code: {proc.returncode}\n{output[-12000:]}",critical,(time.perf_counter()-start)*1000)
    except subprocess.TimeoutExpired as exc:
        return check(name,phase,"FAIL",f"Timed out after {exc.timeout} seconds.",critical,(time.perf_counter()-start)*1000)
    except Exception:
        return check(name,phase,"FAIL",traceback.format_exc(),critical,(time.perf_counter()-start)*1000)

def write_reports(results: list[dict[str,Any]], output_dir: Path):
    output_dir.mkdir(parents=True,exist_ok=True)
    failures=[x for x in results if x['status']=='FAIL']
    not_run=[x for x in results if x['status']=='NOT RUN']
    decision='NO-GO' if failures else ('INCOMPLETE / NO-GO' if not_run else 'GO')
    summary={"report_title":"Automated Functional Test Platform Report (Phases 2–3)",
      "generated_at_utc":datetime.now(timezone.utc).isoformat(),"project_root":str(ROOT),
      "python_version":sys.version,"platform":platform.platform(),"decision":decision,
      "total_checks":len(results),"passed":sum(x['status']=='PASS' for x in results),
      "failed":len(failures),"not_run":len(not_run),"critical_blockers":sum(x['critical'] and x['status'] in ('FAIL','NOT RUN') for x in results),
      "results":results,"failed_checks":failures,"not_run_checks":not_run,
      "go_nogo_rule":"GO only when every required check passes. Any critical FAIL or required check NOT RUN results in NO-GO / INCOMPLETE."}
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    payload=json.dumps(summary,indent=2,ensure_ascii=False)
    (output_dir/f'functional_test_report_{stamp}.json').write_text(payload,encoding='utf-8')
    (output_dir/'LATEST_TEST_REPORT.json').write_text(payload,encoding='utf-8')
    lines=["# Automated Functional Test Platform Report (Phases 2–3)","",f"- **Generated (UTC):** {summary['generated_at_utc']}",f"- **Decision:** **{decision}**",f"- **Summary:** {summary['passed']} PASS · {summary['failed']} FAIL · {summary['not_run']} NOT RUN · {summary['total_checks']} total","","## Detailed results","","| Phase | Check | Status | Duration | Critical | Detail |","|---|---|---:|---:|---|---|"]
    for x in results:
        detail=x['detail'].replace('|','\\|').replace('\n','<br>')
        lines.append(f"| {x['phase']} | {x['name']} | **{x['status']}** | {x['duration_ms']} ms | {'Yes' if x['critical'] else 'No'} | {detail} |")
    lines += ["","## Failed checks",""]
    lines += ([f"### {x['phase']} – {x['name']}\n\n{x['detail']}\n" for x in failures] if failures else ["No failed checks."])
    lines += ["","## Checks not run",""]
    lines += ([f"- **{x['phase']} – {x['name']}:** {x['detail']}" for x in not_run] if not_run else ["No checks were skipped."])
    lines += ["","## GO / NO-GO decision","",summary['go_nogo_rule'],"","## Environment","",f"- Python: `{sys.version.split()[0]}`",f"- Platform: `{platform.platform()}`","", "## Run report","","```powershell","python scripts/run_full_test_report.py","```","","Reports are written to `reports/` as timestamped Markdown/JSON and `LATEST_TEST_REPORT` copies.",""]
    md='\n'.join(lines)
    md_path=output_dir/f'functional_test_report_{stamp}.md'
    md_path.write_text(md,encoding='utf-8'); (output_dir/'LATEST_TEST_REPORT.md').write_text(md,encoding='utf-8')
    return summary,md_path,output_dir/f'functional_test_report_{stamp}.json'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',default=str(ROOT/'reports'))
    args=parser.parse_args(); results=[]
    start=time.perf_counter()
    ok=compileall.compile_dir(str(ROOT/'sanity_app'),quiet=1) and compileall.compile_dir(str(ROOT/'scripts'),quiet=1)
    results.append(check('Python source compilation','All phases','PASS' if ok else 'FAIL','Compiled sanity_app and scripts.',True,(time.perf_counter()-start)*1000))
    results.append(run_command('Phase 2 decision unit tests','Phase 2',[sys.executable,'-m','pytest','-q','tests/test_phase2_decisions.py']))
    results.append(run_command('Phase 3 intelligence unit tests','Phase 3',[sys.executable,'-m','pytest','-q','tests/test_phase3_intelligence.py']))
    route_check="from sanity_app.main import app; paths={r.path for r in app.routes}; required={'/health','/applications','/phase2/suites','/phase2/cases','/phase3/compare'}; missing=required-paths; assert not missing, f'Missing routes: {missing}'; forbidden={'/applications/{application_id}/run','/webhooks/deployment'}; assert not (forbidden & paths), f'Legacy smoke routes still present: {forbidden & paths}'; print(f'FastAPI route check PASS; {len(paths)} routes registered')"
    results.append(run_command('Backend import, functional routes and smoke-feature removal','All phases',[sys.executable,'-c',route_check]))
    results.append(run_command('Streamlit dashboard dependency','All phases',[sys.executable,'-c','import streamlit; print("Streamlit",streamlit.__version__)']))
    results.append(check('Phase 2 live UI/API suite execution','Phase 2','NOT RUN','Requires an authorized QA application, configured suites and test data.',True))
    results.append(check('Phase 3 live generation/regression/build comparison','Phase 3','NOT RUN','Requires a registered application, OpenAPI document, regression test data and two completed builds.',True))
    results.append(check('SQL Server connectivity','All phases','NOT RUN','Optional integration check; configure DATABASE_URL and an accessible SQL Server with ODBC Driver 18.',False))
    summary,md_path,json_path=write_reports(results,Path(args.output_dir))
    print(f"Decision: {summary['decision']}\nChecks: {summary['passed']} PASS, {summary['failed']} FAIL, {summary['not_run']} NOT RUN\nMarkdown report: {md_path}\nJSON report: {json_path}")
    return 1 if summary['failed'] else (2 if summary['not_run'] else 0)
if __name__=='__main__': raise SystemExit(main())
