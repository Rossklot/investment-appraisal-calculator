import math
import pytest
from presets import PRESETS


def pmt(rate: float, nper: int, pv: float) -> float:
    """Level payment (positive magnitude) for amortizing debt `pv` over `nper` periods."""
    if pv == 0.0 or nper <= 0:
        return 0.0
    if rate == 0.0:
        return pv / nper
    factor = (1.0 + rate) ** nper
    return pv * (rate * factor) / (factor - 1.0)


def npv(rate: float, cash_flows: list[float]) -> float:
    return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cash_flows))


def irr(cash_flows: list[float]) -> float:
    """Bisection IRR solver for standard sign-change cash-flow series."""
    lo, hi = -0.95, 2.0
    f_lo, f_hi = npv(lo, cash_flows), npv(hi, cash_flows)
    assert f_lo * f_hi < 0, "Cash flows must bracket a single IRR in (-0.95, 2.0)"
    for _ in range(120):
        mid = 0.5 * (lo + hi)
        f_mid = npv(mid, cash_flows)
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return 0.5 * (lo + hi)


def dscr(cash_available_for_debt_service: float, debt_service: float) -> float:
    if debt_service == 0.0:
        return math.inf
    return cash_available_for_debt_service / debt_service


def test_zero_debt_boundary_and_npv_irr_identity():
    cfs = [-100.0, 110.0]
    hurdle = 0.10

    assert pmt(0.075, 10, 0.0) == 0.0
    assert dscr(110.0, 0.0) == math.inf
    assert npv(hurdle, cfs) == pytest.approx(0.0, abs=1e-9)
    assert irr(cfs) == pytest.approx(hurdle, abs=1e-6)


@pytest.mark.parametrize("preset_key", ["infra_solar_bess", "infra_solar_bess_downside"])
def test_solar_bess_presets_metrics(preset_key):
    p = PRESETS[preset_key]
    rate = p["rate"] / 100.0
    term = int(p["term"])
    loan = float(p["loan"])
    hurdle = p["hurdle"] / 100.0
    cfs = [float(x) for x in p["cfs"]]

    payment = pmt(rate, term, loan)
    assert payment > 0.0

    pv_factor = (1.0 - (1.0 + rate) ** (-term)) / rate
    assert payment * pv_factor == pytest.approx(loan, rel=1e-6)

    r_irr = irr(cfs)
    assert npv(r_irr, cfs) == pytest.approx(0.0, abs=1e-2)
    assert npv(hurdle - 0.02, cfs) > npv(hurdle + 0.02, cfs)

    operating_cfs = [cf for cf in cfs if cf > 0]
    ratio = dscr(operating_cfs[0], payment)
    assert math.isfinite(ratio)
    assert ratio >= 1.0


def test_solar_bess_downside_tighter_than_base():
    base = PRESETS["infra_solar_bess"]
    down = PRESETS["infra_solar_bess_downside"]
    base_ratio = next(cf for cf in base["cfs"] if cf > 0) / pmt(
        base["rate"] / 100.0, int(base["term"]), float(base["loan"])
    )
    down_ratio = next(cf for cf in down["cfs"] if cf > 0) / pmt(
        down["rate"] / 100.0, int(down["term"]), float(down["loan"])
    )
    assert down_ratio < base_ratio
