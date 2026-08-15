import os, sys, traceback
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
load_dotenv()
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"src"))

from revenuepulse.db import extract_customers,extract_events,extract_subscriptions,get_engine
from revenuepulse.validation import run_quality_gate
from revenuepulse.analytics import customer_monthly_mrr,monthly_mrr_trend,period_customer_movement,period_mrr_metrics,movement_summary
from revenuepulse.anomaly import detect_anomalies, anomaly_summary
from revenuepulse.report import build_excel_report
from revenuepulse.output_validation import validate_report
from revenuepulse.emailer import send_report, send_failure_alert
from revenuepulse.ledger import start_run, finish_run, already_successful
from revenuepulse.runtime import configure_logging, retry

log=configure_logging()

@retry(attempts=3, base_delay=2)
def extract_all(start,end):
    subs=extract_subscriptions(start,end)
    events=extract_events(start,end)
    customers=extract_customers()
    with get_engine().connect() as c:
        plans=pd.read_sql("SELECT * FROM plans ORDER BY plan_id",c)
    return subs,events,customers,plans

def main():
    start=os.getenv("REPORT_PERIOD_START","2026-01-01"); end=os.getenv("REPORT_PERIOD_END","2026-08-01")
    engine=get_engine()
    run_id=start_run(engine,start,end)
    log.info("Pipeline started | run_id=%s | period=%s -> %s",run_id,start,end)
    try:
        if os.getenv("SKIP_DUPLICATE_RUNS","false").lower()=="true" and already_successful(engine,start,end):
            log.info("Successful run already exists for period; exiting idempotently.")
            finish_run(engine,run_id,"SKIPPED")
            return

        log.info("Extracting data")
        subs,events,customers,plans=extract_all(start,end)
        log.info("Extracted subscriptions=%s events=%s customers=%s plans=%s",len(subs),len(events),len(customers),len(plans))

        q=run_quality_gate(subs,events,customers,plans)
        log.info("Data quality status=%s",q["status"])
        if not q["passed"]:
            msg="; ".join(q["errors"])
            finish_run(engine,run_id,"FAILED",sum(q["rows"].values()),error_message=msg)
            send_failure_alert(msg,start,end)
            raise RuntimeError("Report blocked by data-quality gate: "+msg)

        monthly_customer = customer_monthly_mrr(subs,events,start,end)
        monthly=monthly_mrr_trend(monthly_customer)
        customer_movement=period_customer_movement(subs,customers,events,start,end)
        metrics=period_mrr_metrics(customer_movement)
        movement=movement_summary(customer_movement)
        anomalies=detect_anomalies(monthly,customer_movement,float(os.getenv("ANOMALY_Z_THRESHOLD","2.0")))
        asummary=anomaly_summary(anomalies)
        log.info("MRR reconciled | beginning=%.2f ending=%.2f diff=%.4f",metrics["Beginning MRR"],metrics["Ending MRR"],metrics["Reconciliation Difference"])
        log.info("Anomaly status=%s count=%s",asummary["status"],asummary["anomaly_count"])

        out=ROOT/"output"/"revenuepulse_report.xlsx"
        build_excel_report(out,metrics,monthly,movement,customer_movement,customers,events,q,start,end,anomalies)
        errors=validate_report(out,metrics)
        if errors:
            msg="; ".join(errors)
            finish_run(engine,run_id,"FAILED",len(subs)+len(events)+len(customers),report_path=out,error_message=msg,anomaly_count=asummary["anomaly_count"])
            send_failure_alert(msg,start,end)
            raise RuntimeError("Report output validation failed: "+msg)

        send_report(out,metrics,start,end,anomalies)
        finish_run(engine,run_id,"SUCCESS",len(subs)+len(events)+len(customers),report_path=out,anomaly_count=asummary["anomaly_count"])
        log.info("Pipeline completed successfully | report=%s",out)
        print(f"SUCCESS: {out}")
    except Exception as exc:
        log.error("Pipeline failed: %s",exc,exc_info=True)
        # If a lower-level failure escaped before a terminal ledger update,
        # attempt to mark the run failed without hiding the original error.
        try:
            finish_run(engine,run_id,"FAILED",error_message=str(exc))
        except Exception:
            log.error("Could not update run ledger",exc_info=True)
        raise

if __name__=="__main__": main()
