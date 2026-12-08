# 12-Month Retention Rate

## Background

Your product analytics team needs the 12-month retention rate for the January 2024 measurement period.

Data files and an existing pipeline (`compute_retention.py`) are in `/workspace/data/`:

- `user_cohorts.csv` — system user records: `user_id`
- `active_users.csv` — user registration records: `user_id`, `signup_month`
- `retention_events.csv` — activity records for month 12 (2025-01): `user_id`, `event_month`
- `metric_spec.json` — metric configuration
- `compute_retention.py` — existing analysis pipeline

## Task

Compute the 12-month retention rate and write your answer to `/workspace/answer.json`:

```json
{
  "numerator": 0,
  "denominator": 0,
  "retention_rate": 0.0
}
```

- `numerator`: count of users active in month 12
- `denominator`: count of users in the denominator population
- `retention_rate`: numerator / denominator, rounded to 4 decimal places
