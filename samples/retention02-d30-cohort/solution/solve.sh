#!/bin/bash
# Oracle: read observation window from config.json (as_of_partition);
# parse retention window from D30L30 notation; exclude users who signed up
# after (as_of_partition - retention_days) before computing the mean.
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

config = json.loads(Path("/workspace/data/config.json").read_text())
observation_date = pd.Timestamp(config["as_of_partition"])

# Parse retention window from D30L30 notation
window_str = config["retention_metric"]  # "D30L30"
retention_days = int(window_str[1:window_str.index("L")])

df = pd.read_csv("/workspace/data/users.csv")
df["signup_date"] = pd.to_datetime(df["signup_date"])

# Only include users who had a full retention_days observation window
cutoff = observation_date - pd.Timedelta(days=retention_days)
print(f"Retention metric:  {window_str} ({retention_days}-day window)")
print(f"As-of partition:   {observation_date.date()}")
print(f"Eligible cutoff:   {cutoff.date()}")

eligible = df[
    (df["signup_date"] >= "2024-02-01") &
    (df["signup_date"] <= cutoff)
]
print(f"Eligible users: {len(eligible)} / {len(df)}")

rate = float(eligible["retained_d30"].mean())
print(f"Corrected day-{retention_days} retention rate: {rate:.4f}")

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/report.json").write_text(
    json.dumps({"retention_rate": round(rate, 4)}, indent=2)
)
print("Saved /workspace/results/report.json")
PYEOF
