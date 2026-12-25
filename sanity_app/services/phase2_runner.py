import time, subprocess, sys, tempfile, os
from pathlib import Path
import requests
from playwright.sync_api import sync_playwright

UI_ACTIONS={'navigate','click','fill','select_option','check','uncheck','expect_visible','expect_text','wait'}
API_ACTIONS={'api_request','assert_status','assert_json_equals'}

def _var(v, variables):
    if isinstance(v,str) and v.startswith('${') and v.endswith('}'):
        key=v[2:-1]
        if key not in variables: raise ValueError(f'Unknown variable: {key}')
        return variables[key]
    return v

def run_visual(base_url, steps, evidence_dir, case_id):
    start=time.perf_counter(); logs=[]; shot=None; variables={}; page=None
    try:
        Path(evidence_dir).mkdir(parents=True,exist_ok=True)
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True); page=browser.new_page()
            for i,s in enumerate(steps,1):
                a=s['action']; c=s.get('configuration',{})
                if a not in UI_ACTIONS: raise ValueError(f'Unsupported UI action: {a}')
                if a=='navigate':
                    u=str(_var(c.get('url','/'),variables)); u=u if u.startswith(('http://','https://')) else base_url.rstrip('/')+'/'+u.lstrip('/')
                    page.goto(u,wait_until=c.get('wait_until','domcontentloaded'),timeout=int(c.get('timeout_ms',30000)))
                elif a=='click': page.locator(c['selector']).click(timeout=int(c.get('timeout_ms',10000)))
                elif a=='fill': page.locator(c['selector']).fill(str(_var(c.get('value',''),variables)))
                elif a=='select_option': page.locator(c['selector']).select_option(str(_var(c['value'],variables)))
                elif a=='check': page.locator(c['selector']).check()
                elif a=='uncheck': page.locator(c['selector']).uncheck()
                elif a=='expect_visible':
                    if not page.locator(c['selector']).is_visible(timeout=int(c.get('timeout_ms',10000))): raise AssertionError('Expected element not visible: '+c['selector'])
                elif a=='expect_text':
                    actual=page.locator(c['selector']).inner_text(timeout=int(c.get('timeout_ms',10000))); expected=str(_var(c['expected'],variables))
                    if expected not in actual: raise AssertionError(f'Expected {expected!r} in {actual!r}')
                elif a=='wait': page.wait_for_timeout(min(int(c.get('milliseconds',500)),10000))
                logs.append(f'{i}. {a}: PASS')
            shot=Path(evidence_dir)/f'case_{case_id}.png'; page.screenshot(path=str(shot),full_page=True); browser.close()
        return {'status':'PASS','message':'\n'.join(logs),'duration_ms':int((time.perf_counter()-start)*1000),'evidence_path':str(shot)}
    except Exception as e:
        try:
            if page and not page.is_closed():
                shot=Path(evidence_dir)/f'case_{case_id}_failure.png'; page.screenshot(path=str(shot),full_page=True)
        except Exception: shot=None
        return {'status':'FAIL','message':'\n'.join(logs+[f'FAILED: {e}']),'duration_ms':int((time.perf_counter()-start)*1000),'evidence_path':str(shot) if shot else None}

def run_api(steps):
    start=time.perf_counter(); logs=[]; variables={}; last=None; session=requests.Session()
    try:
        for i,s in enumerate(steps,1):
            a=s['action']; c=s.get('configuration',{})
            if a not in API_ACTIONS: raise ValueError(f'Unsupported API action: {a}')
            if a=='api_request':
                method=c.get('method','GET').upper(); url=str(_var(c['url'],variables))
                last=session.request(method,url,headers=c.get('headers',{}),json=c.get('json'),timeout=int(c.get('timeout_seconds',15)))
                variables['status_code']=last.status_code
                try: variables['response_json']=last.json()
                except ValueError: variables['response_json']=None
                variables['response_text']=last.text
                logs.append(f'{i}. {method} {url} -> {last.status_code}')
            elif a=='assert_status':
                if last is None: raise ValueError('assert_status requires api_request first')
                assert last.status_code==int(c['expected']),f'Expected HTTP {c["expected"]}, got {last.status_code}'
            elif a=='assert_json_equals':
                if last is None: raise ValueError('assert_json_equals requires api_request first')
                value=variables['response_json']
                for part in c['json_path'].split('.'): value=value[int(part)] if isinstance(value,list) else value[part]
                expected=_var(c['expected'],variables); assert value==expected,f'Expected {expected!r}, got {value!r}'
            logs.append(f'{i}. {a}: PASS')
        return {'status':'PASS','message':'\n'.join(logs),'duration_ms':int((time.perf_counter()-start)*1000),'evidence_path':None}
    except Exception as e:
        return {'status':'FAIL','message':'\n'.join(logs+[f'FAILED: {e}']),'duration_ms':int((time.perf_counter()-start)*1000),'evidence_path':None}
    finally: session.close()

def run_python(code, case_id, timeout=45):
    start=time.perf_counter()
    if not code or not code.strip(): return {'status':'FAIL','message':'Python test code is empty','duration_ms':0,'evidence_path':None}
    with tempfile.TemporaryDirectory(prefix='sanity_pytest_') as d:
        f=Path(d)/f'test_case_{case_id}.py'; f.write_text(code,encoding='utf-8')
        try:
            p=subprocess.run([sys.executable,'-m','pytest',str(f),'-q'],capture_output=True,text=True,cwd=d,env=os.environ.copy(),timeout=timeout)
            return {'status':'PASS' if p.returncode==0 else 'FAIL','message':(p.stdout+'\n'+p.stderr)[-12000:],'duration_ms':int((time.perf_counter()-start)*1000),'evidence_path':None}
        except subprocess.TimeoutExpired:
            return {'status':'FAIL','message':f'Python test timed out after {timeout}s','duration_ms':int((time.perf_counter()-start)*1000),'evidence_path':None}
