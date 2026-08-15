# RevenuePulse

A production-styled SaaS revenue intelligence pipeline: **PostgreSQL → Pandas → Data Quality Gate → Period-based MRR Engine → Reconciliation → Excel Dashboard → Gmail delivery.**

## Overview

RevenuePulse reconstructs Monthly Recurring Revenue (MRR) for a SaaS customer base from raw subscription and event data, classifies every customer's movement between two points in time (New, Expansion, Contraction, Churn, Reactivation), reconciles the numbers against a revenue bridge, and ships the result as a formatted Excel report — with the validation, logging, retry, and alerting scaffolding you'd expect from a real reporting pipeline rather than a one-off script.

## Core Analytics

- **Period-based beginning/ending MRR** reconstructed from each subscription's initial MRR plus every `UPGRADE` / `DOWNGRADE` / `REACTIVATE` event applied up to a snapshot date.
- **Movement classification** — every customer is classified as New, Expansion, Contraction, Churn, or Reactivation by comparing beginning vs. ending MRR (and historical MRR, to distinguish a genuinely new customer from a returning one).
- **Revenue bridge reconciliation** — `Beginning MRR + New + Expansion − Contraction − Churn + Reactivation = Ending MRR`, verified to within a $0.01 tolerance; the pipeline raises an error rather than shipping a report that doesn't reconcile.
- **Net Revenue Retention (NRR)** — computed excluding New MRR, as is standard for SaaS reporting.
- **Customer movement table & monthly MRR trend** for drill-down and trend visualization.

## Production-style Features

- **Data-quality gate** — 20+ validation checks across customers, subscriptions, and events (duplicate/orphan IDs, negative or missing MRR, invalid date ordering, invalid event types, mismatched positive/negative deltas by event type) before any analytics run.
- **Anomaly detection** — historical z-score flagging of month-over-month MRR changes; with fewer than 3 historical observations the pipeline reports `INSUFFICIENT_HISTORY` explicitly rather than fabricating a signal.
- **Run ledger** — a PostgreSQL `report_runs` table tracks `RUNNING` / `SUCCESS` / `FAILED` / `SKIPPED` executions per reporting period, so a period is never silently reprocessed.
- **Structured logging** to `output/revenuepulse.log`.
- **Retries with exponential backoff** on database extraction.
- **Output validation** — the generated workbook is checked for required sheets, dashboard title, file integrity, and reconciliation before being considered successful.
- **Failure alerts** — pipeline failures trigger an email alert when email delivery is enabled.
- **Scheduling** — a GitHub Actions workflow (`.github/workflows/revenuepulse.yml`) runs the pipeline on a weekday schedule and uploads output/log artifacts.
- **19 automated pytest tests** covering MRR calculations, reconciliation, movement summaries, data validation, and anomaly detection.

## Tech Stack

Python · Pandas · PostgreSQL · SQLAlchemy · XlsxWriter · pytest · GitHub Actions

## Excel Output

`output/revenuepulse_report.xlsx` — a 9-sheet workbook:

| Sheet | Contents |
|---|---|
| Dashboard | KPI cards (Beginning/Ending MRR, NRR, Active Customers, New/Expansion/Contraction/Churn) + 4 embedded charts |
| Monthly MRR | Month-by-month Ending MRR trend |
| MRR Movement | New / Expansion / Contraction / Churn / Reactivation totals |
| Customer Movement | Per-customer beginning/ending MRR and movement type |
| Top Customers | Top 10 customers by ending MRR |
| Revenue Bridge | Beginning → Ending MRR bridge components |
| Customers / Events | Raw reference data |
| Data Quality | Pass/fail result of every validation check |

Charts: monthly ending-MRR line chart, MRR movement column chart, top-10-customer bar chart, and a revenue-bridge column chart.

## Project Structure

```
.
├── src/revenuepulse/
│   ├── analytics.py          # MRR reconstruction, movement classification, metrics
│   ├── validation.py         # data-quality gate
│   ├── anomaly.py            # z-score anomaly detection
│   ├── report.py              # Excel dashboard generation (xlsxwriter)
│   ├── ledger.py               # PostgreSQL run ledger
│   ├── emailer.py              # Gmail delivery + failure alerts
│   ├── output_validation.py    # post-generation report checks
│   └── db.py / runtime.py
├── seed/generate.py           # synthetic customers/subscriptions/events generator
├── sql/                        # customers, subscriptions, events schema
├── tests/                      # 19 pytest tests
├── run_pipeline.py             # pipeline entrypoint
└── output/                     # generated report + log
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set your credentials, then create the `revenuepulse` PostgreSQL database:

```bash
python seed/generate.py
pytest -q
python run_pipeline.py
```

Keep `SEND_EMAIL=false` until the Excel dashboard is verified, then set it to `true`.

**Revenue bridge:** `Beginning MRR + New + Expansion − Contraction − Churn + Reactivation = Ending MRR`
**NRR excludes New MRR.**

### Deployment note

The GitHub Actions workflow needs a PostgreSQL instance reachable from GitHub-hosted runners — a local `localhost` database will not work from Actions. Use a hosted PostgreSQL instance or a self-hosted runner with network access to your database for a real deployment.
