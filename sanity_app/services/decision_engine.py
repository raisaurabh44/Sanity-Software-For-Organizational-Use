def calculate_decisions(results):
    modules={}
    for r in results:
        name=r.get('module_name') or 'General'
        b=modules.setdefault(name, {'total':0,'passed':0,'failed':0,'critical_failed':0})
        b['total']+=1
        if r['status']=='PASS': b['passed']+=1
        else:
            b['failed']+=1
            if r.get('critical',True): b['critical_failed']+=1
    for b in modules.values():
        b['decision']='NO-GO' if b['critical_failed'] else ('CONDITIONAL GO' if b['failed'] else 'GO')
        b['pass_rate']=round(100*b['passed']/b['total'],1) if b['total'] else 0
    overall='NO-GO' if any(x['decision']=='NO-GO' for x in modules.values()) else ('CONDITIONAL GO' if any(x['decision']=='CONDITIONAL GO' for x in modules.values()) else 'GO')
    return {'application_decision':overall,'modules':modules}
