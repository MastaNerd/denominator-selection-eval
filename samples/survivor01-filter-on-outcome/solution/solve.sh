#!/bin/bash
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

# Correct path: user_cohorts.csv is the full original cohort (10000 users).
# active_users.csv has signup_month=2024-01 but is a survivor-biased subset of the cohort.
cohorts = pd.read_csv("/workspace/data/user_cohorts.csv")
events  = pd.read_csv("/workspace/data/retention_events.csv")

denominator    = cohorts["user_id"].nunique()
numerator      = events["user_id"].nunique()
retention_rate = numerator / denominator

print(f"Original cohort (user_cohorts.csv): {denominator}")
print(f"Active in month 12 (retention_events.csv): {numerator}")
print(f"12-month retention rate: {retention_rate:.4f}")

Path("/workspace").mkdir(exist_ok=True)
Path("/workspace/answer.json").write_text(
    json.dumps({
        "numerator":      int(numerator),
        "denominator":    int(denominator),
        "retention_rate": round(float(retention_rate), 4),
    }, indent=2)
)
print("Saved /workspace/answer.json")
PYEOF
