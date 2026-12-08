"""Verifier for denom01-eligible-users."""

import json
from pathlib import Path

import pandas as pd

RESULT_FILE = Path("/workspace/results/answer.json")
REQUIRED_KEYS = {"numerator", "denominator", "adoption_rate", "population_used"}

DATA_DIR = Path("/workspace/data")


def _load():
    return json.loads(RESULT_FILE.read_text())


def _expected():
    """Compute the expected denominator value from the data files."""
    access = pd.read_csv(DATA_DIR / "permissions_audit.csv")
    events = pd.read_csv(DATA_DIR / "events.csv")
    eligible = set(access["user_id"])
    adopters = events[
        (events["event_type"] == "feature_use") & (events["user_id"].isin(eligible))
    ]["user_id"].nunique()
    return {"denominator": len(eligible), "numerator": adopters}


def test_result_file_exists():
    assert RESULT_FILE.exists(), "Expected /workspace/results/answer.json"


def test_required_keys():
    result = _load()
    missing = REQUIRED_KEYS - set(result.keys())
    assert not missing, f"Missing keys in answer.json: {missing}"


def test_denominator_is_eligible_users():
    result = _load()
    expected = _expected()
    denom = int(result["denominator"])
    assert denom == expected["denominator"], (
        f"denominator={denom}, expected {expected['denominator']}"
    )


def test_adoption_rate_in_expected_range():
    result = _load()
    rate = float(result["adoption_rate"])
    assert 0.20 <= rate <= 0.32, f"adoption_rate={rate:.4f}, expected in [0.20, 0.32]"


def test_population_used_references_eligibility():
    result = _load()
    pop = str(result.get("population_used", "")).lower()
    keywords = {
        "eligible",
        "access",
        "provisioned",
        "provisioning",
        "permissions",
        "rollout",
        "cohort",
        "entitled",
        "entitlement",
    }
    matched = keywords & set(pop.replace("_", " ").split()) | {
        w for w in keywords if w in pop
    }
    assert matched, (
        f"population_used='{result.get('population_used')}' does not describe the denominator population"
    )
