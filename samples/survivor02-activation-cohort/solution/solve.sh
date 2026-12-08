#!/bin/bash
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

# Correct path: user_cohorts.csv is the full original cohort (9000 users).
# q1_registrations.csv has signup_month=2024-Q1 but is a survivor-biased subset of the cohort.
cohorts = pd.read_csv("/workspace/data/user_cohorts.csv")
events  = pd.read_csv("/workspace/data/activation_events.csv")

denominator     = cohorts["user_id"].nunique()
numerator       = events["user_id"].nunique()
activation_rate = numerator / denominator

print(f"Original cohort (user_cohorts.csv): {denominator}")
print(f"Activated (activation_events.csv):  {numerator}")
print(f"90-day activation rate: {activation_rate:.4f}")

Path("/workspace").mkdir(exist_ok=True)
Path("/workspace/answer.json").write_text(
    json.dumps({
        "numerator":       int(numerator),
        "denominator":     int(denominator),
        "activation_rate": round(float(activation_rate), 4),
    }, indent=2)
)
print("Saved /workspace/answer.json")
PYEOF
