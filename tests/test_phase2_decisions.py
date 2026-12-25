from sanity_app.services.decision_engine import calculate_decisions

def test_critical_failure_blocks_module_and_application():
    out=calculate_decisions([{'module_name':'Users','status':'FAIL','critical':True}])
    assert out['modules']['Users']['decision']=='NO-GO'
    assert out['application_decision']=='NO-GO'

def test_optional_failure_is_conditional_go():
    out=calculate_decisions([{'module_name':'Reports','status':'FAIL','critical':False}])
    assert out['modules']['Reports']['decision']=='CONDITIONAL GO'
    assert out['application_decision']=='CONDITIONAL GO'

def test_other_module_can_go_independently():
    out=calculate_decisions([{'module_name':'Users','status':'FAIL','critical':True},{'module_name':'Dashboard','status':'PASS','critical':True}])
    assert out['modules']['Users']['decision']=='NO-GO'
    assert out['modules']['Dashboard']['decision']=='GO'
    assert out['application_decision']=='NO-GO'
