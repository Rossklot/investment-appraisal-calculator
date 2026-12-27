from dataclasses import dataclass
from typing import List, Optional
import numpy_financial as npf


@dataclass(frozen=True)
class SolarBessInputs:
    capex: float = 65_000_000.0          # Total project CapEx (USD)
    debt_ratio: float = 0.70             # 70% senior debt
    debt_rate: float = 0.065             # 6.50% annual interest
    debt_tenor_years: int = 18           # 18-year amortization
    debt_fee_pct: float = 0.0125         # 1.25% upfront financing fee
    hurdle_rate: float = 0.105           # 10.50% equity discount rate
    project_life_years: int = 20         # 20-year PPA life
    annual_revenue_y1: float = 8_400_000.0
    annual_opex_y1: float = 1_550_000.0
    degradation_rate: float = 0.005      # 0.50%/yr output degradation
    opex_escalation: float = 0.02        # 2.00%/yr O&M escalation
    tax_rate: float = 0.265              # 26.50% corporate tax
    revenue_stress_pct: float = 0.0      # e.g., -0.15 for downside stress


@dataclass(frozen=True)
class SolarBessResult:
    loan_amount: float
    equity_amount: float
    annual_debt_service: float
    npv_equity: float
    irr_equity: Optional[float]
    min_dscr: Optional[float]
    llcr: Optional[float]
    dscr_status: str                     # "Likely bankable" | "Borderline" | "Not bankable"
    cash_flows_equity: List[float]
    dscr_by_year: List[Optional[float]]


def _calc_dscr(cfads: float, debt_service: float) -> Optional[float]:
    if debt_service <= 0:
        return None
    return cfads / debt_service


def run_solar_bess_model(inputs: SolarBessInputs) -> SolarBessResult:
    loan = inputs.capex * inputs.debt_ratio
    equity = inputs.capex * (1.0 - inputs.debt_ratio)
    financing_fee = loan * inputs.debt_fee_pct
    net_equity_outlay = equity + financing_fee

    annual_ds = (
        float(-npf.pmt(inputs.debt_rate, inputs.debt_tenor_years, loan))
        if loan > 0 and inputs.debt_tenor_years > 0
        else 0.0
    )

    cf_equity: List[float] = [-net_equity_outlay]
    cfads_list: List[float] = []
    dscr_list: List[Optional[float]] = []

    remaining_debt = loan
    for yr in range(1, inputs.project_life_years + 1):
        rev = (
            inputs.annual_revenue_y1
            * (1.0 + inputs.revenue_stress_pct)
            * ((1.0 - inputs.degradation_rate) ** (yr - 1))
        )
        opex = inputs.annual_opex_y1 * ((1.0 + inputs.opex_escalation) ** (yr - 1))
        ebitda = rev - opex

        ds = annual_ds if yr <= inputs.debt_tenor_years else 0.0
        interest = remaining_debt * inputs.debt_rate if yr <= inputs.debt_tenor_years else 0.0
        principal = max(0.0, ds - interest)
        remaining_debt = max(0.0, remaining_debt - principal)

        # Straight-line depreciation over project life for simplified tax shield
        depreciation = inputs.capex / inputs.project_life_years
        taxable_income = max(0.0, ebitda - depreciation - interest)
        taxes = taxable_income * inputs.tax_rate

        cfads = ebitda - taxes
        cfads_list.append(cfads)
        dscr_list.append(_calc_dscr(cfads, ds))
        cf_equity.append(cfads - ds)

    npv_eq = float(npf.npv(inputs.hurdle_rate, cf_equity))
    raw_irr = npf.irr(cf_equity)
    irr_eq = float(raw_irr) if raw_irr is not None and raw_irr == raw_irr else None

    valid_dscrs = [d for d in dscr_list if d is not None]
    min_dscr = min(valid_dscrs) if valid_dscrs else None

    # LLCR = PV of CFADS over debt tenor / initial loan
    cfads_debt_period = cfads_list[: inputs.debt_tenor_years]
    pv_cfads = (
        float(npf.npv(inputs.debt_rate, [0.0] + cfads_debt_period))
        if cfads_debt_period
        else 0.0
    )
    llcr = (pv_cfads / loan) if loan > 0 else None

    if min_dscr is None:
        status = "No debt service"
    elif min_dscr >= 1.25:
        status = "Likely bankable"
    elif min_dscr >= 1.05:
        status = "Borderline / Needs covenant cushion"
    else:
        status = "Not bankable"

    return SolarBessResult(
        loan_amount=loan,
        equity_amount=equity,
        annual_debt_service=annual_ds,
        npv_equity=npv_eq,
        irr_equity=irr_eq,
        min_dscr=min_dscr,
        llcr=llcr,
        dscr_status=status,
        cash_flows_equity=cf_equity,
        dscr_by_year=dscr_list,
    )
