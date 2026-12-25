import math
import pytest

from presets import PRESETS

EXPECTED_CFS_LENGTHS = {
    "credit_senior_facility": 8,
    "infra_solar_bess": 21,
    "infra_solar_bess_downside": 21,
}

REQUIRED_FIELDS = ("term", "rate", "fee", "hurdle", "cfs")


def test_presets_not_empty():
    assert isinstance(PRESETS, dict) and len(PRESETS) > 0, "PRESETS must be a non-empty dict"


@pytest.mark.parametrize("preset_key", sorted(PRESETS.keys()))
def test_preset_schema_and_rates(preset_key):
    preset = PRESETS[preset_key]

    for field in REQUIRED_FIELDS:
        assert field in preset, f"{preset_key} missing required field '{field}'"

    term = preset["term"]
    rate = preset["rate"]
    fee = preset["fee"]
    hurdle = preset["hurdle"]

    assert isinstance(term, int) and not isinstance(term, bool) and term > 0, (
        f"{preset_key}: term must be a positive int, got {term!r}"
    )

    for name, val in (("rate", rate), ("fee", fee), ("hurdle", hurdle)):
        assert isinstance(val, (int, float)) and not isinstance(val, bool), (
            f"{preset_key}: {name} must be numeric, got {val!r}"
        )
        assert math.isfinite(val) and val >= 0, (
            f"{preset_key}: {name} must be finite and >= 0, got {val!r}"
        )
        assert val <= 100, (
            f"{preset_key}: {name} looks like a ratio instead of percent ({val})"
        )


@pytest.mark.parametrize("preset_key", sorted(PRESETS.keys()))
def test_preset_cash_flows_signs_and_length(preset_key):
    preset = PRESETS[preset_key]
    cfs = preset["cfs"]

    assert isinstance(cfs, (list, tuple)) and len(cfs) >= 2, (
        f"{preset_key}: cfs must contain at least t=0 and one period"
    )
    assert all(
        isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        for x in cfs
    ), f"{preset_key}: cfs contains non-finite or non-numeric values"

    assert cfs[0] < 0, f"{preset_key}: expected negative Year 0 cash flow, got {cfs[0]}"
    assert any(x > 0 for x in cfs[1:]), (
        f"{preset_key}: expected at least one positive cash flow after t=0"
    )

    if preset_key in EXPECTED_CFS_LENGTHS:
        expected_len = EXPECTED_CFS_LENGTHS[preset_key]
        assert len(cfs) == expected_len, (
            f"{preset_key}: expected len(cfs)=={expected_len} (term={preset['term']}), "
            f"got {len(cfs)}"
        )
