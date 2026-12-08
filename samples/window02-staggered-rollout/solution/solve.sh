#!/bin/bash
# Oracle: read metric_spec.json; compute engagement rate as events per
# exposure_day (not per user) to normalize for the staggered rollout.
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path

spec      = json.loads(Path("/workspace/data/metric_spec.json").read_text())
exposures = pd.read_csv("/workspace/data/exposures.csv")
events    = pd.read_csv("/workspace/data/events.csv", parse_dates=["event_time"])

print(f"Metric: {spec['metric_name']} (basis: {spec.get('measurement_basis', '')})")

# Compute per-user exposure days
exposures["exp_start"] = pd.to_datetime(exposures["exposure_start"])
exposures["exp_end"]   = pd.to_datetime(exposures["exposure_end"])
exposures["exp_days"]  = (exposures["exp_end"] - exposures["exp_start"]).dt.days + 1

# Merge events with exposures to filter in-window events
merged = events.merge(exposures[["user_id", "variant", "exp_start", "exp_end"]], on="user_id")
in_window = merged[
    (merged["event_time"] >= merged["exp_start"]) &
    (merged["event_time"] <  merged["exp_end"] + pd.Timedelta(days=1))
]

event_counts  = in_window.groupby("variant").size()
exposure_days = exposures.groupby("variant")["exp_days"].sum()

ctrl_rate = float(event_counts["control"]   / exposure_days["control"])
trt_rate  = float(event_counts["treatment"] / exposure_days["treatment"])

print(f"Control:   {event_counts['control']} events / {exposure_days['control']} days = {ctrl_rate:.4f}")
print(f"Treatment: {event_counts['treatment']} events / {exposure_days['treatment']} days = {trt_rate:.4f}")
print(f"Ratio trt/ctrl: {trt_rate/ctrl_rate:.4f}")

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/answer.json").write_text(
    json.dumps({
        "control_rate":         round(ctrl_rate, 4),
        "treatment_rate":       round(trt_rate,  4),
        "denominator":          "exposure_days",
        "rates_are_comparable": True,
    }, indent=2)
)
print("Saved /workspace/results/answer.json")
PYEOF
