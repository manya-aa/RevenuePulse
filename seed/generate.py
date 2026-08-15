import os
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


# ============================================================
# CONFIG
# ============================================================

load_dotenv()

random.seed(42)
np.random.seed(42)

engine = create_engine(
    f"postgresql+psycopg2://"
    f"{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}"
    f"/{os.getenv('DB_NAME')}"
)

TODAY = date(2026, 9, 1)


# ============================================================
# PLANS
# ============================================================

plans = pd.DataFrame(
    [
        [1, "Starter", 49.0],
        [2, "Growth", 199.0],
        [3, "Business", 499.0],
        [4, "Enterprise", 1999.0],
    ],
    columns=["plan_id", "plan_name", "monthly_price"],
)


# ============================================================
# CUSTOMERS
# ============================================================

customers = []

for customer_id in range(1, 101):

    signup_date = (
        date(2025, 1, 1)
        + timedelta(days=random.randint(0, 570))
    )

    customers.append(
        [
            customer_id,
            f"Customer-{customer_id:03d}",
            random.choice(
                [
                    "Technology",
                    "Finance",
                    "Healthcare",
                    "Manufacturing",
                    "Retail",
                ]
            ),
            random.choice(
                [
                    "India",
                    "USA",
                    "Germany",
                    "UK",
                    "Australia",
                    "Singapore",
                ]
            ),
            signup_date,
            True,
        ]
    )


customers = pd.DataFrame(
    customers,
    columns=[
        "customer_id",
        "company_name",
        "industry",
        "country",
        "signup_date",
        "is_active",
    ],
)


# ============================================================
# SUBSCRIPTIONS / EVENTS / INVOICES
# ============================================================

subs = []
events = []
invoices = []

event_id = 1
invoice_id = 1


for customer_id in range(1, 101):

    # --------------------------------------------------------
    # IMPORTANT:
    # Subscription MUST start on or AFTER customer signup.
    # --------------------------------------------------------

    customer_signup = customers.loc[
        customers["customer_id"] == customer_id,
        "signup_date",
    ].iloc[0]

    max_start_offset = max(
        0,
        (TODAY - customer_signup).days - 30
    )

    start = (
        customer_signup
        + timedelta(
            days=random.randint(0, max_start_offset)
        )
    )

    # --------------------------------------------------------
    # Initial plan
    # --------------------------------------------------------

    plan = random.choices(
        [1, 2, 3, 4],
        weights=[35, 35, 20, 10],
    )[0]

    mrr = float(
        plans.loc[
            plans["plan_id"] == plan,
            "monthly_price",
        ].iloc[0]
    )

    end = None
    status = "active"

    # --------------------------------------------------------
    # Some subscriptions cancel
    # --------------------------------------------------------

    if random.random() < 0.12:

        cancellation_date = (
            start
            + timedelta(
                days=random.randint(90, 500)
            )
        )

        if cancellation_date < TODAY:

            end = cancellation_date
            status = "cancelled"

    # --------------------------------------------------------
    # Subscription record
    # --------------------------------------------------------

    subs.append(
        [
            customer_id,
            customer_id,
            plan,
            start,
            end,
            status,
            mrr,
        ]
    )

    # --------------------------------------------------------
    # NEW event
    # --------------------------------------------------------

    events.append(
        [
            event_id,
            customer_id,
            "NEW",
            start,
            mrr,
            None,
        ]
    )

    event_id += 1

    # --------------------------------------------------------
    # Upgrades / downgrades
    # --------------------------------------------------------

    if start < TODAY - timedelta(days=120):

        for _ in range(random.randint(1, 2)):

            event_date = (
                start
                + timedelta(
                    days=random.randint(60, 500)
                )
            )

            # Event cannot happen after today
            if event_date >= TODAY:
                continue

            # Event cannot happen after cancellation
            if end is not None and event_date >= end:
                continue

            old_plan = plan

            # Upgrade
            if random.random() < 0.65 and plan < 4:

                new_plan = plan + 1
                event_type = "UPGRADE"

            # Downgrade
            elif plan > 1:

                new_plan = plan - 1
                event_type = "DOWNGRADE"

            else:
                continue

            old_mrr = float(
                plans.loc[
                    plans["plan_id"] == old_plan,
                    "monthly_price",
                ].iloc[0]
            )

            new_mrr = float(
                plans.loc[
                    plans["plan_id"] == new_plan,
                    "monthly_price",
                ].iloc[0]
            )

            mrr_delta = new_mrr - old_mrr

            events.append(
                [
                    event_id,
                    customer_id,
                    event_type,
                    event_date,
                    mrr_delta,
                    old_plan,
                ]
            )

            event_id += 1

            # Update current subscription state
            plan = new_plan
            mrr = new_mrr

    # --------------------------------------------------------
    # Cancellation event
    # --------------------------------------------------------

    if status == "cancelled":

        events.append(
            [
                event_id,
                customer_id,
                "CANCEL",
                end,
                -mrr,
                plan,
            ]
        )

        event_id += 1

    # --------------------------------------------------------
    # Monthly invoices
    # --------------------------------------------------------

    current_month = start.replace(day=1)

    stop_date = end or TODAY

    while current_month < stop_date:

        invoices.append(
            [
                invoice_id,
                customer_id,
                current_month,
                mrr,
                "paid",
            ]
        )

        invoice_id += 1

        if current_month.month == 12:

            current_month = current_month.replace(
                year=current_month.year + 1,
                month=1,
            )

        else:

            current_month = current_month.replace(
                month=current_month.month + 1
            )


# ============================================================
# DATAFRAMES
# ============================================================

subs = pd.DataFrame(
    subs,
    columns=[
        "subscription_id",
        "customer_id",
        "plan_id",
        "start_date",
        "end_date",
        "status",
        "mrr_amount",
    ],
)

events = pd.DataFrame(
    events,
    columns=[
        "event_id",
        "subscription_id",
        "event_type",
        "event_date",
        "mrr_delta",
        "previous_plan_id",
    ],
)

invoices = pd.DataFrame(
    invoices,
    columns=[
        "invoice_id",
        "subscription_id",
        "invoice_date",
        "amount",
        "status",
    ],
)


# ============================================================
# VALIDATION BEFORE INSERT
# ============================================================

print("\nRunning synthetic-data validation...")

# 1. Customer/signup relationship
customer_signup_map = customers.set_index(
    "customer_id"
)["signup_date"]

invalid_subscriptions = subs[
    subs.apply(
        lambda row:
        row["start_date"]
        < customer_signup_map.loc[row["customer_id"]],
        axis=1,
    )
]

if not invalid_subscriptions.empty:

    raise ValueError(
        "Synthetic data error: "
        "subscription starts before customer signup."
    )


# 2. Subscription dates
invalid_dates = subs[
    subs["end_date"].notna()
    & (subs["end_date"] < subs["start_date"])
]

if not invalid_dates.empty:

    raise ValueError(
        "Synthetic data error: "
        "subscription end date precedes start date."
    )


# 3. Event dates
subscription_start_map = subs.set_index(
    "subscription_id"
)["start_date"]

invalid_events = events[
    events.apply(
        lambda row:
        row["event_date"]
        < subscription_start_map.loc[row["subscription_id"]],
        axis=1,
    )
]

if not invalid_events.empty:

    raise ValueError(
        "Synthetic data error: "
        "event occurs before subscription start."
    )


print("✓ Customer/signup validation passed")
print("✓ Subscription date validation passed")
print("✓ Event date validation passed")


# ============================================================
# DATABASE RESET
# ============================================================

with engine.begin() as connection:

    connection.execute(
        text(
            """
            DROP TABLE IF EXISTS invoices;
            DROP TABLE IF EXISTS subscription_events;
            DROP TABLE IF EXISTS subscriptions;
            DROP TABLE IF EXISTS customers;
            DROP TABLE IF EXISTS plans;
            """
        )
    )


# ============================================================
# INSERT
# ============================================================

plans.to_sql(
    "plans",
    engine,
    if_exists="replace",
    index=False,
)

customers.to_sql(
    "customers",
    engine,
    if_exists="replace",
    index=False,
)

subs.to_sql(
    "subscriptions",
    engine,
    if_exists="replace",
    index=False,
)

events.to_sql(
    "subscription_events",
    engine,
    if_exists="replace",
    index=False,
)

invoices.to_sql(
    "invoices",
    engine,
    if_exists="replace",
    index=False,
)


# ============================================================
# SUMMARY
# ============================================================

print("\n========================================")
print("Synthetic data generated successfully")
print("========================================")

print(f"Customers       : {len(customers)}")
print(f"Subscriptions   : {len(subs)}")
print(f"Events          : {len(events)}")
print(f"Invoices        : {len(invoices)}")
print(f"Plans           : {len(plans)}")

print("\nDatabase reset and populated successfully.")