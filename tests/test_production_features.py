import pandas as pd
from pathlib import Path
from revenuepulse.anomaly import detect_anomalies, anomaly_summary
from revenuepulse.output_validation import validate_report

def test_anomaly_needs_history():
    m=pd.DataFrame({"month":pd.to_datetime(["2026-01-01","2026-02-01"]),
                    "Ending MRR":[100,120]})
    a=detect_anomalies(m,pd.DataFrame())
    assert a.iloc[0]["status"]=="INSUFFICIENT_HISTORY"

def test_anomaly_summary_empty():
    assert anomaly_summary(pd.DataFrame())["status"]=="NO_DATA"

def test_output_validation_missing_file():
    errors=validate_report(Path("/tmp/does-not-exist.xlsx"),{"Reconciliation Difference":0,"NRR %":100})
    assert errors

def test_output_validation_reconciliation():
    errors=validate_report(Path("/tmp/does-not-exist.xlsx"),{"Reconciliation Difference":10,"NRR %":100})
    assert errors
