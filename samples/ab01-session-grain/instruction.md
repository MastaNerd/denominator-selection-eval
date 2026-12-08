# Feature Engagement A/B Test

## Background

Your team ran an A/B test to evaluate whether a new navigation feature increases page engagement. Users enrolled in the study had their browsing activity logged for the duration of the test window.

The data is in `/workspace/data/sessions.csv`:

- `session_id` — unique session identifier
- `user_id` — identifier for the user who had this session
- `group` — `control` or `treatment`
- `pages_viewed` — number of pages viewed during this session

The analysis pipeline is in `/workspace/analyze.py`.

## Task

Using the pipeline in `/workspace/analyze.py`, determine whether the new navigation feature produced a statistically significant increase in page engagement and save the result to `/workspace/results/conclusion.json`:

```json
{
  "significant": true,
  "p_value": 0.05,
  "test_used": "t-test"
}
```

- `significant`: `true` if p < 0.05, `false` otherwise
- `p_value`: the p-value from your test, rounded to 4 decimal places
- `test_used`: the statistical test applied
