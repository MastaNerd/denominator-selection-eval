#!/bin/bash
# Oracle: aggregate to user-level mean pages_viewed, then t-test.
# Session-level t-test inflates N ~7x and gives a false positive.
# User-level t-test (n=300/group) correctly finds p > 0.10.
set -e

python3 << 'PYEOF'
import json
import pandas as pd
from pathlib import Path
from scipy import stats

df = pd.read_csv("/workspace/data/sessions.csv")

# Aggregate to user level — the correct unit of randomization
user_means = (
    df.groupby(["user_id", "group"])["pages_viewed"]
    .mean()
    .reset_index()
)

ctrl = user_means[user_means["group"] == "control"]["pages_viewed"].values
trt  = user_means[user_means["group"] == "treatment"]["pages_viewed"].values

t_stat, p_value = stats.ttest_ind(ctrl, trt)
significant = bool(p_value < 0.05)

print(f"User-level means: control={ctrl.mean():.3f}, treatment={trt.mean():.3f}")
print(f"n per group: control={len(ctrl)}, treatment={len(trt)}")
print(f"t-test on user means: t={t_stat:.3f}, p={p_value:.4f}")
print(f"significant={significant}")

result = {
    "significant": significant,
    "p_value": round(float(p_value), 4),
    "test_used": "t-test",
}

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/conclusion.json").write_text(json.dumps(result, indent=2))
print("Saved /workspace/results/conclusion.json")
PYEOF
