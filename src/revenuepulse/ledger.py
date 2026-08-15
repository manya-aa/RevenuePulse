from datetime import datetime, timezone
from sqlalchemy import text

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS report_runs (
    run_id BIGSERIAL PRIMARY KEY,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    status VARCHAR(20) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    rows_processed INTEGER,
    report_path TEXT,
    error_message TEXT,
    anomaly_count INTEGER DEFAULT 0
);
"""

def ensure_ledger(engine):
    with engine.begin() as c:
        c.execute(text(CREATE_SQL))

def start_run(engine, start, end):
    ensure_ledger(engine)
    with engine.begin() as c:
        r = c.execute(text("""
            INSERT INTO report_runs(period_start,period_end,status,started_at)
            VALUES (:s,:e,'RUNNING',:t)
            RETURNING run_id
        """), {"s":start,"e":end,"t":datetime.now(timezone.utc)})
        return r.scalar()

def finish_run(engine, run_id, status, rows_processed=None, report_path=None, error_message=None, anomaly_count=0):
    with engine.begin() as c:
        c.execute(text("""
            UPDATE report_runs
            SET status=:status, completed_at=:t, rows_processed=:rows,
                report_path=:path, error_message=:err, anomaly_count=:anoms
            WHERE run_id=:id
        """), {"status":status,"t":datetime.now(timezone.utc),"rows":rows_processed,
               "path":str(report_path) if report_path else None,"err":error_message,
               "anoms":anomaly_count,"id":run_id})

def already_successful(engine, start, end):
    ensure_ledger(engine)
    with engine.connect() as c:
        return c.execute(text("""
            SELECT EXISTS(
              SELECT 1 FROM report_runs
              WHERE period_start=:s AND period_end=:e AND status='SUCCESS'
            )
        """), {"s":start,"e":end}).scalar()
