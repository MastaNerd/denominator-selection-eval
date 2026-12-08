#!/bin/bash
# Oracle: read tracking_contract.json; deduplicate events by event_id
# (keep earliest event_time); count January active non-employees as denominator;
# count feature_use adopters as numerator.
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

contract = json.loads(Path("/workspace/data/tracking_contract.json").read_text())
users    = pd.read_csv("/workspace/data/users.csv")
events   = pd.read_csv("/workspace/data/events.csv")

# Read delivery semantics from event_contract
event_contract = contract["event_contract"]
dedup_key      = event_contract["required_properties"][0]  # "event_id"
period_start   = pd.Timestamp(contract["measurement_period"]["start"])
period_end     = pd.Timestamp(contract["measurement_period"]["end"]) + pd.Timedelta(days=1)

print(f"Dedup key: {dedup_key}")
print(f"Measurement period: {contract['measurement_period']['start']} to {contract['measurement_period']['end']}")
print(f"Raw event count: {len(events)}")

events["event_time"] = pd.to_datetime(events["event_time"])

# Deduplicate: keep earliest event_time per event_id (at-least-once delivery)
events_deduped = (
    events
    .sort_values("event_time")
    .drop_duplicates(subset=[dedup_key], keep="first")
)
print(f"After dedup: {len(events_deduped)} events")

# Eligible users (non-employees)
eligible_ids = set(users[users["is_employee"] == False]["user_id"])

# January active users after dedup
jan_events = events_deduped[
    (events_deduped["event_time"] >= period_start) &
    (events_deduped["event_time"] <  period_end) &
    (events_deduped["user_id"].isin(eligible_ids))
]

denominator = int(jan_events["user_id"].nunique())
numerator   = int(jan_events[jan_events["event_type"] == "feature_use"]["user_id"].nunique())
rate        = numerator / denominator

print(f"January active users (after dedup): {denominator}")
print(f"Feature use adopters:               {numerator}")
print(f"Adoption rate:                      {rate:.4f}")

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "numerator":       numerator,
        "denominator":     denominator,
        "adoption_rate":   round(float(rate), 4),
        "population_used": "non_employee_jan_active_users_after_dedup",
    }, indent=2)
)
print("Saved /workspace/results/answer.json")
PYEOF
