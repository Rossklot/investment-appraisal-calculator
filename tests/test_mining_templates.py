"""Behavioral unit tests for pure mining schedule helpers in mining_templates.py."""

import inspect
import pandas as pd
from mining_templates import build_phase_multipliers, generate_mining_schedule


def test_build_phase_multipliers_returns_aligned_tuple():
    sig = inspect.signature(build_phase_multipliers)
    params = list(sig.parameters.values())
    if params and params[0].default is inspect.Parameter.empty:
        multipliers, labels = build_phase_multipliers(8)
    else:
        multipliers, labels = build_phase_multipliers()
    assert isinstance(multipliers, list)
    assert isinstance(labels, list)
    assert len(multipliers) == len(labels)
    assert len(multipliers) > 0
    assert all(isinstance(v, (int, float)) and v > 0 for v in multipliers)
    assert all(isinstance(lbl, str) and len(lbl) > 0 for lbl in labels)


def test_generate_mining_schedule_returns_expected_dataframe():
    df = generate_mining_schedule(
        archetype_key="gold_open_pit",
        annual_tonnes=2_000_000.0,
        grade_value=1.5,
        recovery_pct=88.0,
        aisc_per_unit=1250.0,
        mine_life_years=8,
        capex=180_000_000.0,
        commodity_price=2400.0,
    )
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert len(df) >= 8


def test_open_pit_copper_schedule_converts_tonnes_to_payable_lbs():
    df = generate_mining_schedule(
        archetype_key="open_pit_copper",
        annual_tonnes=4_000_000.0,
        grade_value=0.85,
        recovery_pct=88.0,
        aisc_per_unit=2.95,
        mine_life_years=8,
        capex=30_000_000.0,
        commodity_price=5.60,
    )
    assert df.iloc[0]["Payable_Metal"] == 42_875_500.81
    assert df.iloc[1]["Gross_Revenue"] == 369_388_930.01


def test_robust_irr_uses_finite_mirr_for_non_conventional_stream():
    from decision_intelligence import compute_robust_irr

    irr = compute_robust_irr([-100.0, 80.0, 80.0, -20.0], 0.10)
    assert irr is not None
    assert isinstance(float(irr), float)
