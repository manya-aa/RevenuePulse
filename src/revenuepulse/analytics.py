import pandas as pd


# ============================================================
# DATE HELPERS
# ============================================================

def month_start(x):
    return pd.Timestamp(x).to_period("M").to_timestamp()


def get_months(period_start, period_end):
    """
    Return month-start timestamps inside the reporting period.

    Example:
        2026-01-01 -> 2026-08-01

    Returns:
        Jan 1, Feb 1, ..., Jul 1
    """

    return pd.date_range(
        month_start(period_start),
        month_start(
            pd.Timestamp(period_end) - pd.Timedelta(days=1)
        ),
        freq="MS",
    )


# ============================================================
# CUSTOMER MRR AT AN EXACT DATE
# ============================================================

def customer_mrr_at_date(
    subscriptions,
    events,
    snapshot_date,
):
    """
    Calculate each customer's MRR at an exact point in time.

    Data model:

        subscriptions.mrr_amount
            = initial subscription MRR

        subscription_events.mrr_delta
            = subsequent MRR changes

    Therefore:

        MRR at date
        = initial MRR
          + all applicable MRR deltas
    """

    snapshot_date = pd.Timestamp(snapshot_date)

    subscriptions = subscriptions.copy()
    events = events.copy()

    subscriptions["start_date"] = pd.to_datetime(
        subscriptions["start_date"]
    )

    subscriptions["end_date"] = pd.to_datetime(
        subscriptions["end_date"]
    )

    events["event_date"] = pd.to_datetime(
        events["event_date"]
    )

    # --------------------------------------------------------
    # Subscriptions active at the snapshot
    # --------------------------------------------------------

    active = subscriptions[
        (subscriptions["start_date"] <= snapshot_date)
        &
        (
            subscriptions["end_date"].isna()
            |
            (subscriptions["end_date"] > snapshot_date)
        )
    ]

    if active.empty:
        return pd.Series(
            dtype=float,
            name="mrr",
        )

    rows = []

    for _, subscription in active.iterrows():

        subscription_id = subscription["subscription_id"]
        customer_id = subscription["customer_id"]

        # Initial MRR
        mrr = float(subscription["mrr_amount"])

        # Apply all MRR-changing events up to snapshot
        changes = events[
            (events["subscription_id"] == subscription_id)
            &
            (events["event_date"] <= snapshot_date)
            &
            (
                events["event_type"].isin(
                    [
                        "UPGRADE",
                        "DOWNGRADE",
                        "REACTIVATE",
                    ]
                )
            )
        ]

        mrr += float(changes["mrr_delta"].sum())

        rows.append(
            [
                customer_id,
                mrr,
            ]
        )

    result = pd.DataFrame(
        rows,
        columns=[
            "customer_id",
            "mrr",
        ],
    )

    return (
        result
        .groupby("customer_id")
        .mrr
        .sum()
    )


# ============================================================
# PERIOD CUSTOMER MRR
# ============================================================

def customer_monthly_mrr(
    subscriptions,
    events,
    period_start,
    period_end,
):
    """
    Reconstruct customer MRR for every month in the
    reporting period.

    Historical MRR is calculated from:

        initial subscription MRR
        + UPGRADE
        + DOWNGRADE
        + REACTIVATE

    Cancelled subscriptions are excluded once their
    end_date is reached.
    """

    months = get_months(
        period_start,
        period_end,
    )

    if len(months) == 0:
        return pd.DataFrame(
            columns=[
                "month",
                "customer_id",
                "mrr",
            ]
        )

    rows = []

    for month in months:

        customer_mrr = customer_mrr_at_date(
            subscriptions,
            events,
            month,
        )

        if customer_mrr.empty:
            continue

        for customer_id, mrr in customer_mrr.items():

            rows.append(
                [
                    month,
                    customer_id,
                    float(mrr),
                ]
            )

    if not rows:
        return pd.DataFrame(
            columns=[
                "month",
                "customer_id",
                "mrr",
            ]
        )

    return pd.DataFrame(
        rows,
        columns=[
            "month",
            "customer_id",
            "mrr",
        ],
    )


# ============================================================
# MONTHLY MRR TREND
# ============================================================

def monthly_mrr_trend(monthly):

    return (
        monthly
        .groupby(
            "month",
            as_index=False,
        )
        .mrr
        .sum()
        .rename(
            columns={
                "mrr": "Ending MRR"
            }
        )
    )


# ============================================================
# CUSTOMER MOVEMENT
# ============================================================

def period_customer_movement(
    subscriptions,
    customers,
    events,
    period_start,
    period_end,
):
    """
    Compare customer MRR at the exact beginning and end
    of the reporting period.

    Beginning:
        period_start

    Ending:
        period_end

    Example:

        2026-01-01 -> 2026-08-01

    means:

        beginning snapshot = Jan 1
        ending snapshot    = Aug 1
    """

    start = pd.Timestamp(period_start)
    end = pd.Timestamp(period_end)

    # --------------------------------------------------------
    # Beginning MRR
    # --------------------------------------------------------

    beginning = (
        customer_mrr_at_date(
            subscriptions,
            events,
            start,
        )
        .rename("beginning_mrr")
    )

    # --------------------------------------------------------
    # Ending MRR
    # --------------------------------------------------------

    ending = (
        customer_mrr_at_date(
            subscriptions,
            events,
            end,
        )
        .rename("ending_mrr")
    )

    # --------------------------------------------------------
    # All customers
    # --------------------------------------------------------

    ids = sorted(
        set(customers["customer_id"])
        |
        set(beginning.index)
        |
        set(ending.index)
    )

    r = pd.DataFrame(
        {
            "customer_id": ids
        }
    )

    r = (
        r
        .merge(
            beginning,
            on="customer_id",
            how="left",
        )
        .merge(
            ending,
            on="customer_id",
            how="left",
        )
        .fillna(0)
    )

    # --------------------------------------------------------
    # Historical MRR
    #
    # Used to distinguish a genuinely new customer from
    # a customer that existed before the reporting period.
    # --------------------------------------------------------

    historical = (
        subscriptions[
            pd.to_datetime(
                subscriptions["start_date"]
            ) < start
        ]
        .groupby("customer_id")
        .mrr_amount
        .sum()
        .rename("historical_mrr")
    )

    r = (
        r
        .merge(
            historical,
            on="customer_id",
            how="left",
        )
        .fillna(
            {
                "historical_mrr": 0
            }
        )
    )

    # --------------------------------------------------------
    # Event types by customer
    # --------------------------------------------------------

    subscription_map = subscriptions[
        [
            "subscription_id",
            "customer_id",
        ]
    ]

    event_customer = events.merge(
        subscription_map,
        on="subscription_id",
        how="left",
    )

    event_types = (
        event_customer
        .groupby("customer_id")
        .event_type
        .agg(lambda s: set(s))
        .rename("event_types")
    )

    r = r.merge(
        event_types,
        on="customer_id",
        how="left",
    )

    r["event_types"] = r["event_types"].apply(
        lambda x:
        x if isinstance(x, set)
        else set()
    )

    # --------------------------------------------------------
    # Movement classification
    # --------------------------------------------------------

    def classify(row):

        beginning_mrr = float(
            row["beginning_mrr"]
        )

        ending_mrr = float(
            row["ending_mrr"]
        )

        historical_mrr = float(
            row["historical_mrr"]
        )

        event_types = row["event_types"]

        # ----------------------------------------------------
        # Zero -> positive
        # ----------------------------------------------------

        if beginning_mrr == 0 and ending_mrr > 0:

            if (
                historical_mrr > 0
                and "REACTIVATE" in event_types
            ):
                return "Reactivation"

            return "New"

        # ----------------------------------------------------
        # Positive -> zero
        # ----------------------------------------------------

        if beginning_mrr > 0 and ending_mrr == 0:
            return "Churn"

        # ----------------------------------------------------
        # Existing customer grows
        # ----------------------------------------------------

        if (
            beginning_mrr > 0
            and ending_mrr > beginning_mrr
        ):
            return "Expansion"

        # ----------------------------------------------------
        # Existing customer shrinks
        # ----------------------------------------------------

        if (
            beginning_mrr > 0
            and ending_mrr < beginning_mrr
        ):
            return "Contraction"

        return "No Change"

    r["movement_type"] = r.apply(
        classify,
        axis=1,
    )

    r["mrr_change"] = (
        r["ending_mrr"]
        - r["beginning_mrr"]
    )

    # --------------------------------------------------------
    # Customer metadata
    # --------------------------------------------------------

    r = r.merge(
        customers[
            [
                "customer_id",
                "company_name",
                "industry",
                "country",
            ]
        ],
        on="customer_id",
        how="left",
    )

    return (
        r[
            [
                "customer_id",
                "company_name",
                "industry",
                "country",
                "beginning_mrr",
                "ending_mrr",
                "mrr_change",
                "movement_type",
            ]
        ]
        .sort_values(
            "mrr_change",
            ascending=False,
        )
    )


# ============================================================
# PERIOD MRR METRICS
# ============================================================

def period_mrr_metrics(
    movement,
    tolerance=0.01,
):

    beginning_mrr = float(
        movement["beginning_mrr"].sum()
    )

    ending_mrr = float(
        movement["ending_mrr"].sum()
    )

    def total(movement_type):

        return float(
            movement.loc[
                movement["movement_type"]
                == movement_type,
                "mrr_change",
            ].sum()
        )

    new = total("New")

    expansion = total("Expansion")

    contraction = -total("Contraction")

    churn = -total("Churn")

    reactivation = total("Reactivation")

    # --------------------------------------------------------
    # Revenue bridge
    # --------------------------------------------------------

    bridge = (
        beginning_mrr
        + new
        + expansion
        - contraction
        - churn
        + reactivation
    )

    difference = (
        ending_mrr
        - bridge
    )

    # --------------------------------------------------------
    # Reconciliation MUST pass
    # --------------------------------------------------------

    if abs(difference) > tolerance:

        raise ValueError(
            "MRR reconciliation failed: "
            f"ending={ending_mrr:.2f}, "
            f"bridge={bridge:.2f}, "
            f"difference={difference:.2f}"
        )

    # --------------------------------------------------------
    # Net Revenue Retention
    #
    # NRR excludes NEW MRR.
    # --------------------------------------------------------

    if beginning_mrr == 0:

        nrr = None

    else:

        nrr = (
            (
                beginning_mrr
                + expansion
                - contraction
                - churn
                + reactivation
            )
            / beginning_mrr
            * 100
        )

    return {

        "Beginning MRR":
            beginning_mrr,

        "Ending MRR":
            ending_mrr,

        "New MRR":
            new,

        "Expansion MRR":
            expansion,

        "Contraction MRR":
            contraction,

        "Churned MRR":
            churn,

        "Reactivation MRR":
            reactivation,

        "Net MRR Movement":
            ending_mrr - beginning_mrr,

        "NRR %":
            nrr,

        "Reconciliation Difference":
            difference,

        "Active Customers":
            int(
                (
                    movement["ending_mrr"]
                    > 0
                ).sum()
            ),

        "Churned Customers":
            int(
                (
                    movement["movement_type"]
                    == "Churn"
                ).sum()
            ),
    }


# ============================================================
# MOVEMENT SUMMARY
# ============================================================

def movement_summary(movement):

    order = [
        "New",
        "Expansion",
        "Contraction",
        "Churn",
        "Reactivation",
    ]

    result = (
        movement[
            movement["movement_type"]
            .isin(order)
        ]
        .groupby(
            "movement_type",
            as_index=False,
        )
        .mrr_change
        .sum()
    )

    result["movement_type"] = pd.Categorical(
        result["movement_type"],
        categories=order,
        ordered=True,
    )

    return (
        result
        .sort_values("movement_type")
        .rename(
            columns={
                "mrr_change":
                    "MRR Movement"
            }
        )
    )