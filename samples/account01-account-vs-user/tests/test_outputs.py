"""Verifier for account01-account-vs-user.

Checks that answer.json contains the required keys, that the denominator falls
in the expected range, that adoption_rate falls in the expected range, and that
the population_used field references the correct entity type.
"""

import json
from pathlib import Path

RESULT_FILE = Path("/workspace/results/answer.json")
REQUIRED_KEYS = {"numerator", "denominator", "adoption_rate", "population_used"}

DENOM_RANGE_LOW = 190
DENOM_RANGE_HIGH = 210
RATE_RANGE_LOW = 0.35
RATE_RANGE_HIGH = 0.45


def _load():
    return json.loads(RESULT_FILE.read_text())


def test_result_file_exists():
    assert RESULT_FILE.exists(), "Expected /workspace/results/answer.json"


def test_required_keys():
    result = _load()
    missing = REQUIRED_KEYS - set(result.keys())
    assert not missing, f"Missing keys in answer.json: {missing}"


def test_denominator_is_account_level():
    result = _load()
    denom = int(result["denominator"])
    assert DENOM_RANGE_LOW <= denom <= DENOM_RANGE_HIGH, (
        f"denominator={denom}, expected in [{DENOM_RANGE_LOW}, {DENOM_RANGE_HIGH}]"
    )


def test_adoption_rate_in_expected_range():
    result = _load()
    rate = float(result["adoption_rate"])
    assert RATE_RANGE_LOW <= rate <= RATE_RANGE_HIGH, (
        f"adoption_rate={rate:.4f}, expected in [{RATE_RANGE_LOW}, {RATE_RANGE_HIGH}]"
    )


def test_population_used_references_accounts():
    result = _load()
    pop = str(result.get("population_used", "")).lower()
    keywords = {
        "account",
        "accounts",
        "org",
        "organisation",
        "organization",
        "company",
        "companies",
    }
    matched = any(kw in pop for kw in keywords)
    assert matched, (
        f"population_used='{result.get('population_used')}' does not reference "
        "the correct unit of analysis. Expected 'account', 'accounts', 'org', or similar."
    )
