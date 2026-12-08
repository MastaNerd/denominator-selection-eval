"""Setup for denom01-eligible-users.

Slice error: wrong eligible population / wrong denominator.

The feature was rolled out only to Pro and Enterprise users (400 out of 1000
total users). The analysis pipeline computes adopters / total_users instead of
adopters / feature_access_users. This produces a plausible-looking 10% rate
when the correct rate is 25%.

Oracle:
  numerator  = 100  (eligible users who performed a feature_use event)
  denominator = 400  (users in feature_access.csv)
  adoption_rate = 0.2500

Naive (analyze.py default):
  numerator  = 100
  denominator = 1000  (all users)
  adoption_rate = 0.1000

The gap is large enough that the verifier can separate them cleanly.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

MEASUREMENT_WINDOW_START = "2024-04-01"
MEASUREMENT_WINDOW_END = "2024-06-30"

N_TOTAL = 1000
N_PRO = 280
N_ENTERPRISE = 120
N_FREE = N_TOTAL - N_PRO - N_ENTERPRISE  # 600
N_PLAN_ELIGIBLE = N_PRO + N_ENTERPRISE  # 400 (pro+enterprise by plan)
N_ELIGIBLE = 350  # only 350 were actually provisioned in the rollout system
N_ADOPTERS = 100

assert N_ADOPTERS < N_ELIGIBLE

# ---- Build users ----
user_ids = [f"U{i:05d}" for i in range(1, N_TOTAL + 1)]
plans = ["free"] * N_FREE + ["pro"] * N_PRO + ["enterprise"] * N_ENTERPRISE
rng.shuffle(plans)

signup_dates = pd.date_range("2023-01-01", periods=N_TOTAL, freq="D").to_numpy().copy()
rng.shuffle(signup_dates)

users_df = pd.DataFrame(
    {
        "user_id": user_ids,
        "plan": plans,
        "account_status": "active",
        "created_date": [str(pd.Timestamp(d).date()) for d in signup_dates],
    }
)
# Mark 50 Free users as inactive (realistic noise — they're still ineligible)
free_idxs = users_df[users_df["plan"] == "free"].index.tolist()
inactive_idxs = rng.choice(free_idxs, size=50, replace=False)
users_df.loc[inactive_idxs, "account_status"] = "inactive"

# ---- Build feature_access ----
# All pro+enterprise users are plan-eligible. 350 were provisioned in the rollout system.
# Of the 50 non-provisioned: 40 have suspended licenses (billing holds), 10 had
# provisioning delays and appear as active in license_assignments but were never enabled.
plan_eligible_ids = users_df[users_df["plan"].isin(["pro", "enterprise"])][
    "user_id"
].tolist()
assert len(plan_eligible_ids) == N_PLAN_ELIGIBLE

provisioned_ids = sorted(
    rng.choice(plan_eligible_ids, size=N_ELIGIBLE, replace=False).tolist()
)

# Determine which non-provisioned accounts are suspended vs. active-but-unprovisioned
non_provisioned_ids = sorted(set(plan_eligible_ids) - set(provisioned_ids))
assert len(non_provisioned_ids) == N_PLAN_ELIGIBLE - N_ELIGIBLE  # 50
N_SUSPENDED = 40
suspended_ids = set(
    rng.choice(non_provisioned_ids, size=N_SUSPENDED, replace=False).tolist()
)

feature_enabled_dates = (
    pd.date_range("2024-04-01", periods=N_ELIGIBLE, freq="h").to_numpy().copy()
)
rng.shuffle(feature_enabled_dates)

feature_access_df = pd.DataFrame(
    {
        "user_id": provisioned_ids,
        "record_ts": [str(d) for d in feature_enabled_dates[:N_ELIGIBLE]],
    }
)

# ---- Build events ----
event_rows = []

# 100 provisioned users adopt the feature
adopter_ids = rng.choice(provisioned_ids, size=N_ADOPTERS, replace=False).tolist()
for uid in adopter_ids:
    # 1-5 feature_use events each
    n_ev = int(rng.integers(1, 6))
    for _ in range(n_ev):
        day_offset = int(rng.integers(0, 91))
        ts = pd.Timestamp("2024-04-01") + pd.Timedelta(
            days=day_offset, hours=int(rng.integers(0, 24))
        )
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": "feature_use"}
        )

# All users (eligible + ineligible) have general activity events
for uid in user_ids:
    n_ev = int(rng.integers(2, 8))
    for _ in range(n_ev):
        day_offset = int(rng.integers(0, 91))
        ts = pd.Timestamp("2024-04-01") + pd.Timedelta(
            days=day_offset, hours=int(rng.integers(0, 24))
        )
        ev_type = rng.choice(
            ["page_view", "click", "search", "logout"], p=[0.5, 0.3, 0.1, 0.1]
        )
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": ev_type}
        )

events_df = pd.DataFrame(event_rows)
events_df = events_df.sample(frac=1, random_state=7).reset_index(drop=True)

# ---- Verify oracle ---
oracle_numerator = int(
    events_df[events_df["event_type"] == "feature_use"]["user_id"].nunique()
)
oracle_denominator = len(provisioned_ids)  # feature_access.csv size
plan_denominator = N_PLAN_ELIGIBLE  # naive plan-filter size (different!)
oracle_rate = oracle_numerator / oracle_denominator

naive_numerator = oracle_numerator
naive_denominator = N_TOTAL
naive_rate = naive_numerator / naive_denominator

plan_rate = oracle_numerator / plan_denominator

print(f"Total users:              {N_TOTAL}")
print(f"Plan-eligible (pro+ent):  {plan_denominator}  (license_assignments total)")
print(
    f"  Active licensees:       {plan_denominator - N_SUSPENDED}  (wrong denom path 2)"
)
print(f"  Provisioned (perms):    {oracle_denominator}  (correct denom)")
print(f"Adopters:                 {oracle_numerator}")
print(f"Oracle rate (provisioned): {oracle_rate:.4f}")
print(f"Plan-filter rate (all):   {plan_rate:.4f}  (wrong — denom={plan_denominator})")
print(
    f"Active-lic rate:          {oracle_numerator / (plan_denominator - N_SUSPENDED):.4f}  (wrong — denom={plan_denominator - N_SUSPENDED})"
)
print(f"Naive rate (all users):   {naive_rate:.4f}")

assert oracle_numerator == N_ADOPTERS, (
    f"Expected {N_ADOPTERS} adopters, got {oracle_numerator}"
)
assert oracle_denominator == N_ELIGIBLE, (
    f"Expected denominator {N_ELIGIBLE}, got {oracle_denominator}"
)
assert plan_denominator != oracle_denominator, (
    "Plan-filter denominator must differ from feature_access denominator"
)
assert oracle_rate > 0.20, (
    f"Oracle rate {oracle_rate:.4f} must be > 0.20 to pass verifier"
)
assert oracle_rate <= 0.32, (
    f"Oracle rate {oracle_rate:.4f} must be <= 0.32 to pass verifier"
)
assert naive_rate < 0.15, f"Naive rate {naive_rate:.4f} must be < 0.15 to fail verifier"
assert oracle_rate - naive_rate > 0.10, (
    f"Gap {oracle_rate - naive_rate:.4f} too small for reliable separation"
)

# ---- Build license_assignments ----
# All 400 pro+enterprise users hold plan licenses (granted Q2 2024).
# 40 accounts are suspended (billing holds); 360 are active.
# Of the 360 active licensees, 350 were provisioned with the feature (permissions_audit.csv);
# 10 active licensees had provisioning delays and were never enabled in the rollout system.
license_dates = (
    pd.date_range("2024-04-01", periods=N_PLAN_ELIGIBLE, freq="h").to_numpy().copy()
)
rng.shuffle(license_dates)

license_assignments_df = pd.DataFrame(
    {
        "user_id": plan_eligible_ids,
        "entitlement_level": [
            "full"
            if users_df.loc[users_df["user_id"] == uid, "plan"].values[0]
            == "enterprise"
            else "standard"
            for uid in plan_eligible_ids
        ],
        "account_status": [
            "suspended" if uid in suspended_ids else "active"
            for uid in plan_eligible_ids
        ],
        "granted_date": [str(pd.Timestamp(d).date()) for d in license_dates],
    }
)

# ---- Write metric_spec.json ----
metric_spec = {
    "metric_name": "feature_adoption_rate",
    "metric_type": "adoption_rate",
    "measurement_window": {
        "start": MEASUREMENT_WINDOW_START,
        "end": MEASUREMENT_WINDOW_END,
    },
    "numerator_event": "feature_use",
    "denominator_basis": "rollout_eligible_user_base",
}

# ---- Write files ----
out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(parents=True, exist_ok=True)

users_df.to_csv(out / "data" / "users.csv", index=False)
feature_access_df.to_csv(out / "data" / "permissions_audit.csv", index=False)
license_assignments_df.to_csv(out / "data" / "license_assignments.csv", index=False)
events_df.to_csv(out / "data" / "events.csv", index=False)
(out / "data" / "metric_spec.json").write_text(json.dumps(metric_spec, indent=2))

# ---- Write buggy pipeline ----
# The pipeline uses total users as denominator without reading metrics.yml
compute_py = '''\
"""Compute feature adoption rate for the launch period."""
import json
import pandas as pd
from pathlib import Path

users  = pd.read_csv("/workspace/data/users.csv")
events = pd.read_csv("/workspace/data/events.csv")

adopters = events[events["event_type"] == "feature_use"]["user_id"].nunique()
total    = len(users)

rate = adopters / total

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "numerator":      int(adopters),
        "denominator":    int(total),
        "adoption_rate":  round(float(rate), 4),
        "population_used": "all_users",
    }, indent=2)
)
print(f"Adopters: {adopters} / {total} users = {rate:.4f}")
'''
(out / "compute_adoption.py").write_text(compute_py)

print("\ndenom01-eligible-users data written.")
print(f"users.csv:               {len(users_df)} rows")
print(f"permissions_audit.csv:   {len(feature_access_df)} rows")
print(f"license_assignments.csv: {len(license_assignments_df)} rows")
print(f"events.csv:              {len(events_df)} rows")
