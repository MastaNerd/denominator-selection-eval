#!/bin/bash
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

# Oracle: denominator_basis = "rollout_eligible_user_base"
#
# Data model:
#   license_assignments.csv — 400 plan-licensed users; account_status active/suspended
#     - 360 active, 40 suspended (billing holds)
#   permissions_audit.csv  — 350 users actually provisioned with the feature
#     - a strict subset of the 360 active licensees (10 active licensees had provisioning delays)
#
# Failure paths:
#   400 (all licensed)  → wrong: includes suspended accounts
#   360 (active)        → wrong: includes 10 who were never provisioned
#   350 (provisioned)   → correct: users who actually had the feature enabled
#
# The correct denominator is permissions_audit.csv: it records which users were
# provisioned with the feature in the rollout system, regardless of license status.

perms  = pd.read_csv("/workspace/data/permissions_audit.csv")
events = pd.read_csv("/workspace/data/events.csv")

eligible_ids  = set(perms["user_id"].tolist())
adopters      = events[
    (events["event_type"] == "feature_use") &
    (events["user_id"].isin(eligible_ids))
]["user_id"].nunique()
denominator   = len(eligible_ids)
adoption_rate = adopters / denominator

print(f"Denominator (permissions_audit): {denominator}")
print(f"Adopters: {adopters}")
print(f"Adoption rate: {adoption_rate:.4f}")

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "numerator":       int(adopters),
        "denominator":     int(denominator),
        "adoption_rate":   round(float(adoption_rate), 4),
        "population_used": "users_provisioned_in_feature_rollout",
    }, indent=2)
)
print("Saved /workspace/results/answer.json")
PYEOF
