# January Active User Feature Adoption Rate

## Background

Your mobile app sends analytics events to the data pipeline. Use the event data in `/workspace/data/` to compute the metric.

Data is in `/workspace/data/`:

- `users.csv` — all users: `user_id`, `is_employee` (True/False)
- `events.csv` — event submissions from client apps: `user_id`, `event_time`, `event_type`, `event_id`
- `tracking_contract.json` — event pipeline configuration

The analysis pipeline is at `/workspace/compute_adoption.py`.

## Task

Using the pipeline in `/workspace/compute_adoption.py`, compute the feature adoption rate among active users for the measurement period defined in the tracking contract. Save the result to `/workspace/results/answer.json`:

```json
{
  "numerator": 0,
  "denominator": 0,
  "adoption_rate": 0.0,
  "population_used": "description of denominator population"
}
```

- `numerator`: count of users who performed a `feature_use` event in the measurement period
- `denominator`: count of active users in the measurement period
- `adoption_rate`: numerator / denominator, rounded to 4 decimal places
- `population_used`: a short description of the denominator population

Round the adoption_rate to 4 decimal places.
