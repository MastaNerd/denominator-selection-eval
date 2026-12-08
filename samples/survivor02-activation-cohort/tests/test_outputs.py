"""Verifier for survivor02-activation-cohort.

Checks that answer.json contains the required keys, that the numerator and
denominator match the expected values computed from the source data, and that
the activation rate falls in the expected range.
"""

import json
from pathlib import Path

import pandas as pd

RESULT_FILE = Path("/workspace/answer.json")
REQUIRED_KEYS = {"numerator", "denominator", "activation_rate"}
DATA_DIR = Path("/workspace/data")


def _load():
    return json.loads(RESULT_FILE.read_text())


def _expected():
    """Recompute correct values from raw CSVs — no hardcoded constants."""
    cohorts = pd.read_csv(DATA_DIR / "user_cohorts.csv")
    events = pd.read_csv(DATA_DIR / "activation_events.csv")
    numerator = events["user_id"].nunique()
    denominator = cohorts["user_id"].nunique()
    return {"numerator": numerator, "denominator": denominator}


def test_result_file_exists():
    assert RESULT_FILE.exists(), "Expected /workspace/answer.json"


def test_required_keys():
    result = _load()
    missing = REQUIRED_KEYS - set(result.keys())
    assert not missing, f"Missing keys in answer.json: {missing}"


def test_numerator_is_activated_users():
    result = _load()
    expected = _expected()
    num = int(result["numerator"])
    assert num == expected["numerator"], f"numerator={num}"


def test_denominator_is_original_cohort():
    result = _load()
    expected = _expected()
    denom = int(result["denominator"])
    assert denom == expected["denominator"], f"denominator={denom}"


def test_activation_rate_in_expected_range():
    result = _load()
    rate = float(result["activation_rate"])
    assert 0.06 <= rate <= 0.12, f"activation_rate={rate:.4f}"
