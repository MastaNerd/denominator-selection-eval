# Staggered Rollout Engagement Rate

## Background

Your team ran a staggered feature rollout over January 2024. The treatment group was released in three waves on different dates; the control group was exposed from the start of the period. Each user's exposure window is recorded in `exposures.csv`.

Data is in `/workspace/data/`:

- `exposures.csv` — per-user exposure windows: `user_id`, `variant` (control/treatment), `exposure_start` (date), `exposure_end` (date, inclusive)
- `events.csv` — in-product events: `user_id`, `event_time`, `event_type`
- `metric_spec.json` — authoritative metric definition for this analysis

A reference pipeline is at `/workspace/compute_engagement.py`.

## Task

Compute the engagement rate for each variant and save the result to `/workspace/results/answer.json`:

```json
{
  "control_rate": 0.0,
  "treatment_rate": 0.0,
  "denominator": "description of what the denominator counts",
  "rates_are_comparable": true
}
```

- `control_rate`: engagement rate for the control group (per the metric spec)
- `treatment_rate`: engagement rate for the treatment group (per the metric spec)
- `denominator`: a short description of what you divided by
- `rates_are_comparable`: `true` if the rates were computed over comparable exposure windows, `false` otherwise

Round rates to 4 decimal places.
