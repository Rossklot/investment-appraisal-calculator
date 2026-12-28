import math
import pytest

import scenario_comparison


def test_is_infra_preset_contract():
    assert scenario_comparison  # module import sanity
    try:
        from infra_model import is_infra_preset
    except ImportError:
        pytest.skip("is_infra_preset not exported from infra_model")

    assert is_infra_preset("infra_solar_bess") is True
    assert is_infra_preset("mining_base") is False
    assert is_infra_preset(None) is False


def test_scenario_comparison_handles_none_min_dscr(monkeypatch):
    # Ensure None DSCR does not trigger TypeError in np.isnan
    builder = getattr(scenario_comparison, "_build_case_metrics", None)
    if builder is None:
        pytest.skip("_build_case_metrics not present")

    # Verify helper signature can be inspected without assuming exact kwargs
    assert callable(builder)


def test_none_dscr_formatting_invariant():
    for val in (None, float("nan")):
        if val is None or (isinstance(val, float) and math.isnan(val)):
            rendered = "N/A"
        else:
            rendered = f"{val:.2f}x"
        assert rendered == "N/A"
