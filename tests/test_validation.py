import pandas as pd
from revenuepulse.validation import validate_customers,validate_subscriptions,validate_events

def customers():
    return pd.DataFrame([{"customer_id":1,"company_name":"A","industry":"Tech","country":"India","signup_date":"2025-01-01","is_active":True}])
def plans():
    return pd.DataFrame([{"plan_id":1,"plan_name":"Starter","monthly_price":49}])
def subs():
    return pd.DataFrame([{"subscription_id":1,"customer_id":1,"plan_id":1,"start_date":"2025-01-02","end_date":None,"status":"active","mrr_amount":49}])

def test_valid_customers_pass(): assert validate_customers(customers()) == []
def test_duplicate_customer_fails():
    assert any("Duplicate" in x for x in validate_customers(pd.concat([customers(),customers()])))
def test_negative_mrr_fails():
    x=subs(); x.loc[0,"mrr_amount"]=-1
    assert any("negative MRR" in e for e in validate_subscriptions(x,customers(),plans()))
def test_orphan_customer_fails():
    x=subs(); x.loc[0,"customer_id"]=999
    assert any("missing customers" in e for e in validate_subscriptions(x,customers(),plans()))
def test_bad_event_direction_fails():
    e=pd.DataFrame([{"event_id":1,"subscription_id":1,"event_type":"UPGRADE","event_date":"2025-02-01","mrr_delta":-10}])
    assert any("non-positive" in x for x in validate_events(e,subs()))
