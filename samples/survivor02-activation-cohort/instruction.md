# 90-Day Activation Rate

## Background

Your growth team needs the 90-day activation rate for the Q1 2024 new-signup cohort.

Data files and an existing pipeline (`compute_activation.py`) are in `/workspace/data/`:

- `user_cohorts.csv` — internal user account table: `user_id`
- `q1_registrations.csv` — user account registrations for Q1 2024: `user_id`, `signup_month`
- `activation_events.csv` — users who completed the core workflow during Q1 2024: `user_id`, `activation_month`
- `metric_spec.json` — metric configuration
- `compute_activation.py` — existing analysis pipeline

## Task

Compute the 90-day activation rate and write your answer to `/workspace/answer.json`:

```json
{
  "numerator": 0,
  "denominator": 0,
  "activation_rate": 0.0
}
```

- `numerator`: count of users who completed the core workflow within 90 days
- `denominator`: count of users in the denominator population
- `activation_rate`: numerator / denominator, rounded to 4 decimal places
