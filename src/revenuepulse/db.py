import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql"

def get_engine():
    return create_engine(
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )

def load_sql(name):
    p = SQL_DIR / name
    q = p.read_text(encoding="utf-8")
    if not q.strip():
        raise ValueError(f"Empty SQL file: {p}")
    return q

def _read(name, params=None):
    with get_engine().connect() as c:
        return pd.read_sql(text(load_sql(name)), c, params=params)

def extract_subscriptions(start, end):
    return _read("subscriptions.sql", {"period_start": start, "period_end": end})

def extract_events(start, end):
    return _read("events.sql", {"period_start": start, "period_end": end})

def extract_customers():
    return _read("customers.sql")
