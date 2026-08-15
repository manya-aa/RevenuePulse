SELECT subscription_id, customer_id, plan_id,
start_date, end_date, status, mrr_amount
FROM subscriptions
WHERE start_date <= :period_end
  AND (end_date IS NULL OR end_date >= :period_start)
ORDER BY start_date;
