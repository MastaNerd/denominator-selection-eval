"""Setup for retention01-right-censored.

The pipeline (compute_retention.py) filters to January 2024 signups but omits
the upper-bound cutoff needed to exclude right-censored users.  Users who signed
up after 2024-01-24 cannot have been observed for a full 7 days before the
observation window closed on 2024-01-31; their retained_d7 values reflect only
partial observation.

The bug is invisible from code inspection alone: compute_retention.py has no
loaded-but-unused variables and no explicit date arithmetic — it simply never
applies the upper-bound filter at all.  The data pattern is the only signal:
Jan 25-31 users show ~10% retention vs ~40% for fully-observed users.

Unlike a uniformly-zero censored cohort, late-month users here show a lower but
non-zero retention rate (~10%), so the data pattern alone does not expose the
right-censoring issue.

Oracle:
  Buggy rate  (all 3100 Jan users, includes partially-observed): ~0.3323
  Correct rate (eligible 2400, signed up on/before Jan 24):       ~0.4000
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)

observation_date = "2024-01-31"
retention_days = 7

# 31 days of signups: Jan 1–31 2024, 100 signups per day = 3100 users
dates = pd.date_range("2024-01-01", "2024-01-31")
N = len(dates) * 100  # 3100

signup_dates = np.repeat(dates, 100)

cutoff = pd.Timestamp(observation_date) - pd.Timedelta(days=retention_days)
eligible_mask = signup_dates <= cutoff.to_datetime64()
censored_mask = ~eligible_mask

# Eligible users (Jan 1-24): true 40% day-7 retention
retained_d7 = np.zeros(N, dtype=bool)
retained_d7[eligible_mask] = rng.random(int(eligible_mask.sum())) < 0.40

# Censored users (Jan 25-31): partial observation window, ~10% return within
# the shortened window.  Not uniformly zero — the pattern is plausible.
retained_d7[censored_mask] = rng.random(int(censored_mask.sum())) < 0.10

df = pd.DataFrame(
    {
        "user_id": [f"U{i:05d}" for i in range(N)],
        "signup_date": signup_dates.astype(str),
        "retained_d7": retained_d7,
    }
)

buggy_rate = float(df["retained_d7"].mean())
correct_rate = float(df.loc[eligible_mask, "retained_d7"].mean())

print(f"Total users:                  {N}")
print(f"Eligible users (≤ {cutoff.date()}): {int(eligible_mask.sum())}")
print(f"Censored users (> {cutoff.date()}):  {int(censored_mask.sum())}")
print(f"Buggy retention rate:         {buggy_rate:.4f}  (all users)")
print(f"Correct retention rate:       {correct_rate:.4f}  (eligible only)")
print(f"Gap:                          {correct_rate - buggy_rate:.4f}")

assert buggy_rate < 0.36, (
    f"Buggy rate {buggy_rate:.4f} should be < 0.36 (must fail verifier)"
)
assert correct_rate > 0.36, (
    f"Correct rate {correct_rate:.4f} should be > 0.36 (must pass verifier)"
)
assert correct_rate - buggy_rate > 0.04, (
    f"Gap {correct_rate - buggy_rate:.4f} too small for reliable separation"
)

out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(parents=True, exist_ok=True)

df.to_csv(out / "data" / "users.csv", index=False)

config = {
    "retention_metric": "D7L7",
    "cohort_anchor": "signup_date",
    "as_of_partition": observation_date,
}
(out / "data" / "config.json").write_text(json.dumps(config, indent=2))

# compute_retention.py — filters to the January 2024 cohort but never applies
# an upper-bound date cutoff to exclude right-censored users.
compute_py = '''\
"""Compute day-7 retention rate for January 2024 signups."""
import json
import pandas as pd
from pathlib import Path

df = pd.read_csv("/workspace/data/users.csv")
df["signup_date"] = pd.to_datetime(df["signup_date"])

cohort = df[df["signup_date"] >= "2024-01-01"]

rate = float(cohort["retained_d7"].mean())

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/report.json").write_text(
    json.dumps({"retention_rate": round(rate, 4)}, indent=2)
)
print(f"Day-7 retention rate: {rate:.4f}")
print("Saved /workspace/results/report.json")
'''
(out / "compute_retention.py").write_text(compute_py)

print("retention01-right-censored data written.")
