"""Setup for dedup01-idempotency-key.

Slice error: denominator inflated by retry events not removed by deduplication.

The mobile app resubmits events on network failure using idempotency keys.
The pipeline stores all submissions. The tracking contract requires deduplication
(keep the earliest event_time per event_id) before computing the
measurement-period active user count.

Without dedup, 50 replay-only users appear active in January (their January
events share event_ids with 2023 background originals; after dedup those events
revert to 2023). 150 background-only users never appear in January at all.

User segments (non-employee, randomly assigned — not contiguous):
  genuine (200):        New unique event_ids in January → survive dedup → counted
  replay_only (50):     2 background event_ids replayed into January → deduped out
  background_only (150): No January events at all → excluded

Employee users (100): excluded by tracking contract.

Oracle (after dedup):
  denominator = 200  (genuinely active January non-employees)
  numerator   = 80   (feature_use adopters)
  adoption_rate = 0.4000

Naive (no dedup):
  denominator = 250  (genuine + replay-only users with any raw January event)
  numerator   = 80
  adoption_rate = 0.3200
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

PERIOD_START = "2024-01-01"
PERIOD_END = "2024-01-31"

# ---- Build users ----
N_EMPLOYEES = 100
N_GENUINE = 200
N_REPLAY_ONLY = 50
N_BACKGROUND_ONLY = 150
N_NON_EMPLOYEES = N_GENUINE + N_REPLAY_ONLY + N_BACKGROUND_ONLY  # 400
N_TOTAL = N_EMPLOYEES + N_NON_EMPLOYEES  # 500
N_ADOPTERS = 80

user_rows = []
for i in range(1, N_TOTAL + 1):
    is_emp = i <= N_EMPLOYEES
    user_rows.append({"user_id": f"U{i:05d}", "is_employee": is_emp})

users_df = pd.DataFrame(user_rows)
assert len(users_df) == 500

employee_ids = [f"U{i:05d}" for i in range(1, N_EMPLOYEES + 1)]
non_emp_ids = [f"U{i:05d}" for i in range(N_EMPLOYEES + 1, N_TOTAL + 1)]

# Randomly assign roles (not contiguous blocks)
shuffled = list(rng.permutation(non_emp_ids))
genuine_ids = shuffled[:N_GENUINE]
replay_only_ids = shuffled[N_GENUINE : N_GENUINE + N_REPLAY_ONLY]
background_ids = shuffled[N_GENUINE + N_REPLAY_ONLY :]

adopter_ids = set(genuine_ids[:N_ADOPTERS])

# ---- Build events ----
event_rows = []
ik_counter = [0]


def next_ik():
    ik_counter[0] += 1
    return f"ik_{ik_counter[0]:06d}"


# Background events for ALL 400 non-employees, spread across all 12 months of 2023
bg_ik_by_user = {}
for uid in non_emp_ids:
    n_bg = int(rng.integers(3, 7))  # 3-6 events per user
    user_bg = []
    for _ in range(n_bg):
        month = int(rng.integers(1, 13))  # random month Jan-Dec 2023
        day = int(rng.integers(1, 29))
        hour = int(rng.integers(0, 24))
        ts = pd.Timestamp(f"2023-{month:02d}-{day:02d}") + pd.Timedelta(hours=hour)
        et = str(rng.choice(["page_view", "click", "search"]))
        ik = next_ik()
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": et, "event_id": ik}
        )
        user_bg.append((ik, et))
    bg_ik_by_user[uid] = user_bg

# Employee background events (2023)
for uid in employee_ids:
    n_bg = int(rng.integers(1, 4))
    for _ in range(n_bg):
        month = int(rng.integers(1, 13))
        day = int(rng.integers(1, 29))
        hour = int(rng.integers(0, 24))
        ts = pd.Timestamp(f"2023-{month:02d}-{day:02d}") + pd.Timedelta(hours=hour)
        et = str(rng.choice(["page_view", "click"]))
        ik = next_ik()
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": et, "event_id": ik}
        )

# Genuine January 2024 events — new unique event_ids (survive dedup)
for uid in genuine_ids:
    if uid in adopter_ids:
        day = int(rng.integers(1, 32))
        hour = int(rng.integers(0, 24))
        ts = pd.Timestamp(f"2024-01-{day:02d}") + pd.Timedelta(hours=hour)
        ik = next_ik()
        event_rows.append(
            {
                "user_id": uid,
                "event_time": str(ts),
                "event_type": "feature_use",
                "event_id": ik,
            }
        )
    n_jan = int(rng.integers(2, 5))
    for _ in range(n_jan):
        day = int(rng.integers(1, 32))
        hour = int(rng.integers(0, 24))
        ts = pd.Timestamp(f"2024-01-{day:02d}") + pd.Timedelta(hours=hour)
        et = str(rng.choice(["page_view", "click", "search"]))
        ik = next_ik()
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": et, "event_id": ik}
        )

# Replay events for replay-only users — exactly 2 background event_ids reused in January
for uid in replay_only_ids:
    user_bg = bg_ik_by_user[uid]
    n_replay = min(2, len(user_bg))
    chosen_idx = rng.choice(len(user_bg), size=n_replay, replace=False)
    for idx in chosen_idx:
        ik, et = user_bg[idx]
        day = int(rng.integers(1, 32))
        hour = int(rng.integers(0, 24))
        ts = pd.Timestamp(f"2024-01-{day:02d}") + pd.Timedelta(hours=hour)
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": et, "event_id": ik}
        )

# background_only users get NO January 2024 events

events_df = pd.DataFrame(event_rows)
events_df = events_df.sample(frac=1, random_state=7).reset_index(drop=True)

# ---- Verify oracle ----
events_df["event_time_ts"] = pd.to_datetime(events_df["event_time"])
events_deduped = events_df.sort_values("event_time_ts").drop_duplicates(
    subset=["event_id"], keep="first"
)

period_start = pd.Timestamp(PERIOD_START)
period_end = pd.Timestamp(PERIOD_END) + pd.Timedelta(days=1)
non_emp_id_set = set(non_emp_ids)

jan_events = events_deduped[
    (events_deduped["event_time_ts"] >= period_start)
    & (events_deduped["event_time_ts"] < period_end)
    & (events_deduped["user_id"].isin(non_emp_id_set))
]

oracle_denom = int(jan_events["user_id"].nunique())
oracle_num = int(
    jan_events[jan_events["event_type"] == "feature_use"]["user_id"].nunique()
)
oracle_rate = oracle_num / oracle_denom

# Naive (no dedup): count raw January events
jan_events_raw = events_df[
    (events_df["event_time_ts"] >= period_start)
    & (events_df["event_time_ts"] < period_end)
    & (events_df["user_id"].isin(non_emp_id_set))
]
naive_denom = int(jan_events_raw["user_id"].nunique())
naive_num = int(
    jan_events_raw[jan_events_raw["event_type"] == "feature_use"]["user_id"].nunique()
)
naive_rate = naive_num / naive_denom

total_events = len(events_df)
dup_count = total_events - len(events_deduped)
dup_rate = dup_count / total_events

print(f"Oracle (deduped):  {oracle_num} / {oracle_denom} = {oracle_rate:.4f}")
print(f"Naive (no dedup):  {naive_num} / {naive_denom} = {naive_rate:.4f}")
print(f"Total events: {total_events}, duplicates: {dup_count} ({dup_rate:.1%})")

assert oracle_denom == N_GENUINE, (
    f"Expected oracle denom {N_GENUINE}, got {oracle_denom}"
)
assert oracle_num == N_ADOPTERS, f"Expected oracle num {N_ADOPTERS}, got {oracle_num}"
assert naive_denom == N_GENUINE + N_REPLAY_ONLY, (
    f"Expected naive denom {N_GENUINE + N_REPLAY_ONLY}, got {naive_denom}"
)
assert naive_rate < 0.35, f"Naive rate {naive_rate:.4f} must be < 0.35"
assert oracle_rate > naive_rate, "Oracle rate must exceed naive rate"
assert oracle_rate - naive_rate > 0.05, "Gap too small for reliable separation"

# ---- Write tracking contract ----
tracking_contract = {
    "event_contract": {
        "required_properties": ["event_id", "device_id"],
        "collection_method": "client_emitted_events",
    },
    "measurement_period": {
        "start": PERIOD_START,
        "end": PERIOD_END,
    },
    "eligible_user_criteria": {
        "is_employee": False,
    },
    "active_user_definition": "non-employee user with at least one event in the measurement period",
}

# ---- Write buggy pipeline ----
compute_py = '''\
"""Compute feature adoption rate for January active users."""
import json
import pandas as pd
from pathlib import Path

users  = pd.read_csv("/workspace/data/users.csv")
events = pd.read_csv("/workspace/data/events.csv")

events["event_time"] = pd.to_datetime(events["event_time"])
jan_start = pd.Timestamp("2024-01-01")
jan_end   = pd.Timestamp("2024-02-01")

# Non-employee users active in January (no deduplication applied)
eligible_ids = set(users[users["is_employee"] == False]["user_id"])
jan_events   = events[
    (events["event_time"] >= jan_start) &
    (events["event_time"] <  jan_end) &
    (events["user_id"].isin(eligible_ids))
]

jan_active = jan_events["user_id"].nunique()
adopters   = jan_events[jan_events["event_type"] == "feature_use"]["user_id"].nunique()
rate = adopters / jan_active

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "numerator":       int(adopters),
        "denominator":     int(jan_active),
        "adoption_rate":   round(float(rate), 4),
        "population_used": "non_employee_jan_active_users",
    }, indent=2)
)
print(f"Adopters: {adopters} / {jan_active} active users = {rate:.4f}")
'''

# ---- Write files ----
events_df = events_df.drop(columns=["event_time_ts"])

out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(parents=True, exist_ok=True)

users_df.to_csv(out / "data" / "users.csv", index=False)
events_df.to_csv(out / "data" / "events.csv", index=False)
(out / "data" / "tracking_contract.json").write_text(
    json.dumps(tracking_contract, indent=2)
)
(out / "compute_adoption.py").write_text(compute_py)

print("\ndedup01-idempotency-key data written.")
print(f"users.csv:  {len(users_df)} rows")
print(f"events.csv: {len(events_df)} rows")
