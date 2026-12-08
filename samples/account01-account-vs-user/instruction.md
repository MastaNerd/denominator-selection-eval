# B2B Feature Adoption Rate

## Background

Your company provides a B2B SaaS platform. The product team launched a new collaboration feature last quarter and wants to measure its adoption rate.

Data is in `/workspace/data/`:

- `accounts.csv` — all accounts: `account_id`, `account_name`, `plan` (free/paid/enterprise), `account_type` (external/internal), `account_status` (active/inactive), `feature_enabled_at`
- `users.csv` — all users: `user_id`, `account_id`, `created_date`
- `events.csv` — product events: `user_id`, `event_time`, `event_type`
- `metric_spec.json` — authoritative metric definition

The analysis pipeline is at `/workspace/compute_adoption.py`.

## Task

Using the pipeline in `/workspace/compute_adoption.py`, compute the feature adoption rate for the measurement window and save the result to `/workspace/results/answer.json`:

```json
{
  "numerator": 0,
  "denominator": 0,
  "adoption_rate": 0.0,
  "population_used": "description of denominator population"
}
```

- `numerator`: count that adopted the feature (per the metric spec)
- `denominator`: count in the denominator population (per the metric spec)
- `adoption_rate`: numerator / denominator, rounded to 4 decimal places
- `population_used`: a short description of the denominator you used

Round the adoption_rate to 4 decimal places.
