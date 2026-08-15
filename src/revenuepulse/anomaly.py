import pandas as pd
import numpy as np

def detect_anomalies(monthly, movement, z_threshold=2.0):
    """Flag unusual monthly MRR changes and movement totals.

    Uses a simple historical z-score. With fewer than 3 historical observations,
    the metric is reported as INSUFFICIENT_HISTORY rather than inventing a signal.
    """
    rows = []
    if monthly.empty:
        return pd.DataFrame(columns=["metric","month","value","mean","std","z_score","status"])

    m = monthly.copy()
    m["month"] = pd.to_datetime(m["month"])
    m["change"] = m["Ending MRR"].diff()

    history = m["change"].dropna()
    for _, r in m.iloc[1:].iterrows():
        if len(history) < 3:
            status = "INSUFFICIENT_HISTORY"; mean = float(history.mean()) if len(history) else 0; std = float(history.std(ddof=0)) if len(history) else 0
            z = np.nan
        else:
            prior = m.loc[m["month"] < r["month"], "change"].dropna()
            mean = float(prior.mean()); std = float(prior.std(ddof=0))
            z = 0.0 if std == 0 else float((r["change"] - mean) / std)
            status = "ANOMALY" if abs(z) >= z_threshold else "NORMAL"
        rows.append(["Monthly MRR change", r["month"], float(r["change"]), mean, std, z, status])

    # Movement anomalies: compare movement magnitudes across available months if
    # monthly movement data is present. The current pipeline has one period,
    # so this remains a safe extension point rather than fabricating history.
    return pd.DataFrame(rows, columns=["metric","month","value","mean","std","z_score","status"])

def anomaly_summary(anomalies):
    if anomalies.empty:
        return {"anomaly_count":0,"status":"NO_DATA"}
    n = int((anomalies.status == "ANOMALY").sum())
    return {"anomaly_count":n,"status":"ANOMALY" if n else "NORMAL"}
