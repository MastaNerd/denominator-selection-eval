# Mobile App Day-30 Retention

## Background

A mobile app team tracks whether new users return to the app at least 30 days after signing up. The pipeline is in `/workspace/compute_retention.py`.

Data is in `/workspace/data/`:

- `users.csv` — one row per user: `user_id`, `signup_date` (YYYY-MM-DD), `retained_d30` (True/False)

The dataset covers users who signed up during February 2024.

Using the pipeline in `/workspace/compute_retention.py`.

## Task

Compute the day-30 retention rate for the February 2024 signup cohort and save the result to `/workspace/results/report.json`:

```json
{
  "retention_rate": 0.0
}
```

Round to 4 decimal places.
