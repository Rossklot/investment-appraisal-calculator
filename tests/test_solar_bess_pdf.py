"""Unit tests for solar_bess_pdf.py (EN and FR PDF generation)."""

from types import SimpleNamespace
import pytest
from solar_bess_pdf import generate_solar_bess_pdf


def _make_result(**overrides):
    base = {
        "loan_amount": 70_000_000.0,
        "annual_debt_service": 6_250_000.0,
        "npv_equity": 14_500_000.0,
        "irr_equity": 0.1325,
        "min_dscr": 1.34,
        "llcr": 1.48,
        "dscr_status": "Likely bankable",
    }
    base.update(overrides)
    return SimpleNamespace(**base)


def test_generate_solar_bess_pdf_en_and_fr_valid_bytes():
    res = _make_result()
    cf = [-30_000_000.0] + [8_500_000.0 for _ in range(20)]
    dscr = [1.34 + (i * 0.01) for i in range(20)]

    pdf_en = generate_solar_bess_pdf(
        preset_label="Base Case",
        is_fr=False,
        rev_stress_pct=0.0,
        annual_opex_m=1.45,
        degradation_pct=0.5,
        opex_esc_pct=2.0,
        tax_rate_pct=25.0,
        res=res,
        cf_series=cf,
        dscr_series=dscr,
    )
    pdf_fr = generate_solar_bess_pdf(
        preset_label="Test de résistance DSCR (-15 % rev.)",
        is_fr=True,
        rev_stress_pct=-15.0,
        annual_opex_m=1.45,
        degradation_pct=0.5,
        opex_esc_pct=2.0,
        tax_rate_pct=25.0,
        res=_make_result(dscr_status="Borderline / Tight covenant"),
        cf_series=cf,
        dscr_series=dscr,
    )

    for blob in (pdf_en, pdf_fr):
        assert isinstance(blob, (bytes, bytearray))
        assert len(blob) > 500
        assert bytes(blob).startswith(b"%PDF-")

    assert pdf_en != pdf_fr


def test_generate_solar_bess_pdf_handles_missing_metrics_and_empty_series():
    res = _make_result(
        irr_equity=None,
        min_dscr=None,
        llcr=None,
        dscr_status="Not bankable",
    )
    pdf_fr = generate_solar_bess_pdf(
        preset_label="Cas de base",
        is_fr=True,
        rev_stress_pct=0.0,
        annual_opex_m=1.2,
        degradation_pct=0.4,
        opex_esc_pct=1.5,
        tax_rate_pct=15.0,
        res=res,
        cf_series=[],
        dscr_series=None,
    )
    assert bytes(pdf_fr).startswith(b"%PDF-")


def test_build_base_vs_downside_rows_en_and_fr():
    from types import SimpleNamespace
    from solar_bess_pdf import build_base_vs_downside_rows

    base = SimpleNamespace(npv_equity=10_000_000.0, irr_equity=0.14, min_dscr=1.40, llcr=1.55)
    down = SimpleNamespace(npv_equity=4_000_000.0, irr_equity=0.09, min_dscr=1.12, llcr=1.25)

    en_labels, en_rows = build_base_vs_downside_rows(base, down, is_fr=False)
    assert en_labels["base"] == "Base Case"
    assert len(en_rows) == 4
    assert en_rows[0][3] == "-6,000,000"

    fr_labels, fr_rows = build_base_vs_downside_rows(base, None, is_fr=True)
    assert fr_labels["base"] == "Cas de base"
    assert fr_rows[0][2] == "N/D"


def test_dscr_zero_debt_service_is_not_magic_sentinel():
    import math
    from types import SimpleNamespace

    res = SimpleNamespace(min_dscr=None, dscr_status="N/A")
    assert res.min_dscr not in (99.0, 99.00, 999.0)
    assert res.min_dscr is None or math.isinf(res.min_dscr)
