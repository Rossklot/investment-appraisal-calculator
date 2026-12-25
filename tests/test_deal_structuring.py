import pytest
from deal_structuring import apply_royalty_and_tax_waterfall


def test_zero_tax_and_royalty_passes_through_cash_flows():
    cfs = [300.0, 400.0, 500.0]
    after_tax, df = apply_royalty_and_tax_waterfall(
        pre_tax_cash_flows=cfs,
        total_initial_outlay=1000.0,
        nsr_royalty_pct=0.0,
        corporate_tax_rate_pct=0.0,
        use_mining_template=False,
        mining_df=None,
        debt_schedule=None,
        tax_shield_interest=True,
    )
    assert after_tax == pytest.approx(cfs)
    assert len(df) == len(cfs)


def test_empty_cash_flows_handled():
    after_tax, df = apply_royalty_and_tax_waterfall(
        pre_tax_cash_flows=[],
        total_initial_outlay=0.0,
        nsr_royalty_pct=0.0,
        corporate_tax_rate_pct=25.0,
        use_mining_template=False,
        mining_df=None,
        debt_schedule=None,
        tax_shield_interest=True,
    )
    assert after_tax == []
    assert len(df) == 0


def test_positive_tax_and_royalty_reduce_cash_flows():
    cfs = [400.0, 400.0, 400.0]
    after_tax, _ = apply_royalty_and_tax_waterfall(
        pre_tax_cash_flows=cfs,
        total_initial_outlay=1000.0,
        nsr_royalty_pct=2.0,
        corporate_tax_rate_pct=25.0,
        use_mining_template=False,
        mining_df=None,
        debt_schedule=None,
        tax_shield_interest=True,
    )
    assert all(a < b for a, b in zip(after_tax, cfs))
