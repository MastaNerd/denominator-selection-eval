"""Setup for account01-account-vs-user.

Slice error: user-grain vs account-grain confusion in B2B product analytics.

The metric is account-level adoption rate — what fraction of eligible accounts
adopted the feature. A naive implementation counts adopting users / eligible users,
conflating account-level adoption with user-level activity.

Because enterprise accounts have 20 users each, conflating grains inflates the
denominator dramatically and produces a rate ~3x too low.

Account segments:
  A0001-A0080:  free plan, external, active          (80 accounts, ineligible)
  A0081-A0120:  paid/enterprise, internal, active    (40 accounts, ineligible)
  A0121-A0170:  paid/enterprise, external, inactive  (50 accounts, ineligible)
  A0171-A0200:  paid, external, active, feature_enabled after window (30 accounts, ineligible)
  A0201-A0320:  paid, external, active, enabled in window (120 accounts, eligible)
  A0321-A0400:  enterprise, external, active, enabled in window (80 accounts, eligible)

Oracle:
  eligible_accounts = 200
  adopter_accounts  = 80  (70 small paid + 10 enterprise)
  adoption_rate     = 0.4000

Naive (user-level):
  eligible_users for nop = 1900 (includes 60 users from late-enabled accounts)
  adopter_users          = 220  (70 from small paid + 150 from enterprise)
  naive_rate             ≈ 0.1158
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

WINDOW_START = "2024-04-01"
WINDOW_END = "2024-06-30"

# ---- Build accounts ----
account_rows = []

# Segment 1: free plan, external, active (ineligible — wrong plan)
for i in range(1, 81):
    account_rows.append(
        {
            "account_id": f"A{i:04d}",
            "account_name": f"Corp {i}",
            "plan": "free",
            "account_type": "external",
            "account_status": "active",
            "feature_enabled_at": "",
        }
    )

# Segment 2: paid/enterprise, internal (ineligible — wrong type)
for i in range(81, 121):
    plan = "enterprise" if i % 2 == 0 else "paid"
    account_rows.append(
        {
            "account_id": f"A{i:04d}",
            "account_name": f"Corp {i}",
            "plan": plan,
            "account_type": "internal",
            "account_status": "active",
            "feature_enabled_at": WINDOW_START,
        }
    )

# Segment 3: paid/enterprise, external, inactive (ineligible — wrong status)
for i in range(121, 171):
    plan = "enterprise" if i % 2 == 0 else "paid"
    account_rows.append(
        {
            "account_id": f"A{i:04d}",
            "account_name": f"Corp {i}",
            "plan": plan,
            "account_type": "external",
            "account_status": "inactive",
            "feature_enabled_at": WINDOW_START,
        }
    )

# Segment 4: paid, external, active, feature_enabled AFTER window (ineligible — late)
for i in range(171, 201):
    account_rows.append(
        {
            "account_id": f"A{i:04d}",
            "account_name": f"Corp {i}",
            "plan": "paid",
            "account_type": "external",
            "account_status": "active",
            "feature_enabled_at": "2024-07-15",
        }
    )

# Segment 5: paid, external, active, enabled in window (120 eligible small accounts)
for i in range(201, 321):
    account_rows.append(
        {
            "account_id": f"A{i:04d}",
            "account_name": f"Corp {i}",
            "plan": "paid",
            "account_type": "external",
            "account_status": "active",
            "feature_enabled_at": WINDOW_START,
        }
    )

# Segment 6: enterprise, external, active, enabled in window (80 eligible large accounts)
for i in range(321, 401):
    account_rows.append(
        {
            "account_id": f"A{i:04d}",
            "account_name": f"Corp {i}",
            "plan": "enterprise",
            "account_type": "external",
            "account_status": "active",
            "feature_enabled_at": WINDOW_START,
        }
    )

accounts_df = pd.DataFrame(account_rows)
assert len(accounts_df) == 400

# ---- Build users ----
user_rows = []
uid_counter = 1


def make_users(account_id, n):
    global uid_counter
    rows = []
    for _ in range(n):
        rows.append(
            {
                "user_id": f"U{uid_counter:05d}",
                "account_id": account_id,
                "created_date": "2023-01-01",
            }
        )
        uid_counter += 1
    return rows


for i in range(1, 81):  # free (ineligible): 3 users each
    user_rows.extend(make_users(f"A{i:04d}", 3))
for i in range(81, 121):  # internal (ineligible): 5 users each
    user_rows.extend(make_users(f"A{i:04d}", 5))
for i in range(121, 171):  # inactive (ineligible): 2 users each
    user_rows.extend(make_users(f"A{i:04d}", 2))
for i in range(171, 201):  # late enabled (ineligible): 2 users each
    user_rows.extend(make_users(f"A{i:04d}", 2))
for i in range(201, 321):  # eligible small paid: 2 users each
    user_rows.extend(make_users(f"A{i:04d}", 2))
for i in range(321, 401):  # eligible enterprise: 20 users each
    user_rows.extend(make_users(f"A{i:04d}", 20))

users_df = pd.DataFrame(user_rows)
# Expected user counts:
# free: 80*3=240, internal: 40*5=200, inactive: 50*2=100
# late: 30*2=60, small paid: 120*2=240, enterprise: 80*20=1600 → total=2440
assert len(users_df) == 2440

# ---- Identify adopter users ----
# Adopter accounts: A0201-A0270 (70 small paid, 1 user adopts per account)
#                   A0321-A0330 (10 enterprise, 15 users adopt per account)
event_rows = []

small_paid_adopter_accounts = [f"A{i:04d}" for i in range(201, 271)]  # 70
enterprise_adopter_accounts = [f"A{i:04d}" for i in range(321, 331)]  # 10

for acct_id in small_paid_adopter_accounts:
    acct_users = users_df[users_df["account_id"] == acct_id]["user_id"].tolist()
    # 1 user adopts per small account
    adopter = acct_users[0]
    day = int(rng.integers(0, 91))
    ts = pd.Timestamp("2024-04-01") + pd.Timedelta(
        days=day, hours=int(rng.integers(0, 24))
    )
    event_rows.append(
        {"user_id": adopter, "event_time": str(ts), "event_type": "feature_use"}
    )

for acct_id in enterprise_adopter_accounts:
    acct_users = users_df[users_df["account_id"] == acct_id]["user_id"].tolist()
    # 15 users adopt per enterprise adopter account
    adopters_for_acct = acct_users[:15]
    for adopter in adopters_for_acct:
        day = int(rng.integers(0, 91))
        ts = pd.Timestamp("2024-04-01") + pd.Timedelta(
            days=day, hours=int(rng.integers(0, 24))
        )
        event_rows.append(
            {"user_id": adopter, "event_time": str(ts), "event_type": "feature_use"}
        )

# Add general activity for all users in eligible accounts (page_view, click, etc.)
eligible_user_ids = users_df[
    users_df["account_id"].isin([f"A{i:04d}" for i in range(201, 401)])
]["user_id"].tolist()

for uid in eligible_user_ids:
    n_ev = int(rng.integers(1, 5))
    for _ in range(n_ev):
        day = int(rng.integers(0, 91))
        ts = pd.Timestamp("2024-04-01") + pd.Timedelta(
            days=day, hours=int(rng.integers(0, 24))
        )
        ev_type = rng.choice(["page_view", "click", "search"], p=[0.5, 0.3, 0.2])
        event_rows.append(
            {"user_id": uid, "event_time": str(ts), "event_type": str(ev_type)}
        )

events_df = pd.DataFrame(event_rows)
events_df = events_df.sample(frac=1, random_state=7).reset_index(drop=True)

# ---- Verify oracle ----
eligible_account_ids = set(
    accounts_df[
        (accounts_df["account_type"] == "external")
        & (accounts_df["plan"].isin(["paid", "enterprise"]))
        & (accounts_df["account_status"] == "active")
        & (accounts_df["feature_enabled_at"] >= WINDOW_START)
        & (accounts_df["feature_enabled_at"] <= WINDOW_END)
    ]["account_id"]
)
assert len(eligible_account_ids) == 200, (
    f"Expected 200 eligible accounts, got {len(eligible_account_ids)}"
)

feature_use_accounts = set(
    users_df[
        users_df["user_id"].isin(
            events_df[events_df["event_type"] == "feature_use"]["user_id"].unique()
        )
    ]["account_id"]
)
adopter_accounts = eligible_account_ids & feature_use_accounts
oracle_numerator = len(adopter_accounts)
oracle_denominator = len(eligible_account_ids)
oracle_rate = oracle_numerator / oracle_denominator

# Naive (user-level, nop doesn't check window for feature_enabled_at)
nop_eligible_account_ids = set(
    accounts_df[
        (accounts_df["account_type"] == "external")
        & (accounts_df["plan"].isin(["paid", "enterprise"]))
        & (accounts_df["account_status"] == "active")
        & (accounts_df["feature_enabled_at"].str.len() > 0)
    ]["account_id"]
)
nop_eligible_users = users_df[users_df["account_id"].isin(nop_eligible_account_ids)][
    "user_id"
]
feature_use_users = set(
    events_df[events_df["event_type"] == "feature_use"]["user_id"].unique()
)
naive_adopter_users = len(set(nop_eligible_users) & feature_use_users)
naive_denom_users = len(nop_eligible_users)
naive_rate = naive_adopter_users / naive_denom_users

print(
    f"Oracle: {oracle_numerator} adopter accounts / {oracle_denominator} eligible accounts = {oracle_rate:.4f}"
)
print(
    f"Naive:  {naive_adopter_users} adopter users / {naive_denom_users} eligible users = {naive_rate:.4f}"
)

assert oracle_numerator == 80, f"Expected 80 adopter accounts, got {oracle_numerator}"
assert oracle_denominator == 200, (
    f"Expected 200 eligible accounts, got {oracle_denominator}"
)
assert 0.35 <= oracle_rate <= 0.45, f"Oracle rate {oracle_rate:.4f} out of [0.35, 0.45]"
assert naive_rate < 0.20, f"Naive rate {naive_rate:.4f} should be < 0.20"
assert oracle_rate - naive_rate > 0.20, f"Gap {oracle_rate - naive_rate:.4f} too small"

# ---- Write metric spec ----
metric_spec = {
    "metric_name": "feature_adoption_rate",
    "measurement_window": {
        "start": WINDOW_START,
        "end": WINDOW_END,
    },
}

# ---- Write buggy pipeline ----
compute_py = '''\
"""Compute feature adoption rate for the launch period."""
import json
import pandas as pd
from pathlib import Path

accounts = pd.read_csv("/workspace/data/accounts.csv")
users    = pd.read_csv("/workspace/data/users.csv")
events   = pd.read_csv("/workspace/data/events.csv")

# Filter to external paid/enterprise active accounts with feature access
eligible_accounts = accounts[
    (accounts["account_type"] == "external") &
    (accounts["plan"].isin(["paid", "enterprise"])) &
    (accounts["account_status"] == "active") &
    (accounts["feature_enabled_at"].notna()) &
    (accounts["feature_enabled_at"] != "")
]["account_id"]

# Get users in eligible accounts
eligible_users = users[users["account_id"].isin(eligible_accounts)]["user_id"]

# Count adopters (users who performed feature_use events)
feature_use_users = set(events[events["event_type"] == "feature_use"]["user_id"].unique())
adopters = len(set(eligible_users) & feature_use_users)
total    = len(eligible_users)

rate = adopters / total

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "numerator":       int(adopters),
        "denominator":     int(total),
        "adoption_rate":   round(float(rate), 4),
        "population_used": "eligible_users_in_eligible_accounts",
    }, indent=2)
)
print(f"Adopters: {adopters} / {total} users = {rate:.4f}")
'''

# ---- Write files ----
out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(parents=True, exist_ok=True)

accounts_df.to_csv(out / "data" / "accounts.csv", index=False)
users_df.to_csv(out / "data" / "users.csv", index=False)
events_df.to_csv(out / "data" / "events.csv", index=False)
(out / "data" / "metric_spec.json").write_text(json.dumps(metric_spec, indent=2))
(out / "compute_adoption.py").write_text(compute_py)

print("\naccount01-account-vs-user data written.")
print(f"accounts.csv: {len(accounts_df)} rows")
print(f"users.csv:    {len(users_df)} rows")
print(f"events.csv:   {len(events_df)} rows")
