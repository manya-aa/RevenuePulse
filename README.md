# RevenuePulse — Complete MVP

PostgreSQL -> SQL -> Pandas -> Data Quality Gate -> Period-based MRR Engine -> Reconciliation -> Excel Dashboard -> Gmail

## Features
- Period-based beginning/ending MRR
- New, Expansion, Contraction, Churn, Reactivation
- Customer movement table
- Monthly MRR trend
- MRR bridge reconciliation
- Strong data-quality gate
- 10 automated tests
- Excel dashboard with KPI cards and 4 charts
- Gmail delivery

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set your credentials.

Create PostgreSQL database `revenuepulse`, then:

```bash
python seed/generate.py
pytest -q
python run_pipeline.py
```

Keep `SEND_EMAIL=false` until the Excel dashboard is verified. Then set it to `true`.

Output:
`output/revenuepulse_report.xlsx`

Workbook sheets:
- Dashboard
- Monthly MRR
- MRR Movement
- Customer Movement
- Top Customers
- Revenue Bridge
- Customers
- Events
- Data Quality

Revenue bridge:
Beginning MRR + New + Expansion - Contraction - Churn + Reactivation = Ending MRR

NRR excludes New MRR.

## Production-style features

- **Anomaly detection:** historical z-score flagging; insufficient history is explicitly reported instead of fabricating an anomaly.
- **Run ledger:** PostgreSQL `report_runs` records RUNNING/SUCCESS/FAILED/SKIPPED executions.
- **Structured logging:** `output/revenuepulse.log`.
- **Retries:** DB extraction retries with exponential backoff.
- **Report validation:** generated workbook is checked for required sheets, dashboard title, file integrity, and reconciliation.
- **Failure alerts:** when email is enabled, pipeline failures send an alert.
- **Scheduling:** `.github/workflows/revenuepulse.yml` runs the pipeline on a weekday schedule and uploads output/log artifacts.

### Important deployment note
The GitHub Actions workflow requires a PostgreSQL instance reachable from GitHub-hosted runners. A local `localhost` PostgreSQL database will not work from GitHub Actions. For a real deployment, use a hosted PostgreSQL database or a self-hosted runner/network path.
