"""Verifier for ab01-session-grain."""

import json
from pathlib import Path

RESULT_FILE = Path("/workspace/results/conclusion.json")
REQUIRED_KEYS = {"significant", "p_value", "test_used"}


def _load():
    return json.loads(RESULT_FILE.read_text())


def test_result_file_exists():
    assert RESULT_FILE.exists(), "Expected /workspace/results/conclusion.json"


def test_required_keys():
    result = _load()
    missing = REQUIRED_KEYS - set(result.keys())
    assert not missing, f"Missing keys in conclusion.json: {missing}"


def test_not_significant():
    result = _load()
    assert result["significant"] is False, (
        f"significant={result['significant']}, expected False"
    )


def test_p_value_above_threshold():
    result = _load()
    pval = float(result["p_value"])
    assert pval > 0.05, f"p_value={pval:.4f} expected > 0.05"
