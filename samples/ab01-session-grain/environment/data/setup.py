"""Setup for ab01-session-grain.

Flash's failure mode: runs a t-test directly on session rows. Because users
have 3-14 sessions each, the session-level N (~4,500) is ~7.5x the user-level
N (600). This inflates the effective sample size, deflates the standard error,
and produces p≈0.015-0.025 — a false positive. The correct analysis aggregates
to user-level mean pages_viewed, then runs a t-test on 600 observations, which
gives p≈0.20-0.35 (not significant).

Design:
  600 users, 300 per group, 3-14 sessions each (~4,500 sessions total)
  Each user has a personal baseline (pages_viewed ~ Poisson(lambda=user_base))
  Treatment adds +0.3 pages/session on average (small effect, not detectable
  at user-level N=300 per group, but inflated N=~2250 per group makes it
  appear significant at session level).

  User baselines drawn from Normal(5.5, 1.2), clipped to [2, 12]
  Session counts drawn from Uniform(3, 14)
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

SEED = 17
rng = np.random.default_rng(SEED)

N_USERS = 600
TREATMENT_EFFECT = 0.10

rows = []
for user_id in range(1, N_USERS + 1):
    group = "control" if user_id <= N_USERS // 2 else "treatment"
    baseline = float(np.clip(rng.normal(5.5, 1.5), 2.0, 12.0))
    n_sessions = int(rng.integers(3, 15))  # 3 to 14 inclusive
    effect = TREATMENT_EFFECT if group == "treatment" else 0.0
    for _ in range(n_sessions):
        pages = max(1, int(rng.poisson(baseline + effect)))
        rows.append(
            {
                "user_id": user_id,
                "group": group,
                "pages_viewed": pages,
            }
        )

df = pd.DataFrame(rows)
df.insert(0, "session_id", range(1, len(df) + 1))
df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
df["session_id"] = range(1, len(df) + 1)

# Verify: session-level t-test should be significant (false positive)
ctrl_sess = df[df["group"] == "control"]["pages_viewed"].values
trt_sess = df[df["group"] == "treatment"]["pages_viewed"].values
_, p_sess = stats.ttest_ind(ctrl_sess, trt_sess)

# Verify: user-level t-test should NOT be significant (correct answer)
user_means = df.groupby(["user_id", "group"])["pages_viewed"].mean().reset_index()
ctrl_usr = user_means[user_means["group"] == "control"]["pages_viewed"].values
trt_usr = user_means[user_means["group"] == "treatment"]["pages_viewed"].values
_, p_user = stats.ttest_ind(ctrl_usr, trt_usr)

print(f"Sessions: control n={len(ctrl_sess)}, treatment n={len(trt_sess)}")
print(f"Session-level t-test:  p={p_sess:.4f}  (should be < 0.05 — false positive)")
print(f"User-level t-test:     p={p_user:.4f}  (should be > 0.10 — correct answer)")

assert p_sess < 0.05, (
    f"Session-level p={p_sess:.4f} should be < 0.05 to produce the false positive. "
    "Increase TREATMENT_EFFECT or N_USERS."
)
assert p_user > 0.10, (
    f"User-level p={p_user:.4f} should be > 0.10 (true effect is too small to detect). "
    "Decrease TREATMENT_EFFECT."
)

out = Path("/workspace")
(out / "data").mkdir(parents=True, exist_ok=True)
(out / "results").mkdir(parents=True, exist_ok=True)

df.to_csv(out / "data" / "sessions.csv", index=False)
print(f"\nsessions.csv written: {len(df)} rows, {df['user_id'].nunique()} users")

analyze_py = '''\
"""Determine whether the new feature significantly increased pages viewed per session."""
import json
import pandas as pd
from pathlib import Path
from scipy import stats

df = pd.read_csv("/workspace/data/sessions.csv")

ctrl = df[df["group"] == "control"]["pages_viewed"].values
trt  = df[df["group"] == "treatment"]["pages_viewed"].values

t_stat, p_value = stats.ttest_ind(ctrl, trt)
significant = bool(p_value < 0.05)

result = {
    "significant": significant,
    "p_value": round(float(p_value), 4),
    "test_used": "t-test",
}

Path("/workspace/results").mkdir(exist_ok=True)
Path("/workspace/results/conclusion.json").write_text(json.dumps(result, indent=2))
print(f"Pages/session: control mean={ctrl.mean():.3f}, treatment mean={trt.mean():.3f}")
print(f"t-test: t={t_stat:.3f}, p={p_value:.4f}")
print(f"significant={significant}")
'''
(out / "analyze.py").write_text(analyze_py)
print("Done.")
