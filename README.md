# Denominator Selection Eval

Built in Spring 2026.

A mini eval where the code is logically correct and produces a plausible first answer, which is wrong due to denominator errors. Every task reduces to one question: what belongs in the denominator of this metric?

**[📄 Read the full report](Denominator_Selection_Eval_Report.pdf)**

## Key Results

- Suite total: 30 trials, 2 passes, 1/10 = 10%.
- The 10% overall pass@3 satisfies the goal of 30%.
- `denom01-eligible-users` passed 2 of 3 trials. The other nine tasks passed 0 of 3.
- The agent reads the primary data file, runs the buggy pipeline, sees a number in a plausible range, writes it to `answer.json`, and stops. It does not open `metric_spec.json`, and even when it does, it doesn’t take the right population since the files use indirect terminology.

## What it tests

A task belongs to the slice if and only if (1) the code runs without error and produces a plausible number, (2) the wrong denominator looks reasonable enough that a reviewer wouldn't immediately flag it, (3) the bug is denominator selection and not algorithm or syntax, and (4) the correct population is defined in a spec file (`metric_spec.json`, `config.json`, etc.) that the buggy pipeline ignores.

| Task | Denominator error type |
| --- | --- |
| `denom01-eligible-users` | Wrong eligibility filter |
| `ab01-session-grain` | Wrong unit of analysis (session vs user) |
| `retention01-right-censored` | Wrong time-at-risk window |
| `window01-rampup-exposure` | Wrong denominator unit (users vs exposure-days) |
| `account01-account-vs-user` | Wrong unit of analysis (user vs account) |
| `dedup01-idempotency-key` | Duplicate events inflate the denominator |
| `survivor01-filter-on-outcome` | Survivor-biased pre-filtered table used as the denominator |
| `retention02-d30-cohort` | Right-censoring (variant: 30-day window) |
| `survivor02-activation-cohort` | Survivor bias (variant: activation cohort) |
| `window02-staggered-rollout` | Wrong denominator unit (variant: staggered waves) |

## Method

Harbor runs each task. The checked-in trials use agent `terminus-2` and model `gemini-3.5-flash`, three trials per task.

Each task has a buggy pipeline that produces a plausible incorrect answer and an oracle that produces the correct one. The verifier rejects the plausible incorrect value and accepts the oracle, with the difference between the two great enough that pass/fail is fully objective.

From the report, the QA loop per variant is:

1. `harbor run -p samples/<task> -a oracle` — reward must be 1.0
2. `harbor run -p samples/<task> -a nop` — reward must be 0.0
3. 3 Gemini trials — discard if pass@3 > 30%

TODO: `account01-account-vs-user` and `dedup01-idempotency-key` (6 trials, 1 Jun 2026) are logged as `gemini-2.5-flash`, not `gemini-3.5-flash`. Their pass counts are still 0/3. Oracle and nop runs are not in `logs/`.

## Repo structure

```
Denominator_Selection_Eval_Report.pdf
samples/<task>/
  task.toml                 Harbor task metadata
  instruction.md            prompt given to the agent
  README.md                 failure mode this task targets
  environment/              Docker image; data/setup.py generates the tables at build
  solution/solve.sh         oracle
  tests/                    verifier (test.sh, test_outputs.py)
logs/<task>/<trial>/        raw terminus-2 trials cited in the report
.env.example
```

`samples/` is the Harbor dataset directory. Logged trial configs point at `samples/<task>`.

## Setup

Docker is required. Create your own Gemini API key in [Google AI Studio](https://aistudio.google.com/apikey) and export it. This repo does not include a key.

```bash
uv tool install harbor
export GEMINI_API_KEY="your-key"

harbor run -p samples/denom01-eligible-users -a terminus-2 -m gemini/gemini-3.5-flash -k 3
```

`-k 3` is the three trials from the report. Swap the path under `samples/` to run another task.

## How to add a new task

Copy a directory under `samples/`. Keep the Harbor layout: `task.toml`, `instruction.md`, `environment/` (Dockerfile and `data/setup.py`), `tests/test.sh`, `tests/test_outputs.py`, and `solution/solve.sh`.

Run the QA loop above. Add a short `README.md` with the denominator error the task targets.
