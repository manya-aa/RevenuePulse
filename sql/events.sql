SELECT event_id, subscription_id, event_type,
event_date, mrr_delta, previous_plan_id
FROM subscription_events
WHERE event_date >= :period_start
  AND event_date < :period_end
ORDER BY event_date, event_id;
