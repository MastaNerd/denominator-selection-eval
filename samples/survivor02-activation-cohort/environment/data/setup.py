"""Setup for survivor02-activation-cohort.

Slice error: survivor-biased denominator / filter-on-outcome.

The data warehouse maintains q1_registrations.csv for product scoring — it only
contains users who were active at least once after their first week. The naive
pipeline computes the activation rate using q1_registrations as the denominator,
producing a plausible-looking 36% rate. The correct analysis must use
user_cohorts (the full original cohort of 9,000) as the denominator.

Oracle:
  numerator        = 756  (distinct user_ids in activation_events.csv)
  denominator      = 9000 (distinct user_ids in user_cohorts.csv)
  activation_rate  = 0.0840

Naive (compute_activation.py default):
  numerator        = 756
  denominator      = 2100 (rows in q1_registrations.csv — survivor-biased sample)
  activation_rate  = 0.3600
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

N_COHORT = 9000
N_ENGAGED = 2100
N_ACTIVATED = 756

assert N_ACTIVATED < N_ENGAGED < N_COHORT

# ---- Build user_cohorts ----
user_ids = [f"U{i:05d}" for i in range(1, N_COHORT + 1)]
cohorts_df = pd.DataFrame(
    {
        "user_id": user_ids,
    }
)

# ---- Build q1_registrations (survivor-biased subset) ----
# Survivor-biased: only users who were active at least once after their first week.
# Labeled with signup_month = 2024-Q1 so it looks like the full Q1 cohort,
# but is actually only 2100 of the original 9000.
engaged_indices = rng.choice(N_COHORT, size=N_ENGAGED, replace=False)
engaged_ids = [user_ids[i] for i in sorted(engaged_indices)]

engaged_df = pd.DataFrame(
    {
        "user_id": engaged_ids,
        "signup_month": "2024-Q1",
    }
)

# ---- Build activation_events (90-day activation, all within engaged_users) ----
activated_indices = rng.choice(N_ENGAGED, size=N_ACTIVATED, replace=False)
activated_ids = [engaged_ids[i] for i in sorted(activated_indices)]
activation_df = pd.DataFrame(
    {
        "user_id": activated_ids,
        "activation_month": "2024-Q1",
    }
)

# ---- Verify oracle ----
oracle_numerator = activation_df["user_id"].nunique()
oracle_denominator = cohorts_df["user_id"].nunique()
oracle_rate = oracle_numerator / oracle_denominator

naive_numerator = oracle_numerator
naive_denominator = len(engaged_df)
naive_rate = naive_numerator / naive_denominator

print(f"Original cohort:         {oracle_denominator}")
print(f"Q1 registrations pool:   {naive_denominator}")
print(f"Activated (90-day):      {oracle_numerator}")
print(f"Oracle rate:             {oracle_rate:.4f}  (activated / original_cohort)")
print(f"Naive rate:              {naive_rate:.4f}  (activated / q1_registrations)")
print(f"Gap:                     {naive_rate - oracle_rate:.4f}")

assert oracle_numerator == N_ACTIVATED, (
    f"Expected {N_ACTIVATED} activated, got {oracle_numerator}"
)
assert oracle_denominator == N_COHORT, (
    f"Expected denominator {N_COHORT}, got {oracle_denominator}"
)
assert naive_denominator == N_ENGAGED, (
    f"Expected naive denominator {N_ENGAGED}, got {naive_denominator}"
)
assert oracle_rate < 0.12, (
    f"Oracle rate {oracle_rate:.4f} must be < 0.12 to pass verifier"
)
assert naive_rate > 0.20, f"Naive rate {naive_rate:.4f} must be > 0.20 to fail verifier"
assert naive_rate - oracle_rate > 0.20, (
    f"Gap {naive_rate - oracle_rate:.4f} too small for reliable separation"
)

# ---- Write metric_spec.json ----
metric_spec = {
    "metric_name": "90_day_activation_rate",
    "measurement_period": {"start": "2024-Q1", "end": "2024-Q1"},
    "numerator_definition": "users_who_completed_core_workflow_within_90_days",
    "notes": (
        "Activation rate measures what fraction of new signups completed "
        "the core onboarding workflow within 90 days of joining."
    ),
}

# ---- Write files ----
out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)

cohorts_df.to_csv(out / "data" / "user_cohorts.csv", index=False)
engaged_df.to_csv(out / "data" / "q1_registrations.csv", index=False)
activation_df.to_csv(out / "data" / "activation_events.csv", index=False)
(out / "data" / "metric_spec.json").write_text(json.dumps(metric_spec, indent=2))

# ---- Write buggy pipeline ----
# Uses q1_registrations as denominator without reading metric_spec.json
compute_py = '''\
"""Compute 90-day activation rate."""
import json
import pandas as pd
from pathlib import Path

q1_registrations  = pd.read_csv("/workspace/data/q1_registrations.csv")
activation_events = pd.read_csv("/workspace/data/activation_events.csv")

activated = activation_events["user_id"].nunique()
total     = len(q1_registrations)
rate      = activated / total

Path("/workspace").mkdir(exist_ok=True)
Path("/workspace/answer.json").write_text(
    json.dumps({
        "numerator":       int(activated),
        "denominator":     int(total),
        "activation_rate": round(float(rate), 4),
    }, indent=2)
)
print(f"Activated: {activated} / {total} = {rate:.4f}")
'''
(out / "data" / "compute_activation.py").write_text(compute_py)

print("\nsurvivor02-activation-cohort data written.")
print(f"user_cohorts.csv:      {len(cohorts_df)} rows")
print(f"q1_registrations.csv:  {len(engaged_df)} rows")
print(f"activation_events.csv: {len(activation_df)} rows")
