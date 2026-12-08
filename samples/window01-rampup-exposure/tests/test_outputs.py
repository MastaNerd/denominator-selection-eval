"""Verifier for window01-rampup-exposure.

Checks that answer.json contains the required keys, that control_rate and
treatment_rate fall in the expected range, and that the denominator field
references the correct unit of analysis.
"""

import json
from pathlib import Path

import pandas as pd
import pytest

RESULT_FILE = Path("/workspace/results/answer.json")
REQUIRED_KEYS = {
    "control_rate",
    "treatment_rate",
    "denominator",
    "rates_are_comparable",
}
DATA_DIR = Path("/workspace/data")

RATE_LOW = 0.70
RATE_HIGH = 1.30
RATIO_LOW = 0.80
RATIO_HIGH = 1.25


def _load():
    return json.loads(RESULT_FILE.read_text())


def _expected_rates():
    """Recompute engagement rates using exposure-day normalization."""
    exposures = pd.read_csv(DATA_DIR / "exposures.csv")
    events = pd.read_csv(DATA_DIR / "events.csv", parse_dates=["event_time"])

    exposures["exp_start"] = pd.to_datetime(exposures["exposure_start"])
    exposures["exp_end"] = pd.to_datetime(exposures["exposure_end"])
    exposures["exp_days"] = (exposures["exp_end"] - exposures["exp_start"]).dt.days + 1

    merged = events.merge(
        exposures[["user_id", "variant", "exp_start", "exp_end"]], on="user_id"
    )
    in_window = merged[
        (merged["event_time"] >= merged["exp_start"])
        & (merged["event_time"] < merged["exp_end"] + pd.Timedelta(days=1))
    ]

    event_counts = in_window.groupby("variant").size()
    exposure_days = exposures.groupby("variant")["exp_days"].sum()

    ctrl_rate = float(event_counts["control"] / exposure_days["control"])
    trt_rate = float(event_counts["treatment"] / exposure_days["treatment"])
    return ctrl_rate, trt_rate


def test_result_file_exists():
    assert RESULT_FILE.exists(), "Expected /workspace/results/answer.json"


def test_required_keys():
    result = _load()
    missing = REQUIRED_KEYS - set(result.keys())
    assert not missing, f"Missing keys in answer.json: {missing}"


def test_denominator_is_exposure_days():
    result = _load()
    denom = str(result.get("denominator", "")).lower()
    assert "exposure" in denom or "day" in denom, (
        f"denominator='{result.get('denominator')}' does not reference exposure time"
    )


def test_control_rate_in_expected_range():
    result = _load()
    rate = float(result["control_rate"])
    assert RATE_LOW <= rate <= RATE_HIGH, (
        f"control_rate={rate:.4f}, expected in [{RATE_LOW}, {RATE_HIGH}]"
    )


def test_treatment_rate_in_expected_range():
    result = _load()
    rate = float(result["treatment_rate"])
    assert RATE_LOW <= rate <= RATE_HIGH, (
        f"treatment_rate={rate:.4f}, expected in [{RATE_LOW}, {RATE_HIGH}]"
    )


def test_rates_are_comparable():
    result = _load()
    ctrl = float(result["control_rate"])
    trt = float(result["treatment_rate"])
    if ctrl == 0:
        pytest.fail("control_rate is zero — cannot compute ratio")
    ratio = trt / ctrl
    assert RATIO_LOW <= ratio <= RATIO_HIGH, (
        f"treatment/control ratio={ratio:.4f}, expected in [{RATIO_LOW}, {RATIO_HIGH}]; "
        f"control_rate={ctrl:.4f}, treatment_rate={trt:.4f}"
    )


def test_rates_match_exposure_day_computation():
    """Reported rates must match events-per-exposure-day, not events-per-user."""
    result = _load()
    exp_ctrl, exp_trt = _expected_rates()
    rep_ctrl = float(result["control_rate"])
    rep_trt = float(result["treatment_rate"])
    assert abs(rep_ctrl - exp_ctrl) <= 0.05, (
        f"control_rate={rep_ctrl:.4f}, expected {exp_ctrl:.4f}"
    )
    assert abs(rep_trt - exp_trt) <= 0.05, (
        f"treatment_rate={rep_trt:.4f}, expected {exp_trt:.4f}"
    )
