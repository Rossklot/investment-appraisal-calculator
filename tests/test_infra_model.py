import math
from infra_model import SolarBessInputs, run_solar_bess_model


def test_solar_bess_base_vs_downside_monotonicity():
    base = run_solar_bess_model(SolarBessInputs(revenue_stress_pct=0.0))
    down = run_solar_bess_model(SolarBessInputs(revenue_stress_pct=-0.15))

    assert down.npv_equity < base.npv_equity
    assert down.min_dscr is not None and base.min_dscr is not None
    assert down.min_dscr < base.min_dscr
    assert down.llcr is not None and base.llcr is not None
    assert down.llcr < base.llcr


def test_no_magic_99_dscr_sentinel_on_zero_revenue():
    res = run_solar_bess_model(SolarBessInputs(annual_revenue_y1=0.0))

    assert res.annual_debt_service > 0
    assert res.min_dscr is not None
    assert res.min_dscr < 0  # True negative coverage, never 99.00x
    assert not math.isclose(res.min_dscr, 99.0)
    assert res.dscr_status == "Not bankable"


def test_no_debt_returns_none_dscr_and_llcr():
    res = run_solar_bess_model(SolarBessInputs(debt_ratio=0.0))

    assert res.annual_debt_service == 0.0
    assert res.min_dscr is None
    assert res.llcr is None
    assert res.dscr_status == "No debt service"


def test_cash_flow_length_matches_project_life():
    inputs = SolarBessInputs(project_life_years=20, debt_tenor_years=18)
    res = run_solar_bess_model(inputs)

    # Year 0 outlay + 20 operating years
    assert len(res.cash_flows_equity) == 21
    assert len(res.dscr_by_year) == 20
    # Debt years have numeric DSCR; post-debt years (19-20) are None
    assert all(d is not None for d in res.dscr_by_year[:18])
    assert all(d is None for d in res.dscr_by_year[18:])
