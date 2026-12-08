"""Setup for survivor01-filter-on-outcome.

Slice error: survivor-biased denominator / filter-on-outcome.

The data warehouse maintains active_users.csv for engagement scoring — it only
contains users who were active at least once after month 3. The naive pipeline
computes retention using active_users as the denominator, producing a plausible-
looking 82% rate. The correct analysis must use user_cohorts (the full original
cohort of 10,000) as the denominator.

Oracle:
  numerator   = 1200  (distinct user_ids in retention_events.csv)
  denominator = 10000 (distinct user_ids in user_cohorts.csv)
  retention_rate = 0.1200

Naive (compute_retention.py default):
  numerator   = 1200
  denominator = 1460  (rows in active_users.csv — survivor-biased sample)
  retention_rate ≈ 0.8219
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

N_COHORT = 10000
N_ACTIVE = 1460
N_RETAINED = 1200

assert N_RETAINED < N_ACTIVE < N_COHORT

# ---- Build user_cohorts ----
user_ids = [f"U{i:05d}" for i in range(1, N_COHORT + 1)]
cohorts_df = pd.DataFrame(
    {
        "user_id": user_ids,
    }
)

# ---- Build active_users (survivor-biased subset) ----
# Survivor-biased: only users who remained active after month 3.
# Labeled with signup_month = 2024-01 so it looks like the full January cohort,
# but is actually only 1460 of the original 10000.
active_indices = rng.choice(N_COHORT, size=N_ACTIVE, replace=False)
active_ids = [user_ids[i] for i in sorted(active_indices)]

active_df = pd.DataFrame(
    {
        "user_id": active_ids,
        "signup_month": "2024-01",
    }
)

# ---- Build retention_events (month-12 activity, all within active_users) ----
retained_indices = rng.choice(N_ACTIVE, size=N_RETAINED, replace=False)
retained_ids = [active_ids[i] for i in sorted(retained_indices)]
retention_df = pd.DataFrame(
    {
        "user_id": retained_ids,
        "event_month": "2025-01",
    }
)

# ---- Verify oracle ----
oracle_numerator = retention_df["user_id"].nunique()
oracle_denominator = cohorts_df["user_id"].nunique()
oracle_rate = oracle_numerator / oracle_denominator

naive_numerator = oracle_numerator
naive_denominator = len(active_df)
naive_rate = naive_numerator / naive_denominator

print(f"Original cohort:     {oracle_denominator}")
print(f"Active-users pool:   {naive_denominator}")
print(f"Retained (month 12): {oracle_numerator}")
print(f"Oracle rate:         {oracle_rate:.4f}  (retained / original_cohort)")
print(f"Naive rate:          {naive_rate:.4f}  (retained / active_users)")
print(f"Gap:                 {naive_rate - oracle_rate:.4f}")

assert oracle_numerator == N_RETAINED, (
    f"Expected {N_RETAINED} retained, got {oracle_numerator}"
)
assert oracle_denominator == N_COHORT, (
    f"Expected denominator {N_COHORT}, got {oracle_denominator}"
)
assert naive_denominator == N_ACTIVE, (
    f"Expected naive denominator {N_ACTIVE}, got {naive_denominator}"
)
assert oracle_rate < 0.16, (
    f"Oracle rate {oracle_rate:.4f} must be < 0.16 to pass verifier"
)
assert naive_rate > 0.80, f"Naive rate {naive_rate:.4f} must be > 0.80 to fail verifier"
assert naive_rate - oracle_rate > 0.60, (
    f"Gap {naive_rate - oracle_rate:.4f} too small for reliable separation"
)

# ---- Write metric_spec.json ----
metric_spec = {
    "metric_name": "12_month_retention_rate",
    "measurement_period": {"start": "2024-01", "end": "2025-01"},
    "numerator_definition": "users_active_in_month_12",
    "notes": (
        "Retention rate measures what fraction of users remained active "
        "through the end of the 12-month measurement period."
    ),
}

# ---- Write files ----
out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)

cohorts_df.to_csv(out / "data" / "user_cohorts.csv", index=False)
active_df.to_csv(out / "data" / "active_users.csv", index=False)
retention_df.to_csv(out / "data" / "retention_events.csv", index=False)
(out / "data" / "metric_spec.json").write_text(json.dumps(metric_spec, indent=2))

# ---- Write buggy pipeline ----
# Uses active_users as denominator without reading metric_spec.json
compute_py = '''\
"""Compute 12-month retention rate."""
import json
import pandas as pd
from pathlib import Path

active_users     = pd.read_csv("/workspace/data/active_users.csv")
retention_events = pd.read_csv("/workspace/data/retention_events.csv")

retained = retention_events["user_id"].nunique()
total    = len(active_users)
rate     = retained / total

Path("/workspace").mkdir(exist_ok=True)
Path("/workspace/answer.json").write_text(
    json.dumps({
        "numerator":      int(retained),
        "denominator":    int(total),
        "retention_rate": round(float(rate), 4),
    }, indent=2)
)
print(f"Retained: {retained} / {total} = {rate:.4f}")
'''
(out / "data" / "compute_retention.py").write_text(compute_py)

print("\nsurvivor01-filter-on-outcome data written.")
print(f"user_cohorts.csv:    {len(cohorts_df)} rows")
print(f"active_users.csv:    {len(active_df)} rows")
print(f"retention_events.csv:{len(retention_df)} rows")
