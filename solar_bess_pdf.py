"""Pure-Python bilingual (EN/FR) Executive PDF generator for the 50 MW Solar + BESS view."""

from __future__ import annotations

from datetime import date
from io import BytesIO
from typing import Any, List, Optional


def _safe_ascii(text: str) -> str:
    """Ensure Latin-1 safety for built-in FPDF core fonts."""
    return (
        text.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "*")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


def generate_solar_bess_pdf(
    *,
    preset_label: str,
    is_fr: bool,
    rev_stress_pct: float,
    annual_opex_m: float,
    degradation_pct: float,
    opex_esc_pct: float,
    tax_rate_pct: float,
    res: Any,
    cf_series: Optional[List[float]],
    dscr_series: Optional[List[float]],
) -> bytes:
    def _t(en: str, fr: str) -> str:
        return fr if is_fr else en

    title = _t(
        "50 MW / 100 MWh Solar + BESS - Executive Summary",
        "Solaire 50 MW / 100 MWh + BESS - Resume Executif",
    )
    irr_str = f"{res.irr_equity * 100:.2f}%" if res.irr_equity is not None else _t("N/A", "S.O.")
    min_dscr_str = f"{res.min_dscr:.2f}x" if res.min_dscr is not None else _t("N/A", "S.O.")
    llcr_str = f"{res.llcr:.2f}x" if res.llcr is not None else _t("N/A", "S.O.")

    status_map_fr = {
        "Likely bankable": "Probablement bancable",
        "Not bankable": "Non bancable",
    }
    status_str = res.dscr_status
    if is_fr:
        if status_str in status_map_fr:
            status_str = status_map_fr[status_str]
        elif status_str.startswith("Borderline"):
            status_str = "Limite / Necessite un coussin de covenant"

    assumptions = [
        (_t("Revenue Stress", "Variation des revenus"), f"{rev_stress_pct:+.0f}%"),
        (_t("Year 1 OpEx", "OpEx Annee 1"), f"${annual_opex_m:.2f}M"),
        (_t("Annual Degradation", "Degradation annuelle"), f"{degradation_pct:.1f}%"),
        (_t("OpEx Escalation", "Indexation OpEx"), f"{opex_esc_pct:.2f}%/yr"),
        (_t("Corporate Tax Rate", "Taux d'imposition"), f"{tax_rate_pct:.1f}%"),
    ]

    kpis = [
        (_t("Senior Debt (70%)", "Dette senior (70 %)"), f"${res.loan_amount:,.0f}"),
        (_t("Annual Debt Service", "Service de la dette annuel"), f"${res.annual_debt_service:,.0f}"),
        (_t("Equity NPV (10.5%)", "VAN Fonds Propres (10,5 %)"), f"${res.npv_equity:,.0f}"),
        (_t("Equity IRR", "TRI Fonds Propres"), irr_str),
        (_t("Min DSCR", "DSCR min."), min_dscr_str),
        ("LLCR", llcr_str),
        (_t("Bankability Status", "Statut de bancabilite"), status_str),
    ]

    # Build normalized Years 0..N table rows
    max_len = max(len(cf_series or []), (len(dscr_series or []) + 1) if dscr_series else 0)
    rows = []
    for y in range(max_len):
        cf_val = cf_series[y] if cf_series and y < len(cf_series) else None
        dscr_val = dscr_series[y - 1] if (dscr_series and y > 0 and (y - 1) < len(dscr_series)) else None
        rows.append(
            (
                str(y),
                f"${cf_val:,.0f}" if cf_val is not None else "-",
                f"{dscr_val:.2f}x" if dscr_val is not None else "-",
                "1.20x" if y > 0 else "-",
            )
        )

    # Prefer FPDF if installed
    try:
        from fpdf import FPDF

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=12)
        pdf.add_page()

        pdf.set_font("Helvetica", "B", 15)
        pdf.cell(0, 10, _safe_ascii(title), ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 6, _safe_ascii(f"{_t('Scenario', 'Scenario')}: {preset_label}  |  {_t('Date', 'Date')}: {date.today().isoformat()}"), ln=True)
        pdf.ln(4)

        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, _safe_ascii(_t("Key Input Assumptions", "Hypotheses cles")), ln=True)
        pdf.set_font("Helvetica", "", 10)
        for label, val in assumptions:
            pdf.cell(80, 6, _safe_ascii(label), border=0)
            pdf.cell(0, 6, _safe_ascii(val), ln=True, border=0)
        pdf.ln(4)

        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, _safe_ascii(_t("Executive KPIs & Bankability", "Indicateurs cles et bancabilite")), ln=True)
        pdf.set_font("Helvetica", "", 10)
        for label, val in kpis:
            pdf.cell(80, 6, _safe_ascii(label), border=1)
            pdf.cell(0, 6, _safe_ascii(val), ln=True, border=1)
        pdf.ln(5)

        if rows:
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, _safe_ascii(_t("Annual Equity Cash Flow & DSCR", "Flux annuels Fonds Propres et DSCR")), ln=True)
            pdf.set_font("Helvetica", "B", 9)
            col_w = [20, 65, 45, 45]
            headers = [
                _t("Year", "Annee"),
                _t("Equity Cash Flow ($)", "Flux Fonds Propres ($)"),
                "DSCR (x)",
                _t("Covenant (1.20x)", "Covenant (1,20x)"),
            ]
            for w, h in zip(col_w, headers):
                pdf.cell(w, 7, _safe_ascii(h), border=1, align="C")
            pdf.ln()

            pdf.set_font("Helvetica", "", 9)
            for r in rows:
                for w, cell_val in zip(col_w, r):
                    pdf.cell(w, 6, _safe_ascii(cell_val), border=1, align="R" if cell_val != r[0] else "C")
                pdf.ln()

        out = pdf.output(dest="S")
        return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")
    except ImportError:
        pass

    # Fallback to ReportLab if FPDF is not installed
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=title)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(title, styles["Title"]),
        Paragraph(f"{_t('Scenario', 'Scenario')}: {preset_label} | {_t('Date', 'Date')}: {date.today().isoformat()}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph(_t("Key Input Assumptions", "Hypotheses cles"), styles["Heading2"]),
        Table([[k, v] for k, v in assumptions], colWidths=[200, 150]),
        Spacer(1, 12),
        Paragraph(_t("Executive KPIs & Bankability", "Indicateurs cles et bancabilite"), styles["Heading2"]),
    ]

    kpi_table = Table([[k, v] for k, v in kpis], colWidths=[200, 220])
    kpi_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ]
        )
    )
    story.append(kpi_table)

    if rows:
        story.append(Spacer(1, 12))
        story.append(Paragraph(_t("Annual Equity Cash Flow & DSCR", "Flux annuels Fonds Propres et DSCR"), styles["Heading2"]))
        header_row = [
            _t("Year", "Annee"),
            _t("Equity Cash Flow ($)", "Flux Fonds Propres ($)"),
            "DSCR (x)",
            _t("Covenant (1.20x)", "Covenant (1,20x)"),
        ]
        cf_table = Table([header_row] + [list(r) for r in rows], colWidths=[50, 150, 90, 90])
        cf_table.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ]
            )
        )
        story.append(cf_table)

    doc.build(story)
    return buf.getvalue()


def build_base_vs_downside_rows(base_res, downside_res=None, is_fr=False):
    """Build EN/FR comparison rows for Base Case vs. Downside (-15% Rev)."""
    labels = {
        "metric": "Indicateur" if is_fr else "Metric",
        "base": "Cas de base" if is_fr else "Base Case",
        "downside": "Scénario défavorable (-15 % rev.)" if is_fr else "Downside (-15% Rev)",
        "delta": "Écart" if is_fr else "Delta",
        "npv": "VAN capitaux propres" if is_fr else "Equity NPV",
        "irr": "TRI capitaux propres" if is_fr else "Equity IRR",
        "dscr": "DSCR min." if is_fr else "Min. DSCR",
        "llcr": "LLCR" if is_fr else "LLCR",
        "na": "N/D" if is_fr else "N/A",
    }
    fields = [
        ("npv_equity", labels["npv"], "currency"),
        ("irr_equity", labels["irr"], "pct"),
        ("min_dscr", labels["dscr"], "mult"),
        ("llcr", labels["llcr"], "mult"),
    ]
    rows = []
    for attr, title, kind in fields:
        b_val = getattr(base_res, attr, None)
        d_val = getattr(downside_res, attr, None) if downside_res is not None else None
        if isinstance(b_val, (int, float)) and isinstance(d_val, (int, float)):
            diff = d_val - b_val
            if kind == "pct":
                delta_str = f"{diff * 100:+.2f} pp"
            elif kind == "mult":
                delta_str = f"{diff:+.2f}x"
            else:
                delta_str = f"{diff:+,.0f}"
        else:
            delta_str = labels["na"]
        fmt = lambda v: labels["na"] if not isinstance(v, (int, float)) else (f"{v * 100:.2f}%" if kind == "pct" else (f"{v:.2f}x" if kind == "mult" else f"{v:,.0f}"))
        rows.append((title, fmt(b_val), fmt(d_val), delta_str))
    return labels, rows
