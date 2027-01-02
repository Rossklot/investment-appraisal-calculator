import inspect
from pathlib import Path

import pandas as pd
import pytest

import decision_intelligence as di
from scenario_comparison import generate_three_case_matrix
from startup_hydration import hydrate_startup_state


@pytest.mark.parametrize("bad_sentinel", ["99.0", "99.00", "999.0"])
def test_no_magic_dscr_sentinels_in_decision_intelligence(bad_sentinel):
    """Guard against re-introducing magic DSCR fallback sentinels in the engine."""
    src = inspect.getsource(di)
    assert f"else {bad_sentinel}" not in src
    assert f", {bad_sentinel})" not in src


@pytest.mark.parametrize("param_name", ["preset", "scenario"])
@pytest.mark.parametrize(
    "raw_value,expected_key",
    [
        ("infra_solar_bess", "infra_solar_bess"),
        ("infra_solar_bess_downside", "infra_solar_bess_downside"),
        ("solar_bess", "infra_solar_bess"),
        ("50mw_solar_bess", "infra_solar_bess"),
    ],
)
def test_infra_presets_hydrate_and_bypass_mining_template(param_name, raw_value, expected_key):
    """Infra presets must map cleanly and lock out Guided Junior Mining Template Mode."""
    state = {"guided_mining_template_mode": True}
    chosen = hydrate_startup_state({param_name: raw_value}, state)

    assert chosen == expected_key
    assert state["selected_preset_key"] == expected_key
    assert state["guided_mining_template_mode"] is False
    assert state["audience_view"] == "Lender / Credit"
    assert state["_startup_hydrated"] is True


def test_unknown_preset_falls_back_safely():
    """Unrecognized query params should fall back safely instead of raising."""
    state = {}
    chosen = hydrate_startup_state({"preset": "nonexistent_preset"}, state)
    assert chosen == "junior_mining"
    assert state["selected_preset_key"] == "junior_mining"


def test_startup_hydration_switches_changed_deep_link():
    """A changed deep link must switch presets from stale startup state."""
    state = {"selected_preset_key": "infra_solar_bess_downside", "_startup_hydrated": True}
    chosen = hydrate_startup_state({"preset": "junior_mining"}, state)
    assert chosen == "junior_mining"


def test_app_collects_live_noi_widgets_and_share_permalink():
    """NOI widgets must feed state, analytics, and permalinks directly, including negatives."""
    app_source = Path("app.py").read_text()

    assert 'key=f"cf_text_{active_flow_preset_key}_{year}"' in app_source
    assert 'st.number_input(' in app_source
    assert 'format="%.2f"' in app_source
    assert 'st.session_state["cfs"] = list(active_live_cash_flows)' in app_source
    assert 'share_params["cfs"] = "|".join(f"{float(cf):.2f}" for cf in active_live_cash_flows)' in app_source
    assert 'key=f"cf_text_{year}"' not in app_source


def test_evaluate_bankability_zero_debt_service_returns_none():
    """Zero debt service must return min_dscr=None without crashing formatting or guards."""
    result = di.evaluate_bankability(
        npv=1_000_000.0,
        irr=0.18,
        hurdle_rate=0.10,
        loan_amount=0.0,
        total_initial_outlay=5_000_000.0,
        cash_flows=[2_000_000.0, 2_000_000.0, 2_000_000.0],
        debt_schedule=[0.0, 0.0, 0.0],
        interest_rate=0.0,
    )
    assert result["min_dscr"] is None


def test_evaluate_bankability_none_dscr_with_senior_debt_returns_na():
    """Positive debt with no positive debt-covered CFs must not compare or format None."""
    result = di.evaluate_bankability(
        npv=-1_000_000.0,
        irr=-0.05,
        hurdle_rate=0.10,
        loan_amount=5_000_000.0,
        total_initial_outlay=6_000_000.0,
        cash_flows=[0.0, 0.0, 0.0],
        debt_schedule=[500_000.0, 500_000.0, 500_000.0],
        interest_rate=0.08,
    )
    assert result["min_dscr"] is None
    assert any("**N/A**" in reason for reason in result["reasons_fail"])


def test_evaluate_bankability_rejects_nonfinite_metrics():
    """NaN/inf valuation and coverage values must render and branch as N/A."""
    result = di.evaluate_bankability(
        npv=float("inf"),
        irr=float("nan"),
        hurdle_rate=0.10,
        loan_amount=5_000_000.0,
        total_initial_outlay=6_000_000.0,
        cash_flows=[float("inf"), 1_000_000.0],
        debt_schedule=[500_000.0, 500_000.0],
        interest_rate=-2.0,
    )
    assert result["llcr"] is not None
    assert not pd.isna(result["min_dscr"]) or result["min_dscr"] is None
    assert any("N/A" in reason or "not available" in reason for reason in result["reasons_fail"])


def test_monte_carlo_no_debt_returns_nan_dscr_and_zero_breach():
    """All-equity Monte Carlo results must not produce NaN breach probabilities."""
    _, summary = di.run_monte_carlo(
        n_sims=25,
        use_mining_template=False,
        hurdle_rate=0.10,
        total_initial_outlay=1_000_000.0,
        debt_schedule=[0.0, 0.0],
        cash_flows=[500_000.0, 500_000.0],
    )
    assert pd.isna(summary["dscr_p10"])
    assert summary["prob_breach"] == 0.0


def test_downside_stress_matrix_handles_none_dscr():
    """The Downside Stress matrix must tolerate cash flows that produce no DSCR."""
    matrix = generate_three_case_matrix(
        use_mining_template=False,
        base_cash_flows=[0.0, 0.0, 0.0],
        total_initial_outlay=6_000_000.0,
        hurdle_rate=0.10,
        debt_schedule=[500_000.0, 500_000.0, 500_000.0],
        loan_amount=5_000_000.0,
        interest_rate=0.08,
    )
    downside = matrix.loc[matrix["Scenario"] == "Downside Stress"].iloc[0]
    assert pd.isna(downside["Min DSCR"])


def test_tornado_zero_shock_matches_base_npv():
    """With shock_pct=0.0, tornado sensitivity outputs must not drift from base_npv."""
    # Exact NPV of [-5M, 1.5M * 5] discounted at 10%
    base_npv = -5_000_000.0 + sum(1_500_000.0 / (1.10 ** t) for t in range(1, 6))
    result = di.run_tornado_analysis(
        use_mining_template=False,
        base_npv=base_npv,
        base_irr=0.18,
        hurdle_rate=0.10,
        cash_flows=[1_500_000.0] * 5,
        total_initial_outlay=5_000_000.0,
        debt_schedule=[0.0] * 5,
        shock_pct=0.0,
    )
    assert result is not None
    # Handle DataFrame or list-of-dicts return shapes
    if hasattr(result, "to_dict"):
        rows = result.to_dict(orient="records")
    else:
        rows = list(result)
    assert len(rows) > 0
    for row in rows:
        for k, v in row.items():
            if "npv" in str(k).lower() and isinstance(v, (int, float)):
                assert abs(v - base_npv) < 1e-6 or abs(v) < 1e-6
