import pandas as pd
import pytest
from revenuepulse.analytics import period_mrr_metrics,movement_summary

def movement():
    return pd.DataFrame([
        {"customer_id":1,"beginning_mrr":100,"ending_mrr":150,"mrr_change":50,"movement_type":"Expansion"},
        {"customer_id":2,"beginning_mrr":200,"ending_mrr":0,"mrr_change":-200,"movement_type":"Churn"},
        {"customer_id":3,"beginning_mrr":0,"ending_mrr":75,"mrr_change":75,"movement_type":"New"},
    ])

def test_beginning_mrr(): assert period_mrr_metrics(movement())["Beginning MRR"]==300
def test_ending_mrr(): assert period_mrr_metrics(movement())["Ending MRR"]==225
def test_new_mrr(): assert period_mrr_metrics(movement())["New MRR"]==75
def test_expansion_mrr(): assert period_mrr_metrics(movement())["Expansion MRR"]==50
def test_churn_mrr(): assert period_mrr_metrics(movement())["Churned MRR"]==200
def test_nrr_excludes_new(): assert period_mrr_metrics(movement())["NRR %"]==50
def test_reconciliation(): assert abs(period_mrr_metrics(movement())["Reconciliation Difference"])<.01
def test_net_movement(): assert period_mrr_metrics(movement())["Net MRR Movement"]==-75
def test_movement_summary():
    s=movement_summary(movement())
    assert set(s.movement_type.astype(str))=={"New","Expansion","Churn"}
def test_reconciliation_failure():
    x=movement().copy(); x.loc[0,"ending_mrr"]=151
    with pytest.raises(ValueError): period_mrr_metrics(x)
