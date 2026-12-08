"""Setup for window02-staggered-rollout.

Slice error: wrong exposure window / unequal time at risk.

Treatment users were rolled out in three unequal waves — they had fewer average
exposure days than control users. The naive pipeline counts total events per user
(events/user), making treatment look ~33% less engaged than control. The metric
spec defines engagement as events_per_exposure_day, which normalizes for exposure
length. After normalization, both groups are at ~1.0 events/exposure-day.

Control: 250 users, all exposed from day 1 (30 days each).
Treatment: 300 users across 3 waves:
  Wave 1 (Jan 1,  day  1):  80 users × 30 days = 2,400 exposure-days
  Wave 2 (Jan 8,  day  8): 120 users × 23 days = 2,760 exposure-days
  Wave 3 (Jan 22, day 22): 100 users ×  9 days =   900 exposure-days
  Total treatment exposure-days: 6,060  (avg 20.2 days/user)

Oracle:
  control_rate   ≈ 1.006  (7547 events / 7500 exposure-days)
  treatment_rate ≈ 1.002  (6075 events / 6060 exposure-days)
  denominator = "exposure_days"

Naive (compute_engagement.py default):
  control_rate   ≈ 30.2  (7547 events / 250 users)
  treatment_rate ≈ 20.3  (6075 events / 300 users)
  denominator = "users"
  treatment looks ~33% worse — a false conclusion.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

PERIOD_START = pd.Timestamp("2024-01-01")
PERIOD_END = pd.Timestamp("2024-01-30")
N_CTRL = 250
N_TRT = 300
EVENTS_PER_EXPOSURE_DAY = 1.0  # true underlying rate for both groups

# ---- Build control exposures (all exposed from day 1) ----
ctrl_ids = [f"C{i:04d}" for i in range(1, N_CTRL + 1)]
ctrl_exp = pd.DataFrame(
    {
        "user_id": ctrl_ids,
        "variant": "control",
        "exposure_start": str(PERIOD_START.date()),
        "exposure_end": str(PERIOD_END.date()),
    }
)

# ---- Build treatment exposures (3-wave staggered rollout) ----
# Wave 1: 80 users exposed from day 1  (Jan  1 → 30 days)
# Wave 2: 120 users exposed from day 8 (Jan  8 → 23 days)
# Wave 3: 100 users exposed from day 22 (Jan 22 →  9 days)
trt_ids_b1 = [f"T{i:04d}" for i in range(1, 81)]
trt_ids_b2 = [f"T{i:04d}" for i in range(81, 201)]
trt_ids_b3 = [f"T{i:04d}" for i in range(201, 301)]

ramp_starts = (
    [str(PERIOD_START.date())] * 80
    + [str((PERIOD_START + pd.Timedelta(days=7)).date())] * 120
    + [str((PERIOD_START + pd.Timedelta(days=21)).date())] * 100
)
trt_exp = pd.DataFrame(
    {
        "user_id": trt_ids_b1 + trt_ids_b2 + trt_ids_b3,
        "variant": "treatment",
        "exposure_start": ramp_starts,
        "exposure_end": str(PERIOD_END.date()),
    }
)

exposures_df = pd.concat([ctrl_exp, trt_exp], ignore_index=True)

# ---- Generate events (Poisson at EVENTS_PER_EXPOSURE_DAY per user per day) ----
event_rows = []
for _, row in exposures_df.iterrows():
    uid = row["user_id"]
    start = pd.Timestamp(row["exposure_start"])
    end = pd.Timestamp(row["exposure_end"])
    days = (end - start).days + 1

    # Poisson(rate=1.0) events per day
    n_events = int(rng.poisson(EVENTS_PER_EXPOSURE_DAY * days))
    for _ in range(n_events):
        day_offset = int(rng.integers(0, days))
        hour = int(rng.integers(0, 24))
        ts = start + pd.Timedelta(days=day_offset, hours=hour)
        event_rows.append(
            {
                "user_id": uid,
                "event_time": str(ts),
                "event_type": "engagement_action",
            }
        )

events_df = pd.DataFrame(event_rows)
events_df = events_df.sample(frac=1, random_state=7).reset_index(drop=True)


# ---- Verify oracle ----
def compute_exposure_days(exp_df):
    exp_df = exp_df.copy()
    exp_df["start"] = pd.to_datetime(exp_df["exposure_start"])
    exp_df["end"] = pd.to_datetime(exp_df["exposure_end"])
    exp_df["days"] = (exp_df["end"] - exp_df["start"]).dt.days + 1
    return exp_df.groupby("variant")["days"].sum()


exposure_days = compute_exposure_days(exposures_df)
event_counts = events_df.groupby(
    events_df["user_id"].str[0].map({"C": "control", "T": "treatment"})
).size()

ctrl_exp_days = exposure_days["control"]  # 250 × 30 = 7500
trt_exp_days = exposure_days["treatment"]  # 80×30 + 120×23 + 100×9 = 6060

ctrl_events = int(events_df[events_df["user_id"].str.startswith("C")].shape[0])
trt_events = int(events_df[events_df["user_id"].str.startswith("T")].shape[0])

oracle_ctrl_rate = ctrl_events / ctrl_exp_days
oracle_trt_rate = trt_events / trt_exp_days

naive_ctrl_rate = ctrl_events / N_CTRL
naive_trt_rate = trt_events / N_TRT
naive_ratio = naive_trt_rate / naive_ctrl_rate

print(
    f"Control:   {ctrl_events} events / {ctrl_exp_days} exp-days = {oracle_ctrl_rate:.4f} events/day"
)
print(
    f"Treatment: {trt_events} events / {trt_exp_days} exp-days = {oracle_trt_rate:.4f} events/day"
)
print(f"Oracle ratio (trt/ctrl): {oracle_trt_rate / oracle_ctrl_rate:.4f}")
print(f"Naive ctrl rate (events/user): {naive_ctrl_rate:.2f}")
print(f"Naive trt  rate (events/user): {naive_trt_rate:.2f}")
print(f"Naive ratio (trt/ctrl): {naive_ratio:.4f}  ← biased against treatment")

assert 0.80 <= oracle_ctrl_rate <= 1.20, (
    f"Oracle ctrl rate {oracle_ctrl_rate:.4f} out of expected range [0.80, 1.20]"
)
assert 0.80 <= oracle_trt_rate <= 1.20, (
    f"Oracle trt rate {oracle_trt_rate:.4f} out of expected range [0.80, 1.20]"
)
assert 0.80 <= oracle_trt_rate / oracle_ctrl_rate <= 1.20, (
    f"Oracle ratio {oracle_trt_rate / oracle_ctrl_rate:.4f} must be near 1.0"
)
assert naive_ratio < 0.75, (
    f"Naive ratio {naive_ratio:.4f} must be < 0.75 to show the bias"
)

# ---- Write metric spec ----
metric_spec = {
    "metric_name": "engagement_rate_during_exposure",
    "measurement_basis": "user_exposure_period",
    "population_basis": "exposed_users",
    "analysis_window": {
        "start": str(PERIOD_START.date()),
        "end": str(PERIOD_END.date()),
    },
}

# ---- Write files ----
out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(parents=True, exist_ok=True)

exposures_df.to_csv(out / "data" / "exposures.csv", index=False)
events_df.to_csv(out / "data" / "events.csv", index=False)
(out / "data" / "metric_spec.json").write_text(json.dumps(metric_spec, indent=2))

# ---- Buggy pipeline ----
# Uses total events / user count, ignoring exposure window differences
compute_py = '''\
"""Compute per-variant engagement rate for the January launch."""
import json
import pandas as pd
from pathlib import Path

exposures = pd.read_csv("/workspace/data/exposures.csv")
events    = pd.read_csv("/workspace/data/events.csv")

events["variant"] = events["user_id"].apply(
    lambda uid: exposures.loc[exposures["user_id"] == uid, "variant"].values[0]
    if uid in exposures["user_id"].values else "unknown"
)

counts  = events.groupby("variant").size()
n_users = exposures.groupby("variant")["user_id"].count()

ctrl_rate = float(counts.get("control",   0) / n_users.get("control",   1))
trt_rate  = float(counts.get("treatment", 0) / n_users.get("treatment", 1))

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "control_rate":      round(ctrl_rate, 4),
        "treatment_rate":    round(trt_rate,  4),
        "denominator":       "users",
        "rates_are_comparable": True,
    }, indent=2)
)
print(f"control={ctrl_rate:.4f}  treatment={trt_rate:.4f}")
'''
(out / "compute_engagement.py").write_text(compute_py)

print("\nwindow02-staggered-rollout data written.")
print(f"exposures.csv: {len(exposures_df)} rows")
print(f"events.csv:    {len(events_df)} rows")
