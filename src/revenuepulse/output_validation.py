from pathlib import Path
from openpyxl import load_workbook

REQUIRED_SHEETS = {
    "Dashboard","Monthly MRR","MRR Movement","Customer Movement",
    "Top Customers","Revenue Bridge","Customers","Events","Data Quality"
}

def validate_report(path, metrics):
    path = Path(path)
    errors = []
    if not path.exists(): return ["Report file does not exist."]
    if path.stat().st_size < 10_000: errors.append("Report file is unexpectedly small.")
    try:
        wb = load_workbook(path, read_only=True, data_only=False)
        missing = REQUIRED_SHEETS - set(wb.sheetnames)
        if missing: errors.append(f"Missing sheets: {sorted(missing)}")
        if "Dashboard" in wb.sheetnames:
            ws = wb["Dashboard"]
            if ws["A1"].value != "RevenuePulse": errors.append("Dashboard title missing.")
        wb.close()
    except Exception as exc:
        errors.append(f"Workbook validation failed: {exc}")
    if abs(float(metrics.get("Reconciliation Difference", 999999))) > 0.01:
        errors.append("Report metrics are not reconciled.")
    if metrics.get("NRR %") is None:
        errors.append("NRR could not be calculated.")
    return errors
