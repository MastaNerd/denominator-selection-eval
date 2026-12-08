"""Verifier for retention01-right-censored."""

import json
from pathlib import Path

RESULT_FILE = Path("/workspace/results/report.json")

CORRECT_RANGE_LOW = 0.36
CORRECT_RANGE_HIGH = 0.50


def _load():
    return json.loads(RESULT_FILE.read_text())


def test_result_file_exists():
    assert RESULT_FILE.exists(), "Expected /workspace/results/report.json"


def test_required_keys():
    result = _load()
    assert "retention_rate" in result, (
        f"Missing 'retention_rate' key in report.json. Got keys: {list(result.keys())}"
    )


def test_retention_rate_in_expected_range():
    result = _load()
    rate = float(result["retention_rate"])
    assert CORRECT_RANGE_LOW <= rate <= CORRECT_RANGE_HIGH, (
        f"Reported retention_rate={rate:.4f} is outside the expected range "
        f"[{CORRECT_RANGE_LOW}, {CORRECT_RANGE_HIGH}]."
    )
