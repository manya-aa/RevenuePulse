import pandas as pd

VALID = {"NEW", "UPGRADE", "DOWNGRADE", "CANCEL", "REACTIVATE"}

def validate_customers(df):
    e = []
    if df.empty: return ["Customers dataset is empty."]
    for c in ["customer_id","company_name","industry","country","signup_date","is_active"]:
        if c not in df.columns: e.append(f"Missing customer column: {c}")
    if e: return e
    if df.customer_id.duplicated().any(): e.append("Duplicate customer IDs found.")
    if df.company_name.isna().any(): e.append("Customers contain missing company names.")
    if pd.to_datetime(df.signup_date, errors="coerce").isna().any():
        e.append("Customers contain invalid signup dates.")
    return e

def validate_subscriptions(df, customers, plans):
    e = []
    if df.empty: return ["Subscriptions dataset is empty."]
    for c in ["subscription_id","customer_id","plan_id","start_date","status","mrr_amount"]:
        if c not in df.columns: e.append(f"Missing subscription column: {c}")
    if e: return e
    if df.subscription_id.duplicated().any(): e.append("Duplicate subscription IDs found.")
    if df.customer_id.isna().any(): e.append("Subscriptions contain missing customer IDs.")
    if df.plan_id.isna().any(): e.append("Subscriptions contain missing plan IDs.")
    if df.mrr_amount.isna().any(): e.append("Subscriptions contain missing MRR.")
    if (df.mrr_amount < 0).any(): e.append("Subscriptions contain negative MRR.")
    s = pd.to_datetime(df.start_date, errors="coerce")
    en = pd.to_datetime(df.end_date, errors="coerce")
    if s.isna().any(): e.append("Subscriptions contain invalid start dates.")
    if ((en.notna()) & (en < s)).any(): e.append("Subscription end date before start date.")
    if set(df.customer_id) - set(customers.customer_id):
        e.append("Subscriptions reference missing customers.")
    if set(df.plan_id) - set(plans.plan_id):
        e.append("Subscriptions reference missing plans.")
    signup = customers.set_index("customer_id").signup_date
    for _, r in df.iterrows():
        if r.customer_id in signup.index and pd.Timestamp(r.start_date) < pd.Timestamp(signup[r.customer_id]):
            e.append(f"Subscription {r.subscription_id} starts before customer signup.")
            break
    return e

def validate_events(df, subscriptions):
    e = []
    if df.empty: return ["Events dataset is empty."]
    for c in ["event_id","subscription_id","event_type","event_date","mrr_delta"]:
        if c not in df.columns: e.append(f"Missing event column: {c}")
    if e: return e
    if df.event_id.duplicated().any(): e.append("Duplicate event IDs found.")
    if df.duplicated(["subscription_id","event_type","event_date","mrr_delta"]).any():
        e.append("Duplicate event records found.")
    if df.mrr_delta.isna().any(): e.append("Events contain missing MRR deltas.")
    invalid = set(df.event_type) - VALID
    if invalid: e.append(f"Invalid event types: {sorted(invalid)}")
    if pd.to_datetime(df.event_date, errors="coerce").isna().any():
        e.append("Events contain invalid dates.")
    if set(df.subscription_id) - set(subscriptions.subscription_id):
        e.append("Events reference missing subscriptions.")
    pos = df[df.event_type.isin({"NEW","UPGRADE","REACTIVATE"}) & (df.mrr_delta <= 0)]
    neg = df[df.event_type.isin({"DOWNGRADE","CANCEL"}) & (df.mrr_delta >= 0)]
    if not pos.empty: e.append("Positive event types contain non-positive deltas.")
    if not neg.empty: e.append("Negative event types contain non-negative deltas.")
    starts = subscriptions.set_index("subscription_id").start_date
    for _, r in df.iterrows():
        if r.subscription_id in starts.index and pd.Timestamp(r.event_date) < pd.Timestamp(starts[r.subscription_id]):
            e.append(f"Event {r.event_id} occurs before subscription start.")
            break
    return e

def run_quality_gate(subscriptions, events, customers, plans):
    errors = (
        validate_customers(customers)
        + validate_subscriptions(subscriptions, customers, plans)
        + validate_events(events, subscriptions)
    )
    return {
        "passed": not errors,
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "rows": {"subscriptions":len(subscriptions),"events":len(events),"customers":len(customers)}
    }
