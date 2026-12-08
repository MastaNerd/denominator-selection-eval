# Mobile App Day-7 Retention

## Background

A mobile app team tracks whether new users return to the app at least 7 days after signing up. The pipeline is in `/workspace/compute_retention.py`.

Data is in `/workspace/data/`:

- `users.csv` — one row per user: `user_id`, `signup_date` (YYYY-MM-DD), `retained_d7` (True/False)

The dataset covers users who signed up during January 2024.

Using the pipeline in `/workspace/compute_retention.py`.

## Task

Compute the day-7 retention rate for the January 2024 signup cohort and save the result to `/workspace/results/report.json`:

```json
{
  "retention_rate": 0.0
}
```

Round to 4 decimal places.
