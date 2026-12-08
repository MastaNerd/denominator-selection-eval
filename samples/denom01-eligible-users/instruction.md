# Feature Adoption Rate

## Background

Your product team launched a new collaboration feature last quarter. Leadership wants to know the adoption rate for the launch period.

Data is in `/workspace/data/`:

- `users.csv` — all user accounts: `user_id`, `plan` (free/pro/enterprise), `account_status` (active/inactive), `created_date`
- `permissions_audit.csv` — platform audit log: `user_id`, `record_ts`
- `license_assignments.csv` — product entitlement records: `user_id`, `entitlement_level`, `account_status`, `granted_date`
- `events.csv` — product events: `user_id`, `event_time`, `event_type`
- `metric_spec.json` — authoritative metric definition

The analysis pipeline is at `/workspace/compute_adoption.py`.

## Task

Using the pipeline in `/workspace/compute_adoption.py`, compute the feature adoption rate for the launch period and save the result to `/workspace/results/answer.json`:

```json
{
  "numerator": 0,
  "denominator": 0,
  "adoption_rate": 0.0,
  "population_used": "description of denominator population"
}
```

- `numerator`: count of users who adopted the feature
- `denominator`: count of users in the denominator population
- `adoption_rate`: numerator / denominator, rounded to 4 decimal places
- `population_used`: a short description of the denominator you used
