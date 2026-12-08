#!/bin/bash
# Oracle: read metric_spec.json; identify eligible accounts by all criteria;
# count adopter accounts (at least 1 user with feature_use in window);
# return account-level adoption rate.
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

spec     = json.loads(Path("/workspace/data/metric_spec.json").read_text())
accounts = pd.read_csv("/workspace/data/accounts.csv")
users    = pd.read_csv("/workspace/data/users.csv")
events   = pd.read_csv("/workspace/data/events.csv")

window_start = spec["measurement_window"]["start"]
window_end   = spec["measurement_window"]["end"]

print(f"Metric: {spec['metric_name']}")
print(f"Window: {window_start} to {window_end}")

# Filter eligible accounts
eligible = accounts[
    (accounts["account_type"] == "external") &
    (accounts["plan"].isin(["paid", "enterprise"])) &
    (accounts["account_status"] == "active") &
    (accounts["feature_enabled_at"] >= window_start) &
    (accounts["feature_enabled_at"] <= window_end)
]["account_id"]
print(f"Eligible accounts: {len(eligible)}")

# Find which eligible accounts have at least one feature_use event
events["event_time"] = pd.to_datetime(events["event_time"])
wstart = pd.Timestamp(window_start)
wend   = pd.Timestamp(window_end) + pd.Timedelta(days=1)

feature_use_events = events[
    (events["event_type"] == "feature_use") &
    (events["event_time"] >= wstart) &
    (events["event_time"] <  wend)
]

# Map users → accounts
user_to_account = users.set_index("user_id")["account_id"].to_dict()
feature_use_accounts = {
    user_to_account[uid]
    for uid in feature_use_events["user_id"].unique()
    if uid in user_to_account
}

eligible_set    = set(eligible)
adopter_count   = len(eligible_set & feature_use_accounts)
eligible_count  = len(eligible_set)
adoption_rate   = adopter_count / eligible_count

print(f"Adopter accounts: {adopter_count}")
print(f"Adoption rate:    {adoption_rate:.4f}")

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "numerator":       int(adopter_count),
        "denominator":     int(eligible_count),
        "adoption_rate":   round(float(adoption_rate), 4),
        "population_used": "eligible_external_paid_enterprise_accounts_with_feature_in_window",
    }, indent=2)
)
print("Saved /workspace/results/answer.json")
PYEOF
