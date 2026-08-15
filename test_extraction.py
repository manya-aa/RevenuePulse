import sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"src"))
from revenuepulse.db import extract_subscriptions,extract_events,extract_customers,get_engine
from revenuepulse.validation import run_quality_gate
start="2026-01-01"; end="2026-08-01"
subs=extract_subscriptions(start,end); events=extract_events(start,end); customers=extract_customers()
with get_engine().connect() as c: plans=pd.read_sql("SELECT * FROM plans",c)
print("\nSUBSCRIPTIONS\n",subs.head(),"\nRows:",len(subs))
print("\nEVENTS\n",events.head(),"\nRows:",len(events))
print("\nCUSTOMERS\n",customers.head(),"\nRows:",len(customers))
q=run_quality_gate(subs,events,customers,plans)
print("\nDATA QUALITY\nStatus:",q["status"])
for e in q["errors"]: print("❌",e)
