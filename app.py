import io
import math
import urllib.parse

import numpy as np
import numpy_financial as npf
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from infra_model import SolarBessInputs, run_solar_bess_model
from deal_structuring import (
    apply_royalty_and_tax_waterfall,
    build_grace_period_debt_schedule,
)
from decision_intelligence import (
    compute_robust_irr,
    evaluate_bankability,
    run_monte_carlo,
    run_tornado_analysis,
)
from excel_deal_book import build_excel_deal_book
from mining_templates import (
    MINING_ARCHETYPES,
    generate_mining_schedule,
)
from presets import PRESETS, apply_preset_to_state
from priority4_differentiators import (
    JURISDICTION_PRESETS,
    apply_reclamation_overlay,
    compute_fire_coast_bridge,
    evaluate_esg_bankability_overlay,
)
from scenario_comparison import (
    generate_three_case_matrix,
    make_snapshot_record,
    plot_scenario_comparison,
)


def _is_finite_number(value):
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


@st.cache_data(show_spinner=False)
def _run_solar_bess_cached(revenue_stress_pct, annual_opex_y1, degradation_rate, opex_escalation, tax_rate):
    return run_solar_bess_model(
        SolarBessInputs(
            revenue_stress_pct=revenue_stress_pct,
            annual_opex_y1=annual_opex_y1,
            degradation_rate=degradation_rate,
            opex_escalation=opex_escalation,
            tax_rate=tax_rate,
        )
    )


# Step 1: Translations Dictionary
TRANSLATIONS = {
    "EN": {
        "page_title": "Investment Appraisal Tool",
        "app_title": "💼 Business Investment & Loan Analysis",
        "app_caption": "⛏️ **Specialized for Junior Mining, Infrastructure, and Commercial Real Estate Valuation**",
        "preset_header": "🎯 Select Industry Preset",
        "select_preset": "Choose a scenario preset:",
        "select_currency": "Select Currency:",
        "loan_header": "1. Loan Setup",
        "loan_amount": "Loan Amount ($)",
        "loan_amount_help": "Total principal amount borrowed from the financial institution or lender.",
        "interest_rate": "Loan Interest Rate (%)",
        "interest_rate_help": "Annual nominal interest rate charged on the loan balance.",
        "loan_term": "Loan Term (Years)",
        "loan_term_help": "Duration of the loan repayment period in full years.",
        "discount_fee": "Loan Discount Fee (%)",
        "discount_fee_help": "Upfront fee or origination charge deducted by the bank at closing.",
        "metrics_header": "2. Investment Metrics",
        "initial_equity": "Initial Equity Outlay ($)",
        "initial_equity_help": "Direct cash out of pocket required upfront to sponsor or initiate the project.",
        "hurdle_rate": "Target Discount Rate / Hurdle Rate (%)",
        "hurdle_rate_help": "Minimum required rate of return desired by equity investors/board.",
        "support_title": "☕ Support My Work",
        "share_title": "🔗 Share This Model",
        "share_caption": "Copy this permalink to share your exact model configuration with clients or partners.",
        "feedback_text": "💬 Have feedback or feature ideas? Leave a comment on [GitHub](https://github.com/Rossklot/investment-appraisal-calculator/issues) or reach out directly!",
        "expected_cf": "Expected Cash Flows",
        "year_noi": "Year {} NOI ($)",
        "results_header": "Results & Performance",
        "annual_ds": "Annual Debt Service",
        "net_outlay": "Net Initial Outlay",
        "npv_label": "Net Present Value (NPV)",
        "irr_label": "Internal Rate of Return (IRR)",
        "advanced_setup": "⚙️ Advanced Financing & Compounding",
        "compounding_freq": "Compounding Frequency",
        "compounding_help": "Select compounding frequency for accurate lease, loan, or investment appraisal.",
        "eval_mode": "Evaluation Objective",
        "eval_help": "Switch between income-generating capital projects and cost-minimization procurement.",
        "mode_income": "Capital Investment (Income / NPV)",
        "mode_lease": "Equipment Lease vs. Buy (Cost Minimization)",
        "npc_label": "Net Present Cost (NPC)",
        "irr_na": "N/A (Cost Analysis)",
        "chart_title": "Annual Cash Flow vs. Loan Repayment",
        "org_name_label": "🏢 Organization Name for PDF Header:",
        "dl_pdf": "📄 Download Executive PDF Report",
        "dl_csv": "📥 Download Summary as CSV",
        "sensitivity_header": "NPV Sensitivity Analysis",
        "sensitivity_title": "NPV Sensitivity Across Discount Rates",
        "audit_title": "💎 Institutional Risk & DSCR Audit",
        "audit_caption": "Evaluate debt service safety buffers and revenue stress sensitivity across operational lifecycles.",
        "audit_expander": "📊 Debt Service Coverage & Sensitivity Matrix",
        "stress_inputs": "Live Stress Inputs",
        "rev_stress_label": "Revenue / Commodity Spot Price Stress (%)",
        "rev_stress_help": "Simulates market price shifts (e.g., Gold spot adjustments relative to baseline).",
        "cost_stress_label": "OPEX Cost Inflation Stress (%)",
        "cost_stress_help": "Simulates operational cost overruns or supply chain inflation.",
        "valuation_impact": "Valuation Impact",
        "stressed_npv_label": "Stressed NPV",
        "net_stress_shift": "Net Stress Shift",
        "covenant_status": "**Senior Debt Covenants Status:**",
        "dscr_success": "✅ Peak DSCR Protection: **{dscr:.2f}x** (Exceeds 1.30x Banking Standard)",
        "dscr_warning": "⚠️ Debt Coverage Tight: **{dscr:.2f}x** (Breaches 1.30x covenant buffer)",
        "dscr_error": "🚨 DSCR Deficit: **{dscr:.2f}x** (Requires Debt Service Reserve Fund drawdown)",
        "audit_note": "💡 **Institutional Audit Note:** Senior lenders require minimum Debt Service Coverage Ratios (DSCR) of **1.25x–1.35x**. This dynamic sensitivity module proves project solvency under adverse macro price movements.",
    },
    "FR": {
        "page_title": "Outil d'Évaluation des Investissements",
        "app_title": "💼 Analyse des Investissements et Emprunts",
        "app_caption": "⛏️ **Spécialisé pour le secteur minier, les infrastructures et l'immobilier commercial**",
        "preset_header": "🎯 Sélectionner un modèle sectoriel",
        "select_preset": "Choisir un scénario prédéfini :",
        "select_currency": "Sélectionner la devise :",
        "loan_header": "1. Configuration de l'Emprunt",
        "loan_amount": "Montant du prêt ($)",
        "loan_amount_help": "Montant total du capital emprunté auprès de l'institution financière.",
        "interest_rate": "Taux d'intérêt du prêt (%)",
        "interest_rate_help": "Taux d'intérêt nominal annuel appliqué au solde du prêt.",
        "loan_term": "Durée du prêt (Années)",
        "loan_term_help": "Durée de remboursement du prêt en années complètes.",
        "discount_fee": "Frais de dossier / d'émission (%)",
        "discount_fee_help": "Frais initiaux déduits par la banque lors de la clôture.",
        "metrics_header": "2. Indicateurs d'Investissement",
        "initial_equity": "Apport initial en fonds propres ($)",
        "initial_equity_help": "Capital initial nécessaire investi directement pour lancer le projet.",
        "hurdle_rate": "Taux d'actualisation / Taux de rentabilité exigé (%)",
        "hurdle_rate_help": "Taux de rendement minimal exigé par les investisseurs ou le conseil.",
        "support_title": "☕ Soutenir mon travail",
        "share_title": "🔗 Partager ce modèle",
        "share_caption": "Copiez ce lien permanent pour partager cette configuration exacte avec vos clients.",
        "feedback_text": "💬 Des commentaires ou idées ? Laissez un message sur [GitHub](https://github.com/Rossklot/investment-appraisal-calculator/issues) !",
        "expected_cf": "Flux de trésorerie prévus",
        "year_noi": "Année {} RNO ($)",
        "results_header": "Résultats & Performance",
        "annual_ds": "Service annuel de la dette",
        "net_outlay": "Investissement initial net",
        "npv_label": "Valeur Actuelle Nette (VAN)",
        "irr_label": "Taux de Rentabilité Interne (TRI)",
        "advanced_setup": "⚙️ Configuration avancée et capitalisation",
        "compounding_freq": "Fréquence de capitalisation",
        "compounding_help": "Sélectionnez la fréquence de capitalisation pour une évaluation précise du prêt, du bail ou de l'investissement.",
        "eval_mode": "Objectif d'évaluation",
        "eval_help": "Basculez entre les projets d'investissement générateurs de revenus et l'optimisation des coûts d'approvisionnement.",
        "mode_income": "Investissement en capital (Revenus / VAN)",
        "mode_lease": "Location d'équipement vs Achat (Minimisation des coûts)",
        "npc_label": "Coût Net Présent (NPC)",
        "irr_na": "N/D (Analyse de coûts)",
        "chart_title": "Flux de trésorerie annuels vs Remboursement de la dette",
        "org_name_label": "🏢 Nom de l'organisation pour l'en-tête PDF :",
        "dl_pdf": "📄 Télécharger le rapport PDF",
        "dl_csv": "📥 Télécharger le résumé CSV",
        "sensitivity_header": "Analyse de Sensibilité de la VAN",
        "sensitivity_title": "Sensibilité de la VAN selon le taux d'actualisation",
        "audit_title": "💎 Audit du Risque Institutionnel et du DSCR",
        "audit_caption": "Évaluer les coussins de sécurité du service de la dette et la sensibilité aux tensions de revenus.",
        "audit_expander": "📊 Couverture du Service de la Dette et Matrice de Sensibilité",
        "stress_inputs": "Données de Stress en Direct",
        "rev_stress_label": "Stress sur Revenus / Prix du Marché (%)",
        "rev_stress_help": "Simule les variations de prix du marché (ex. ajustements du cours de l'or par rapport à la base).",
        "cost_stress_label": "Inflation des Coûts d'Exploitation (%)",
        "cost_stress_help": "Simule les dépassements de coûts d'exploitation ou l'inflation de la chaîne d'approvisionnement.",
        "valuation_impact": "Impact sur la Valorisation",
        "stressed_npv_label": "VAN Sous Stress",
        "net_stress_shift": "Variation Nette de Stress",
        "covenant_status": "**Statut des Engagements de la Dette Senior:**",
        "dscr_success": "✅ Protection DSCR Maximale: **{dscr:.2f}x** (Dépasse la norme bancaire de 1,30x)",
        "dscr_warning": "⚠️ Couverture de Dette Tendue: **{dscr:.2f}x** (En dessous du coussin de 1,30x)",
        "dscr_error": "🚨 Déficit de DSCR: **{dscr:.2f}x** (Nécessite le tirage du fonds de réserve pour la dette)",
        "audit_note": "💡 **Note d'Audit Institutionnel:** Les prêteurs seniors exigent des ratios minimaux de couverture du service de la dette (DSCR) de **1,25x à 1,35x**. Ce module dynamique démontre la solvabilité du projet lors de mouvements macroéconomiques défavorables.",
    },
}


def parse_number(val_str, default=0.0):
    try:
        clean_str = str(val_str).replace(",", "").replace("$", "").strip()
        return float(clean_str)
    except (ValueError, TypeError):
        return float(default)


def get_qp_float(qp_dict, param_name, fallback):
    try:
        return float(qp_dict.get(param_name, fallback))
    except (ValueError, TypeError):
        return float(fallback)


def apply_solar_bess_mining_zeroes(preset_key: str, state: dict) -> None:
    """Zero only the 4 mining parameter values when infra_solar_bess is active."""
    if preset_key != "infra_solar_bess":
        return
    for k in ("mining_grade", "mining_tonnes", "mining_aisc", "mining_recovery"):
        if k in state:
            state[k] = 0.0


def _append_institutional_reportlab_sections(
    story,
    styles,
    currency_symbol="$",
    lang="EN",
    bankability_result=None,
    nsr_royalty_pct=0.0,
    corporate_tax_rate_pct=0.0,
    debt_grace_years=0,
    tax_waterfall_df=None,
    tornado_df=None,
    mc_stats=None,
    scenario_df=None,
):
    is_fr = str(lang).upper().startswith("FR")
    banner_style = ParagraphStyle(
        "InstitutionalBanner",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=12,
        spaceAfter=6,
    )
    note_style = ParagraphStyle(
        "InstitutionalNote",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6,
    )

    def _styled_table(data, col_widths):
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                    ("ALIGN", (0, 1), (0, -1), "LEFT"),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return tbl

    if isinstance(bankability_result, dict) and bankability_result:
        story.append(
            Paragraph(
                "1. Audit de bancabilité et clauses restrictives" if is_fr else "1. Bankability & Debt Covenant Audit",
                banner_style,
            )
        )
        min_dscr = bankability_result.get("min_dscr", float("nan"))
        avg_dscr = next(
            (bankability_result[k] for k in ("avg_dscr", "mean_dscr", "average_dscr") if k in bankability_result),
            float("nan"),
        )
        llcr = bankability_result.get("llcr", float("nan"))
        payback = bankability_result.get("payback_year", bankability_result.get("equity_payback", float("nan")))
        raw_status = str(bankability_result.get("status", "N/A"))
        data = [
            ["Indicateur de clause", "Valeur calculée", "Référence institutionnelle"]
            if is_fr
            else ["Covenant Metric", "Calculated Value", "Institutional Benchmark"],
            [
                "DSCR minimum" if is_fr else "Minimum DSCR",
                f"{min_dscr:.2f}x" if _is_finite_number(min_dscr) else "N/A",
                "Cible >= 1,25x - 1,35x" if is_fr else "Target >= 1.25x - 1.35x",
            ],
            [
                "DSCR moyen" if is_fr else "Average DSCR",
                f"{avg_dscr:.2f}x" if _is_finite_number(avg_dscr) else "N/A",
                "Couverture du service de la dette" if is_fr else "Debt service coverage over loan life",
            ],
            [
                "Ratio de couverture (LLCR)" if is_fr else "Loan Life Coverage Ratio (LLCR)",
                f"{llcr:.2f}x" if _is_finite_number(llcr) else "N/A",
                "Cible >= 1,40x" if is_fr else "Target >= 1.40x",
            ],
            [
                "Délai de récupération" if is_fr else "Equity Payback Period",
                f"{payback:.1f} ans" if _is_finite_number(payback) else "N/A",
                "Récupération des capitaux propres" if is_fr else "Time to recover initial equity",
            ],
            [
                "Évaluation globale" if is_fr else "Covenant Assessment",
                raw_status,
                "Analyse bancaire automatisée" if is_fr else "Automated lender screen",
            ],
        ]
        story.append(_styled_table(data, [185, 115, 240]))
        story.append(Spacer(1, 8))

    has_structuring = (nsr_royalty_pct > 0) or (corporate_tax_rate_pct > 0) or (debt_grace_years > 0)
    if has_structuring or (tax_waterfall_df is not None and not tax_waterfall_df.empty):
        story.append(
            Paragraph(
                "2. Redevances NSR, impôt des sociétés et différé de dette"
                if is_fr
                else "2. Royalty, Corporate Tax & Debt Grace Structuring",
                banner_style,
            )
        )
        story.append(
            Paragraph(
                f"<b>NSR Royalty:</b> {nsr_royalty_pct:.2f}% &nbsp;|&nbsp; "
                f"<b>Tax Rate:</b> {corporate_tax_rate_pct:.2f}% &nbsp;|&nbsp; "
                f"<b>Grace Period:</b> {int(debt_grace_years)} yr(s)",
                note_style,
            )
        )
        if tax_waterfall_df is not None and not tax_waterfall_df.empty:
            wf_data = [
                ["Année", "Flux avant impôt", "Redevance NSR", "Amortissement", "Impôt", "Flux après impôt"]
                if is_fr
                else ["Year", "Pre-Tax CF", "NSR Royalty", "Depr. Shield", "Corp. Tax", "After-Tax CF"]
            ]
            yr_prefix = "An" if is_fr else "Yr"
            for _, r in tax_waterfall_df.iterrows():
                nsr_v = 0.0 if abs(r["NSR Royalty"]) < 0.5 else r["NSR Royalty"]
                tax_v = 0.0 if abs(r["Corporate Tax"]) < 0.5 else r["Corporate Tax"]
                wf_data.append(
                    [
                        f"{yr_prefix} {int(r['Year'])}",
                        f"{currency_symbol}{r['Pre-Tax / Pre-Royalty CF']:,.0f}",
                        f"{currency_symbol}{nsr_v:,.0f}",
                        f"{currency_symbol}{r['Depreciation Shield']:,.0f}",
                        f"{currency_symbol}{tax_v:,.0f}",
                        f"{currency_symbol}{r['After-Tax Net CF']:,.0f}",
                    ]
                )
            story.append(_styled_table(wf_data, [50, 98, 98, 98, 98, 98]))
            story.append(Spacer(1, 8))

    if tornado_df is not None and not tornado_df.empty:
        story.append(
            Paragraph(
                "3. Facteurs clés de valeur (Analyse Tornado)" if is_fr else "3. Key Value Drivers (Tornado Sensitivity)",
                banner_style,
            )
        )
        t_data = [
            ["Paramètre du modèle", "VAN basse", "VAN haute", "Amplitude VAN"]
            if is_fr
            else ["Model Driver", "Downside NPV", "Upside NPV", "Total NPV Swing"]
        ]
        for _, r in tornado_df.head(6).iterrows():
            driver = str(r.get("Driver", r.iloc[0]))
            low_val = r.get("Low NPV", r.get("Downside_Delta", 0.0))
            high_val = r.get("High NPV", r.get("Upside_Delta", 0.0))
            swing = (
                abs(float(high_val) - float(low_val))
                if _is_finite_number(high_val) and _is_finite_number(low_val)
                else 0.0
            )
            t_data.append(
                [
                    driver,
                    f"{currency_symbol}{float(low_val):,.0f}",
                    f"{currency_symbol}{float(high_val):,.0f}",
                    f"{currency_symbol}{swing:,.0f}",
                ]
            )
        story.append(_styled_table(t_data, [180, 120, 120, 120]))
        story.append(Spacer(1, 8))

    if isinstance(mc_stats, dict) and mc_stats:
        story.append(
            Paragraph(
                "4. Analyse probabiliste des risques (Simulation Monte Carlo)"
                if is_fr
                else "4. Probabilistic Risk Analysis (Monte Carlo Simulation)",
                banner_style,
            )
        )
        p10 = mc_stats.get("npv_p10", float("nan"))
        p50 = mc_stats.get("npv_p50", float("nan"))
        p90 = mc_stats.get("npv_p90", float("nan"))
        prob_pos = mc_stats.get("prob_pos_npv", float("nan"))
        mc_data = [
            ["Simulation Percentile / Metric", "Simulated Outcome"],
            ["P10 Downside Case", f"{currency_symbol}{p10:,.0f}" if _is_finite_number(p10) else "N/A"],
            ["P50 Median Expected NPV", f"{currency_symbol}{p50:,.0f}" if _is_finite_number(p50) else "N/A"],
            ["P90 Upside Case", f"{currency_symbol}{p90:,.0f}" if _is_finite_number(p90) else "N/A"],
            ["Probability of Positive NPV (> 0)", f"{prob_pos:.1f}%" if _is_finite_number(prob_pos) else "N/A"],
        ]
        story.append(_styled_table(mc_data, [320, 220]))
        story.append(Spacer(1, 8))

    if scenario_df is not None and not scenario_df.empty:
        story.append(
            Paragraph(
                "5. Matrice comparative des scénarios" if is_fr else "5. Executive Scenario Comparison Matrix",
                banner_style,
            )
        )
        cols = list(scenario_df.columns[:5])
        col_w = int(540 / max(1, len(cols)))
        widths = [col_w] * len(cols)
        widths[0] = 540 - sum(widths[1:])
        s_data = [[str(c) for c in cols]]
        for _, r in scenario_df.iterrows():
            row_cells = []
            for c in cols:
                val = r[c]
                if isinstance(val, (int, float)) and pd.notna(val) and math.isfinite(float(val)):
                    row_cells.append(f"{val:.2f}%" if "IRR" in str(c) or "%" in str(c) else f"{currency_symbol}{val:,.0f}")
                else:
                    row_cells.append(str(val))
            s_data.append(row_cells)
        story.append(_styled_table(s_data, widths))


def generate_pdf_report(
    selected_scenario,
    npv,
    irr,
    annual_ds,
    net_outlay,
    hurdle_rate,
    t_dict,
    currency="$",
    company_name="Investment Appraisal Corp",
    bankability_result=None,
    nsr_royalty_pct=0.0,
    corporate_tax_rate_pct=0.0,
    debt_grace_years=0,
    tax_waterfall_df=None,
    tornado_df=None,
    mc_stats=None,
    scenario_df=None,
    lang="EN",
):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"<b>ORGANIZATION:</b> {company_name.upper()}", styles["Normal"]),
        Spacer(1, 6),
        Paragraph(f"Project Appraisal: {selected_scenario}", styles["Heading1"]),
        Spacer(1, 10),
    ]
    data = [
        ["Metric", "Value"],
        [t_dict["npv_label"], f"{currency}{npv:,.2f}" if _is_finite_number(npv) else "N/A"],
        [t_dict["irr_label"], f"{irr:.2f}%" if _is_finite_number(irr) else "N/A"],
        [t_dict["hurdle_rate"], f"{hurdle_rate:.2f}%"],
        [t_dict["net_outlay"], f"{currency}{net_outlay:,.2f}"],
        [t_dict["annual_ds"], f"{currency}{annual_ds:,.2f}"],
    ]
    table = Table(data, colWidths=[240, 210])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ]
        )
    )
    story.append(table)
    _append_institutional_reportlab_sections(
        story=story,
        styles=styles,
        currency_symbol=currency,
        lang=lang,
        bankability_result=bankability_result,
        nsr_royalty_pct=nsr_royalty_pct,
        corporate_tax_rate_pct=corporate_tax_rate_pct,
        debt_grace_years=debt_grace_years,
        tax_waterfall_df=tax_waterfall_df,
        tornado_df=tornado_df,
        mc_stats=mc_stats,
        scenario_df=scenario_df,
    )
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


st.set_page_config(page_title="Investment Appraisal Tool", layout="wide")
from startup_hydration import (
    hydrate_startup_state,
    resolve_archetype_key,
    resolve_preset_key,
    resolve_scenario_name,
)

selected_preset_key = hydrate_startup_state(
    st.query_params,
    st.session_state,
    apply_preset_fn=lambda preset_key, state: apply_preset_to_state(state, preset_key),
)

# Run ONCE before instantiating any sidebar or main-panel widgets
active_preset_key = selected_preset_key

def _t(en_text: str, fr_text: str) -> str:
    lang = st.session_state.get('lang', 'en') if hasattr(st, 'session_state') else 'en'
    return fr_text if str(lang).lower().startswith('fr') else en_text

def is_infra_preset(preset_key) -> bool:
    return bool(preset_key and str(preset_key).startswith("infra_"))


INFRA_PRESETS = {
    "infra_solar_bess": {
        "capex": 65_000_000.0,
        "annual_revenue": 8_400_000.0,
        "annual_opex": 1_550_000.0,
        "escalation_rate": 2.0,
        "project_life": 20,
        "debt_ratio": 70.0,
        "interest_rate": 5.75,
        "loan_term": 18,
        "salvage_value": 10_000_000.0,
    },

    "infra_solar_bess_downside": {
        "capex": 65_000_000.0,
        "annual_revenue": 7_392_000.0,
        "annual_opex": 1_937_500.0,
        "escalation_rate": 1.5,
        "project_life": 20,
        "debt_ratio": 70.0,
        "interest_rate": 7.50,
        "loan_term": 18,
        "salvage_value": 6_500_000.0,
    },
}

qp = st.query_params
if "lang" not in st.session_state:
    st.session_state["lang"] = "FR" if str(qp.get("lang", "en")).lower().startswith("fr") else "EN"

selected_lang = st.sidebar.selectbox(
    "🌐 Language / Langue",
    options=["EN", "FR"],
    index=0 if st.session_state["lang"] == "EN" else 1,
    format_func=lambda x: "English" if x == "EN" else "Français",
    key="lang_selector",
)
lang = selected_lang
st.session_state["lang"] = selected_lang
t = TRANSLATIONS[lang]

if "params_initialized" not in st.session_state:
    st.session_state["params_initialized"] = True

persona_mode = st.segmented_control(
    "Vue / Profil" if lang == "FR" else "Audience View",
    options=["Individual / Wealth", "Project / Mining", "Lender / Credit"],
    default=st.session_state.get("p45_persona_mode", "Project / Mining"),
    key="p45_persona_selector",
)
if persona_mode:
    st.session_state["p45_persona_mode"] = persona_mode
active_persona = st.session_state.get("p45_persona_mode", "Project / Mining")

p45_is_readonly = str(qp.get("readonly", "0")).strip().lower() in ("1", "true", "yes")
if p45_is_readonly:
    st.info(
        "🔒 **Mode Lecture Seule** — Vue verrouillée pour revue exécutive et export PDF/Excel."
        if lang == "FR"
        else "🔒 **Read-Only Partner / Lender Deal Room View** — Locked presentation view for executive review and PDF/Excel export."
    )
    st.markdown("<style>[data-testid='stSidebar'] {display: none;}</style>", unsafe_allow_html=True)

st.title(t["app_title"])
st.caption(t["app_caption"])

scenarios = {
    "👤 Custom / Individual Investor (Default)": {
        "loan_amount": 500000.0,
        "interest_rate": 6.5,
        "loan_term": 10,
        "discount_fee": 0.0,
        "equity": 50000.0,
        "hurdle": 8.0,
        "flows": [15000.0, 15000.0, 15000.0, 15000.0, 15000.0],
    },
    "⚡ 50 MW Solar + BESS (Base Case)": {
        "loan_amount": 45_500_000.0,
        "interest_rate": 5.75,
        "loan_term": 18,
        "discount_fee": 0.0,
        "equity": 19_500_000.0,
        "hurdle": 8.0,
        "is_mining": True,
    },
    "⚡ 50 MW Solar + BESS (DSCR Stress-Test)": {
        "loan_amount": 45_500_000.0,
        "interest_rate": 7.50,
        "loan_term": 18,
        "discount_fee": 0.0,
        "equity": 19_500_000.0,
        "hurdle": 8.0,
        "is_mining": True,
    },
    "⛏ Junior Gold Mining Project": {
        "loan_amount": 2500000.0,
        "interest_rate": 8.5,
        "loan_term": 7,
        "discount_fee": 2.0,
        "equity": 500000.0,
        "hurdle": 12.0,
        "flows": [800000.0, 950000.0, 1100000.0, 1000000.0, 850000.0],
        "is_mining": True,
    },
    "🏢 Commercial Real Estate": {
        "loan_amount": 1200000.0,
        "interest_rate": 6.0,
        "loan_term": 10,
        "discount_fee": 1.0,
        "equity": 300000.0,
        "hurdle": 7.5,
        "flows": [180000.0, 185000.0, 190000.0, 195000.0, 200000.0],
    },
    "🏗️ Infrastructure Project": {
        "loan_amount": 5000000.0,
        "interest_rate": 5.5,
        "loan_term": 15,
        "discount_fee": 1.5,
        "equity": 1000000.0,
        "hurdle": 6.5,
        "flows": [600000.0, 650000.0, 700000.0, 750000.0, 800000.0],
    },
}

currency_symbols = {"USD ($)": "$", "CAD (C$)": "C$", "EUR (€)": "€", "GBP (£)": "£", "AUD (A$)": "A$"}
scenario_keys = list(scenarios.keys())

st.sidebar.markdown(f"### {t['preset_header']}")
url_scenario_raw = qp.get("preset") or qp.get("scenario")
url_scenario_name = resolve_scenario_name(url_scenario_raw, default_name=selected_preset_key if selected_preset_key in scenarios else scenario_keys[0])
default_param = url_scenario_name if url_scenario_raw else qp.get("scenario", scenario_keys[0])
default_index = scenario_keys.index(default_param) if default_param in scenario_keys else 0
selected_preset_key = st.sidebar.selectbox(
    label=t["select_preset"],
    options=scenario_keys,
    index=default_index,
    key="preset_selectbox_unique",
)
selected_scenario = scenarios[selected_preset_key]

_is_solar_bess = (
    "50 MW Solar + BESS" in selected_preset_key
    or str(qp.get("preset", "")).strip() == "infra_solar_bess"
)
st.session_state["active_preset_key"] = "infra_solar_bess" if _is_solar_bess else selected_preset_key
apply_solar_bess_mining_zeroes(st.session_state["active_preset_key"], st.session_state)

curr_index = (
    list(currency_symbols.values()).index(qp.get("currency", "$"))
    if qp.get("currency", "$") in currency_symbols.values()
    else 0
)
selected_currency_label = st.sidebar.selectbox(
    t["select_currency"],
    list(currency_symbols.keys()),
    index=curr_index,
    key="currency_selectbox_unique",
)
currency_symbol = currency_symbols[selected_currency_label]

url_preset_key = resolve_preset_key(qp.get("preset") or qp.get("scenario"), default_preset="")
active_flow_preset_key = resolve_preset_key(selected_preset_key, default_preset="custom")
preset_defaults = PRESETS.get(active_flow_preset_key, {})
default_loan = get_qp_float(qp, "loan", preset_defaults.get("loan", selected_scenario.get("loan_amount", 500000.0)))
default_rate = get_qp_float(qp, "rate", preset_defaults.get("rate", selected_scenario.get("interest_rate", 6.5)))
default_term = get_qp_float(qp, "term", preset_defaults.get("term", selected_scenario.get("loan_term", 10.0)))
default_fee = get_qp_float(qp, "fee", preset_defaults.get("fee", selected_scenario.get("discount_fee", 0.0)))
default_equity = get_qp_float(qp, "equity", preset_defaults.get("equity", selected_scenario.get("equity", 50000.0)))
default_hurdle = get_qp_float(qp, "hurdle", preset_defaults.get("hurdle", selected_scenario.get("hurdle", 8.0)))
url_flows = preset_defaults.get("cfs", selected_scenario.get("flows", []))
raw_cfs = qp.get("cfs", "")
if raw_cfs and (not qp.get("preset") and not qp.get("scenario") or url_preset_key == active_flow_preset_key):
    url_flows = [parse_number(item, default=0.0) for item in str(raw_cfs).split("|")]

st.sidebar.header(t["loan_header"])
loan_amount = parse_number(
    st.sidebar.text_input(t["loan_amount"], value=f"{default_loan:,.2f}", help=t["loan_amount_help"], key="input_loan_amount_text"),
    default=default_loan,
)
interest_rate = st.sidebar.number_input(t["interest_rate"], value=default_rate, step=0.25, key="input_interest_rate") / 100
loan_term = st.sidebar.number_input(t["loan_term"], min_value=1.0, max_value=50.0, value=default_term, step=1.0, key="input_loan_term")
discount_fee_pct = st.sidebar.number_input(t["discount_fee"], value=default_fee, step=0.1, key="input_discount_fee") / 100

st.sidebar.header(t["metrics_header"])
initial_equity = parse_number(
    st.sidebar.text_input(t["initial_equity"], value=f"{default_equity:,.2f}", key="input_initial_equity_text"),
    default=default_equity,
)
hurdle_rate = st.sidebar.number_input(t["hurdle_rate"], value=default_hurdle, step=0.5, key="input_hurdle_rate") / 100

st.sidebar.markdown("---")
st.sidebar.subheader("🏛️ Royalty, Tax & Debt Grace")
nsr_royalty_pct = st.sidebar.slider("Redevance NSR (%)" if lang == "FR" else "NSR Royalty (%)", 0.0, 10.0, 0.0, 0.25)
corporate_tax_rate_pct = st.sidebar.slider("Taux d'impôt sur les sociétés (%)" if lang == "FR" else "Corporate Income Tax Rate (%)", 0.0, 45.0, 26.5, 0.5)
debt_grace_years = st.sidebar.number_input(
    "Différé de remboursement (Ans)" if lang == "FR" else "Debt Principal Grace Period (Years)",
    min_value=0,
    max_value=max(0, int(loan_term) - 1) if loan_term > 1 else 0,
    value=0,
    step=1,
)

with st.sidebar.expander(t["advanced_setup"]):
    compounding_freq = st.selectbox(t["compounding_freq"], ["Annual", "Semi-Annual", "Quarterly", "Monthly"], index=0)
    eval_mode = st.radio(t["eval_mode"], [t["mode_income"], t["mode_lease"]])

freq_map = {"Annual": 1, "Semi-Annual": 2, "Quarterly": 4, "Monthly": 12}
m = freq_map[compounding_freq]
periodic_rate = hurdle_rate / m

monthly_interest_rate = interest_rate / 12
total_months = int(loan_term * 12)
if loan_amount > 0 and monthly_interest_rate > 0:
    annual_debt_service = float(-npf.pmt(monthly_interest_rate, total_months, loan_amount) * 12)
elif loan_amount > 0:
    annual_debt_service = float(loan_amount / max(1, loan_term))
else:
    annual_debt_service = 0.0

_is_mining_preset = bool(selected_scenario.get("is_mining", False))
url_archetype = resolve_archetype_key(qp.get("archetype"))
url_preset_key = resolve_preset_key(qp.get("preset") or qp.get("scenario"), default_preset="custom")
if url_archetype:
    _is_mining_preset = True
elif url_preset_key.startswith("infra_"):
    _is_mining_preset = False
if "DSCR Stress-Test" in selected_preset_key:
    active_preset_key = "infra_solar_bess_downside"
elif "50 MW Solar + BESS" in selected_preset_key:
    active_preset_key = "infra_solar_bess_base"
else:
    active_preset_key = selected_preset_key

if is_infra_preset(active_preset_key):
    import dataclasses
    import pandas as pd

    is_fr = str(globals().get("selected_lang", "en")).lower().startswith("fr")
    default_stress = -15 if active_preset_key == "infra_solar_bess_downside" else 0

    def _t(en_text: str, fr_text: str) -> str:
        return fr_text if is_fr else en_text

    st.subheader(
        _t(
            "50 MW / 100 MWh Solar + BESS — Project Finance View",
            "Solaire 50 MW / 100 MWh + BESS — Vue Financement de Projet",
        )
    )

    # Interactive sliders mapped directly to SolarBessInputs fields
    with st.expander(
        _t("Adjust Key Assumptions (Live Stress Test)", "Ajuster les hypothèses clés (Test de résistance en direct)"),
        expanded=True,
    ):
        s1, s2 = st.columns(2)
        with s1:
            rev_stress_pct = st.slider(
                _t("Revenue Stress (%)", "Variation des revenus (%)"),
                min_value=-40,
                max_value=20,
                value=default_stress,
                step=1,
                key=f"infra_rev_stress_{active_preset_key}",
            )
            annual_opex_m = st.slider(
                _t("Year 1 OpEx ($M)", "OpEx Année 1 (M$)"),
                min_value=0.50,
                max_value=3.00,
                value=1.55,
                step=0.05,
                key=f"infra_opex_{active_preset_key}",
            )
            degradation_pct = st.slider(
                _t("Annual Degradation (%)", "Dégradation annuelle (%)"),
                min_value=0.0,
                max_value=2.0,
                value=0.5,
                step=0.1,
                key=f"infra_degrad_{active_preset_key}",
            )
        with s2:
            opex_esc_pct = st.slider(
                _t("OpEx Escalation (%/yr)", "Indexation OpEx (%/an)"),
                min_value=0.0,
                max_value=5.0,
                value=2.0,
                step=0.25,
                key=f"infra_opex_esc_{active_preset_key}",
            )
            tax_rate_pct = st.slider(
                _t("Corporate Tax Rate (%)", "Taux d'imposition (%)"),
                min_value=0.0,
                max_value=40.0,
                value=26.5,
                step=0.5,
                key=f"infra_tax_{active_preset_key}",
            )

    res = _run_solar_bess_cached(
        rev_stress_pct / 100.0,
        annual_opex_m * 1_000_000.0,
        degradation_pct / 100.0,
        opex_esc_pct / 100.0,
        tax_rate_pct / 100.0,
    )

    # Top KPI row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric(
            _t("Senior Debt (70%)", "Dette senior (70 %)"),
            f"${res.loan_amount:,.0f}",
        )
    with c2:
        st.metric(
            _t("Annual Debt Service", "Service de la dette annuel"),
            f"${res.annual_debt_service:,.0f}",
        )
    with c3:
        st.metric(
            _t("Equity NPV (10.5%)", "VAN Fonds Propres (10,5 %)"),
            f"${res.npv_equity:,.0f}",
        )
    with c4:
        irr_label = f"{res.irr_equity * 100:.2f}%" if res.irr_equity is not None else _t("N/A", "S.O.")
        st.metric(_t("Equity IRR", "TRI Fonds Propres"), irr_label)

    # Covenant / Bankability row
    b1, b2, b3 = st.columns(3)
    with b1:
        status_map_fr = {
            "Likely bankable": "Probablement bancable",
            "Not bankable": "Non bancable",
        }
        status_text = res.dscr_status
        if is_fr:
            if status_text in status_map_fr:
                status_text = status_map_fr[status_text]
            elif status_text.startswith("Borderline"):
                status_text = "Limite / Nécessite un coussin de covenant"

        if res.dscr_status == "Likely bankable":
            st.success(status_text)
        elif res.dscr_status.startswith("Borderline"):
            st.warning(status_text)
        else:
            st.error(status_text)
    with b2:
        dscr_label = f"{res.min_dscr:.2f}x" if res.min_dscr is not None else _t("N/A", "S.O.")
        st.metric(_t("Min DSCR", "DSCR min."), dscr_label)
    with b3:
        llcr_label = f"{res.llcr:.2f}x" if res.llcr is not None else _t("N/A", "S.O.")
        st.metric("LLCR", llcr_label)

    # Annual Cash Flow & DSCR Chart
    st.markdown(f"### {_t('Annual Cash Flow & DSCR Profile', 'Flux de trésorerie annuels et profil DSCR')}")
    cf_series = getattr(res, "cash_flows_equity", None)
    dscr_series = getattr(res, "dscr_by_year", None)

    if cf_series:
        years = list(range(len(cf_series)))
        chart_df = pd.DataFrame(
            {
                _t("Year", "Année"): years,
                _t("Cash Flow ($)", "Flux de trésorerie ($)"): cf_series,
            }
        ).set_index(_t("Year", "Année"))
        st.bar_chart(chart_df)

    if dscr_series:
        dscr_years = list(range(1, len(dscr_series) + 1))
        covenant_label = _t("Covenant (1.20x)", "Covenant (1,20x)")
        dscr_df = pd.DataFrame(
            {
                _t("Year", "Année"): dscr_years,
                "DSCR (x)": dscr_series,
                covenant_label: [1.20] * len(dscr_series),
            }
        ).set_index(_t("Year", "Année"))
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots

        _cf_raw = list(cf_series or [])
        _dscr_raw = list(dscr_series or [])
        _n_years = max(len(_cf_raw), (len(_dscr_raw) + 1) if _dscr_raw else 0)
        _years = list(range(_n_years))
        _cf_aligned = ([_cf_raw[i] if i < len(_cf_raw) else None for i in range(_n_years)])
        _dscr_aligned = (
            ([None] + _dscr_raw + [None] * _n_years)[:_n_years]
            if _dscr_raw
            else [None] * _n_years
        )

        _fig = make_subplots(specs=[[{"secondary_y": True}]])
        _fig.add_trace(
            go.Bar(
                x=_years,
                y=_cf_aligned,
                name=_t("Equity Cash Flow", "Flux de trésorerie (capitaux propres)"),
            ),
            secondary_y=False,
        )
        _fig.add_trace(
            go.Scatter(
                x=_years,
                y=_dscr_aligned,
                name="DSCR (x)",
                mode="lines+markers",
                connectgaps=False,
            ),
            secondary_y=True,
        )
        _fig.add_hline(y=1.20, line_dash="dash", secondary_y=True)
        _fig.update_yaxes(
            title_text=_t("Equity Cash Flow", "Capitaux propres"),
            secondary_y=False,
        )
        _fig.update_yaxes(title_text="DSCR (x)", secondary_y=True)
        st.plotly_chart(_fig, use_container_width=True)

    # Downloadable CSV export for annual Equity Cash Flow & DSCR
    if cf_series or dscr_series:
        max_len = max(len(cf_series or []), (len(dscr_series or []) + 1) if dscr_series else 0)
        export_years = list(range(max_len))
        export_cf = (list(cf_series) + [None] * max_len)[:max_len] if cf_series else [None] * max_len
        export_dscr = ([None] + list(dscr_series) + [None] * max_len)[:max_len] if dscr_series else [None] * max_len
        export_df = pd.DataFrame(
            {
                _t("Year", "Année"): export_years,
                _t("Equity Cash Flow ($)", "Flux Fonds Propres ($)"): export_cf,
                "DSCR (x)": export_dscr,
                _t("Covenant (1.20x)", "Covenant (1,20x)"): [None if y == 0 else 1.20 for y in export_years],
            }
        )
        # Compact Base Case (0% Rev Stress) vs. Downside (-15% Rev Stress) comparison
        base_res = _run_solar_bess_cached(
            0.0,
            annual_opex_m * 1_000_000.0,
            degradation_pct / 100.0,
            opex_esc_pct / 100.0,
            tax_rate_pct / 100.0,
        )
        down_res = _run_solar_bess_cached(
            -0.15,
            annual_opex_m * 1_000_000.0,
            degradation_pct / 100.0,
            opex_esc_pct / 100.0,
            tax_rate_pct / 100.0,
        )

        def _fmt_status(status: str) -> str:
            if not is_fr:
                return status
            if status == "Likely bankable":
                return "Probablement bancable"
            if status == "Not bankable":
                return "Non bancable"
            if status.startswith("Borderline"):
                return "Limite / Covenant serré"
            return status

        comp_df = pd.DataFrame(
            {
                _t("Metric", "Indicateur"): [
                    _t("Equity NPV (10.5%)", "VAN Fonds Propres (10,5 %)"),
                    _t("Equity IRR", "TRI Fonds Propres"),
                    _t("Min DSCR", "DSCR min."),
                    "LLCR",
                    _t("Bankability Status", "Statut de bancabilité"),
                ],
                _t("Base Case (0%)", "Cas de base (0 %)"): [
                    f"${base_res.npv_equity:,.0f}",
                    f"{base_res.irr_equity * 100:.2f}%" if base_res.irr_equity is not None else _t("N/A", "S.O."),
                    f"{base_res.min_dscr:.2f}x" if base_res.min_dscr is not None else _t("N/A", "S.O."),
                    f"{base_res.llcr:.2f}x" if base_res.llcr is not None else _t("N/A", "S.O."),
                    _fmt_status(base_res.dscr_status),
                ],
                _t("Downside (-15% Rev)", "Baisse (-15 % rev.)"): [
                    f"${down_res.npv_equity:,.0f}",
                    f"{down_res.irr_equity * 100:.2f}%" if down_res.irr_equity is not None else _t("N/A", "S.O."),
                    f"{down_res.min_dscr:.2f}x" if down_res.min_dscr is not None else _t("N/A", "S.O."),
                    f"{down_res.llcr:.2f}x" if down_res.llcr is not None else _t("N/A", "S.O."),
                    _fmt_status(down_res.dscr_status),
                ],
            }
        )
        st.subheader(
            _t(
                "Base Case vs. Downside (-15% Rev) Comparison",
                "Comparaison Cas de base vs. Baisse (-15 % rev.)",
            )
        )
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

        with st.expander(
            _t(
                "View Annual Cash Flow & DSCR Table (Years 0-20)",
                "Voir le tableau annuel Flux & DSCR (Années 0-20)",
            ),
            expanded=True,
        ):
            st.dataframe(export_df, use_container_width=True, hide_index=True)

        csv_bytes = export_df.to_csv(index=False).encode("utf-8")
        from solar_bess_pdf import generate_solar_bess_pdf

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                label=_t("Download Annual Cash Flow & DSCR (CSV)", "Télécharger les flux annuels et DSCR (CSV)"),
                data=csv_bytes,
                file_name=f"solar_bess_{active_preset_key}.csv",
                mime="text/csv",
            )
        with dl2:
            preset_label_txt = _t(
                "DSCR Stress-Test (-15% Rev)" if active_preset_key == "infra_solar_bess_downside" else "Base Case",
                "Test de résistance DSCR (-15 % rev.)" if active_preset_key == "infra_solar_bess_downside" else "Cas de base",
            )
            pdf_bytes = generate_solar_bess_pdf(
                preset_label=preset_label_txt,
                is_fr=is_fr,
                rev_stress_pct=rev_stress_pct,
                annual_opex_m=annual_opex_m,
                degradation_pct=degradation_pct,
                opex_esc_pct=opex_esc_pct,
                tax_rate_pct=tax_rate_pct,
                res=res,
                cf_series=cf_series,
                dscr_series=dscr_series,
            )
            st.download_button(
                label=_t("Download Executive Report (PDF)", "Télécharger le rapport exécutif (PDF)"),
                data=pdf_bytes,
                file_name=f"solar_bess_{active_preset_key}.pdf",
                mime="application/pdf",
            )

    if not cf_series and not dscr_series:
        # Fallback: show any numeric summary dataframe so the chart section is always informative
        st.caption(
            _t(
                "Note: Add cash-flow/DSCR series fields to infra_model.py to plot full annual curves.",
                "Note : Ajoutez les séries de flux/DSCR dans infra_model.py pour tracer les courbes annuelles.",
            )
        )

    st.stop()

guided_toggle_key = (
    f"guided_mining_template_mode_{url_preset_key}_{url_archetype or 'none'}"
)
use_mining_template = st.toggle(
    "⛏️ Guided Junior Mining Template Mode" if lang == "EN" else "⛏️ Mode Modèle Minier Guidé",
    value=_is_mining_preset,
    key=guided_toggle_key,
)

if not use_mining_template:
    st.subheader(t["expected_cf"])
    cash_flows = []
    cols = st.columns(min(int(loan_term), 5))
    for year in range(1, int(loan_term) + 1):
        with cols[(year - 1) % len(cols)]:
            default_cf = float(url_flows[year - 1]) if year <= len(url_flows) else (float(url_flows[-1]) if url_flows else 0.0)
            cf_val = float(
                st.number_input(
                    t["year_noi"].format(year),
                    value=default_cf,
                    step=1_000.0,
                    format="%.2f",
                    key=f"cf_text_{active_flow_preset_key}_{year}",
                )
            )
            cash_flows.append(cf_val)
    edited_mining_df = None
    template_capex = loan_amount + initial_equity
    active_live_cash_flows = list(cash_flows)
else:
    archetype_keys = list(MINING_ARCHETYPES.keys())
    if url_archetype in archetype_keys:
        st.session_state["mining_archetype_select"] = url_archetype
    archetype_index = (
        archetype_keys.index(st.session_state["mining_archetype_select"])
        if st.session_state.get("mining_archetype_select") in archetype_keys
        else 0
    )
    selected_arch = st.selectbox(
        "Mining Archetype" if lang == "EN" else "Archétype Minier",
        options=archetype_keys,
        format_func=lambda k: MINING_ARCHETYPES[k]["label"][lang],
        index=archetype_index,
        key="mining_archetype_select",
    )
    arch_cfg = MINING_ARCHETYPES[selected_arch]
    defaults = arch_cfg["defaults"]
    is_copper = selected_arch == "open_pit_copper"

    deck_col1, deck_col2 = st.columns([2, 1])
    with deck_col1:
        price_deck = st.radio(
            f"Commodity Price Deck ({arch_cfg['commodity']} - {arch_cfg['price_unit']})",
            options=["Downside", "Base", "Upside"],
            index=1,
            horizontal=True,
            key=f"price_deck_{selected_arch}",
        )
    with deck_col2:
        commodity_price = st.number_input(
            f"Active Price ({arch_cfg['price_unit']})",
            min_value=0.01,
            value=float(arch_cfg["price_decks"][price_deck]),
            step=0.10 if is_copper else 50.0,
            key=f"active_price_{selected_arch}_{price_deck}",
        )

    c1, c2, c3 = st.columns(3)
    with c1:
        annual_tonnes = st.number_input(
            "Steady-State Tonnes / Yr" if lang == "EN" else "Tonnes / An (Croisière)",
            min_value=0.0,
            value=0.0 if _is_solar_bess else float(defaults["annual_tonnes"]),
            step=50_000.0 if is_copper else 10_000.0,
            key=f"tonnes_{selected_arch}",
        )
        aisc_per_unit = st.number_input(
            f"AISC ({arch_cfg['price_unit']})",
            min_value=0.0,
            value=0.0 if _is_solar_bess else float(defaults["aisc_per_unit"]),
            step=0.10 if is_copper else 25.0,
            key=f"aisc_{selected_arch}",
        )
    with c2:
        default_grade = defaults["grade_pct"] if is_copper else defaults["grade_g_t"]
        grade_label = "Head Grade (% Cu)" if is_copper else "Head Grade (g/t Au)"
        grade_value = st.number_input(
            grade_label,
            min_value=0.0,
            value=0.0 if _is_solar_bess else float(default_grade),
            step=0.05 if is_copper else 0.10,
            key=f"grade_{selected_arch}",
        )
        mine_life_years = st.number_input(
            "Mine Life (Years)" if lang == "EN" else "Durée de Vie (Ans)",
            min_value=1,
            max_value=30,
            value=int(get_qp_float(qp, "mine_life", defaults["mine_life_years"])),
            step=1,
            key=f"mine_life_{selected_arch}",
        )
    with c3:
        recovery_pct = st.number_input(
            "Metallurgical Recovery (%)" if lang == "EN" else "Récupération Métallurgique (%)",
            min_value=0.0,
            max_value=100.0,
            value=0.0 if _is_solar_bess else float(defaults["recovery_pct"]),
            step=0.5,
            key=f"recovery_{selected_arch}",
        )
        active_financing_basis = round(float(loan_amount) + float(initial_equity), 2)
        active_template_loan_basis = round(float(loan_amount), 2)
        template_capex_key = (
            f"capex_{selected_arch}_{round(float(loan_amount), 2)}_"
            f"{round(float(initial_equity), 2)}_{round(float(discount_fee_pct), 6)}"
        )
        template_capex = st.number_input(
            "Initial CapEx ($)" if lang == "EN" else "CapEx Initial ($)",
            min_value=0.0,
            value=active_financing_basis,
            step=1_000_000.0,
            key=template_capex_key,
        )

    eff_grade = 0.0 if _is_solar_bess else grade_value
    eff_tonnes = 0.0 if _is_solar_bess else annual_tonnes
    eff_recovery = 0.0 if _is_solar_bess else recovery_pct
    eff_aisc = 0.0 if _is_solar_bess else aisc_per_unit

    current_sig = (
        selected_arch,
        price_deck,
        commodity_price,
        eff_tonnes,
        eff_grade,
        eff_recovery,
        eff_aisc,
        int(mine_life_years),
        template_capex,
    )
    if "mining_base_df" not in st.session_state or st.session_state.get("mining_template_sig") != current_sig:
        st.session_state["mining_base_df"] = generate_mining_schedule(
            archetype_key=selected_arch,
            annual_tonnes=eff_tonnes,
            grade_value=eff_grade,
            recovery_pct=eff_recovery,
            aisc_per_unit=eff_aisc,
            mine_life_years=int(mine_life_years),
            capex=template_capex,
            commodity_price=commodity_price,
            closure_pct_of_capex=defaults["closure_pct_of_capex"],
            ramp_up_factor=defaults["ramp_up_factor"],
            closure_factor=defaults["closure_factor"],
        )
        st.session_state["mining_template_sig"] = current_sig

    mining_editor_key = (
        f"mining_schedule_editor_{selected_arch}_{int(template_capex)}_"
        f"{int(commodity_price * 100)}_{int(eff_tonnes)}_{int(eff_grade * 100)}_"
        f"{int(eff_recovery * 100)}_{int(eff_aisc * 100)}_{int(mine_life_years)}"
    )
    edited_mining_df = st.data_editor(
        st.session_state["mining_base_df"],
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        disabled=["Year"],
        key=mining_editor_key,
    )

    original_financing_basis = max(1.0, active_financing_basis)
    original_loan_amount = active_template_loan_basis
    debt_ratio = min(1.0, max(0.0, original_loan_amount / original_financing_basis))
    loan_amount = round(template_capex * debt_ratio, 2)
    initial_equity = round(template_capex - loan_amount, 2)
    if loan_amount > 0 and monthly_interest_rate > 0:
        annual_debt_service = float(-npf.pmt(monthly_interest_rate, total_months, loan_amount) * 12)
    elif loan_amount > 0:
        annual_debt_service = float(loan_amount / max(1, loan_term))
    else:
        annual_debt_service = 0.0

    cash_flows = edited_mining_df["Annual_NOI"].astype(float).tolist()
    active_live_cash_flows = list(cash_flows)
    horizon_years = max(len(cash_flows), int(loan_term))
    if len(cash_flows) < horizon_years:
        cash_flows = cash_flows + [0.0] * (horizon_years - len(cash_flows))

total_initial_outlay = initial_equity + (loan_amount * discount_fee_pct)

grace_df = pd.DataFrame()
if debt_grace_years > 0 and loan_amount > 0:
    grace_df = build_grace_period_debt_schedule(
        loan_amount=loan_amount,
        annual_interest_rate=interest_rate,
        loan_term_years=loan_term,
        grace_period_years=debt_grace_years,
        discount_fee_pct=discount_fee_pct,
    )

if not grace_df.empty:
    grace_payments = grace_df["Annual Payment"].tolist()
    debt_schedule = [grace_payments[yr - 1] if yr <= len(grace_payments) else 0.0 for yr in range(1, len(cash_flows) + 1)]
    debt_schedule_df = grace_df
else:
    debt_schedule = [annual_debt_service if yr <= int(loan_term) else 0.0 for yr in range(1, len(cash_flows) + 1)]
    debt_rows = []
    balance = float(loan_amount)
    for yr, payment in enumerate(debt_schedule, start=1):
        interest_paid = balance * float(interest_rate)
        principal_paid = max(0.0, payment - interest_paid)
        if yr > int(loan_term):
            interest_paid = 0.0
            principal_paid = 0.0
        end_balance = max(0.0, balance - principal_paid)
        debt_rows.append({
            "Year": yr,
            "Beginning Balance": balance,
            "Annual Payment": payment,
            "Interest Paid": interest_paid,
            "Principal Paid": principal_paid,
            "Ending Balance": end_balance,
            "Phase": "Amortizing",
        })
        balance = end_balance
    debt_schedule_df = pd.DataFrame(debt_rows)

active_live_cash_flows = list(active_live_cash_flows)
st.session_state["cfs"] = list(active_live_cash_flows)

cash_flows, tax_waterfall_df = apply_royalty_and_tax_waterfall(
    pre_tax_cash_flows=list(cash_flows),
    total_initial_outlay=total_initial_outlay,
    nsr_royalty_pct=nsr_royalty_pct,
    corporate_tax_rate_pct=corporate_tax_rate_pct,
    use_mining_template=use_mining_template,
    mining_df=edited_mining_df if use_mining_template else None,
    debt_schedule=debt_schedule_df if not debt_schedule_df.empty else None,
    tax_shield_interest=True,
    active_capex=float(template_capex) if use_mining_template else None,
    tax_life_years=int(mine_life_years) if use_mining_template else None,
)
net_cash_flows = [cf - ds for cf, ds in zip(cash_flows, debt_schedule)]
full_cash_stream = [-total_initial_outlay] + net_cash_flows

if use_mining_template and selected_arch == "open_pit_copper":
    steady_rows = edited_mining_df.loc[edited_mining_df["Phase"] == "Steady-State"]
    if not steady_rows.empty:
        implied_gross = float(steady_rows["Gross_Revenue"].sum())
        implied_aisc = float(steady_rows["AISC_Cost"].sum())
        implied_margin_pct = (
            (implied_gross - implied_aisc) / implied_gross * 100.0
            if implied_gross > 0
            else 0.0
        )
        if implied_margin_pct >= 50.0 or template_capex < 10_000_000.0:
            st.warning(
                f"Lender sanity check: the open-pit Copper template implies a {implied_margin_pct:.1f}% "
                f"steady-state operating margin on {template_capex:,.0f} of active CapEx. "
                "Verify ore throughput, grade, recovery, payable-lb conversion, and closure assumptions before lending."
            )
project_cash_stream = [-template_capex] + cash_flows if use_mining_template else [-total_initial_outlay] + cash_flows

if eval_mode == t["mode_lease"]:
    npv = sum(cf / ((1 + periodic_rate) ** (yr * m)) for yr, cf in enumerate(cash_flows, 1)) - total_initial_outlay
    if not _is_finite_number(npv):
        npv = float("nan")
    irr = None
else:
    npv = float(npf.npv(hurdle_rate, full_cash_stream))
    if not _is_finite_number(npv):
        npv = float("nan")
    raw_irr = compute_robust_irr(full_cash_stream, hurdle_rate)
    irr = float(raw_irr) if _is_finite_number(raw_irr) else None
    project_irr = compute_robust_irr(project_cash_stream, hurdle_rate)
    project_irr = float(project_irr) if _is_finite_number(project_irr) else None

st.markdown("---")
st.subheader(t["results_header"])
if use_mining_template:
    mine_life_for_term = int(mine_life_years)
    debt_after_mine_life = max(0, int(loan_term) - mine_life_for_term)
    if debt_after_mine_life > 0:
        st.caption(
            f"Debt/Mine-life reconciliation: mine life {mine_life_for_term} yrs vs loan term {int(loan_term)} yrs; "
            f"{debt_after_mine_life} post-mine debt year(s) remain in the debt schedule."
        )
    st.caption(
        "Active Template Funding: "
        f"CapEx {template_capex:,.2f} | Loan {loan_amount:,.2f} | Equity {initial_equity:,.2f} | "
        f"Fee {discount_fee_pct * 100:.2f}%"
        if lang == "EN"
        else "Financement actif du modèle : "
        f"CapEx {template_capex:,.2f} | Dette {loan_amount:,.2f} | Fonds propres {initial_equity:,.2f} | "
        f"Frais {discount_fee_pct * 100:.2f}%"
    )
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric(t["annual_ds"], f"{currency_symbol}{annual_debt_service:,.2f}")
m2.metric(t["net_outlay"], f"{currency_symbol}{total_initial_outlay:,.2f}")
if eval_mode == t["mode_lease"]:
    m3.metric(t["npc_label"], f"{currency_symbol}{abs(npv):,.2f}")
    m4.metric(t["irr_label"], t["irr_na"])
else:
    m3.metric(t["npv_label"], f"{currency_symbol}{npv:,.2f}" if _is_finite_number(npv) else "N/A")
    m4.metric("Equity IRR", f"{irr * 100:.2f}%" if _is_finite_number(irr) else "N/A")
    m5.metric("Project / Unlevered IRR", f"{project_irr * 100:.2f}%" if _is_finite_number(project_irr) else "N/A")

df = pd.DataFrame(
    {
        "Year": list(range(1, len(cash_flows) + 1)),
        "Operating Cash Flow (NOI)": cash_flows,
        "Debt Service": debt_schedule,
        "Net Cash Flow": net_cash_flows,
    }
)
st.plotly_chart(px.bar(df, x="Year", y=["Operating Cash Flow (NOI)", "Debt Service"], barmode="group", title=t["chart_title"]), use_container_width=True)
st.dataframe(df, use_container_width=True)

if not tax_waterfall_df.empty and (nsr_royalty_pct > 0 or corporate_tax_rate_pct > 0):
    with st.expander("🏛️ View NSR Royalty & After-Tax Cash Flow Waterfall", expanded=False):
        st.dataframe(tax_waterfall_df, use_container_width=True, hide_index=True)

# --- NPV SENSITIVITY ---
st.markdown("---")
st.subheader(t["sensitivity_header"])
rates = [r / 100 for r in range(1, 30)]
npvs = [value if _is_finite_number(value := npf.npv(r, full_cash_stream)) else float("nan") for r in rates]
sens_fig = px.line(pd.DataFrame({"Discount Rate (%)": [r * 100 for r in rates], "NPV ($)": npvs}), x="Discount Rate (%)", y="NPV ($)", title=t["sensitivity_title"])
sens_fig.add_hline(y=0, line_dash="dash", line_color="red")
st.plotly_chart(sens_fig, use_container_width=True)

# --- INSTITUTIONAL RISK & DSCR AUDIT ---
st.markdown("---")
st.markdown(f"## {t['audit_title']}")
st.caption(t["audit_caption"])
with st.expander(t["audit_expander"], expanded=True):
    col_rev, col_metrics = st.columns([1, 1])
    with col_rev:
        st.subheader(t["stress_inputs"])
        revenue_stress = st.slider(t["rev_stress_label"], -30, 30, 0, 5)
        cost_stress = st.slider(t["cost_stress_label"], -20, 40, 0, 5)
    stress_multiplier = 1.0 + (revenue_stress / 100.0) - (cost_stress / 100.0)
    stressed_op_cfs = [cf * stress_multiplier for cf in cash_flows]
    stressed_net_cfs = [cf - ds for cf, ds in zip(stressed_op_cfs, debt_schedule)]
    stressed_npv = float(npf.npv(hurdle_rate, [-total_initial_outlay] + stressed_net_cfs))
    if not _is_finite_number(stressed_npv):
        stressed_npv = float("nan")
    active_debt_ratios = [
        ratio
        for op_cf, ds in zip(stressed_op_cfs, debt_schedule)
        if ds > 0
        for ratio in [op_cf / ds]
        if math.isfinite(ratio)
    ]
    live_dscr = float(np.mean(active_debt_ratios)) if active_debt_ratios else None
    with col_metrics:
        st.subheader(t["valuation_impact"])
        st.metric(
            f"{t['stressed_npv_label']} (@ {hurdle_rate * 100:.1f}%)",
            f"{currency_symbol}{stressed_npv:,.2f}" if _is_finite_number(stressed_npv) else "N/A",
            delta=f"{revenue_stress - cost_stress}% {t['net_stress_shift']}",
        )
        if live_dscr is None:
            st.info("N/A" if lang == "EN" else "S.O.")
        elif live_dscr >= 1.30:
            st.success(t["dscr_success"].format(dscr=live_dscr))
        elif live_dscr >= 1.0:
            st.warning(t["dscr_warning"].format(dscr=live_dscr))
        else:
            st.error(t["dscr_error"].format(dscr=live_dscr))
    st.info(t["audit_note"])

# --- DECISION INTELLIGENCE: BANKABILITY, TORNADO & MONTE CARLO ---
st.markdown("---")
st.markdown("## 🧠 Decision Intelligence & Credit Committee Screening")
bankability = evaluate_bankability(
    npv=npv,
    irr=irr,
    hurdle_rate=hurdle_rate,
    loan_amount=loan_amount,
    total_initial_outlay=total_initial_outlay,
    cash_flows=cash_flows,
    debt_schedule=debt_schedule,
    interest_rate=interest_rate,
)
b1, b2, b3, b4 = st.columns([1.4, 1, 1, 1])
with b1:
    _badge = bankability.get("badge")
    _status = bankability.get("status", "N/A")
    if _badge == "success":
        st.success(f"🏦 {_status}")
    elif _badge == "warning":
        st.warning(f"⚠️ {_status}")
    else:
        st.error(f"🚨 {_status}")
_min_dscr = bankability.get('min_dscr') if isinstance(bankability, dict) else None
_dscr_display = f'{_min_dscr:.2f}x' if _is_finite_number(_min_dscr) else 'N/A'
b2.metric(_t('Minimum DSCR', 'RSCD minimum'), _dscr_display)
b3.metric("LLCR", f"{bankability['llcr']:.2f}x" if _is_finite_number(bankability.get("llcr")) else "N/A")
b4.metric("Equity Payback", f"{bankability['payback_year']:.1f} yrs" if bankability["payback_year"] is not None else "Unrecovered")
_payback_year = bankability.get("payback_year")
if use_mining_template and selected_arch == "open_pit_copper" and _payback_year is not None and _payback_year < 0.5:
    st.warning(
        f"Lender sanity check: equity payback is {_payback_year:.2f} years (<0.5 years). "
        "Verify operating scale, ramp-up, grade, recovery, and debt assumptions before reliance on this result."
    )

tab_tornado, tab_mc = st.tabs(["🌪️ Tornado Driver Ranking", "🎲 Monte Carlo Simulation"])
with tab_tornado:
    shock_pct = st.slider("Parameter Perturbation Shock (±%)", 5, 30, 15, 5) / 100.0
    sidebar_total_cap = max(1.0, loan_amount + initial_equity)
    tornado_df = run_tornado_analysis(
        use_mining_template=use_mining_template,
        base_npv=npv,
        base_irr=irr,
        hurdle_rate=hurdle_rate,
        cash_flows=cash_flows,
        total_initial_outlay=total_initial_outlay,
        debt_schedule=debt_schedule,
        mining_df=edited_mining_df,
        base_capex=float(template_capex),
        debt_ratio=loan_amount / sidebar_total_cap,
        discount_fee_pct=discount_fee_pct,
        monthly_interest_rate=monthly_interest_rate,
        total_months=total_months,
        loan_term=loan_term,
        shock_pct=shock_pct,
    )
    t_fig = go.Figure()
    t_fig.add_trace(go.Bar(y=tornado_df.head(5)["Driver"][::-1], x=tornado_df.head(5)["Downside_Delta"][::-1], name="Downside", orientation="h", marker_color="#EF4444"))
    t_fig.add_trace(go.Bar(y=tornado_df.head(5)["Driver"][::-1], x=tornado_df.head(5)["Upside_Delta"][::-1], name="Upside", orientation="h", marker_color="#10B981"))
    t_fig.update_layout(barmode="overlay", height=340)
    st.plotly_chart(t_fig, use_container_width=True)

with tab_mc:
    mc_c1, mc_c2, mc_c3, mc_c4, mc_c5 = st.columns(5)
    n_sims = mc_c1.select_slider("Simulations", options=[500, 750, 1000], value=1000)
    price_vol = mc_c2.slider("Price Vol (±σ %)", 5, 35, 15, 5) / 100.0
    opex_vol = mc_c3.slider("OPEX Vol (±σ %)", 5, 30, 10, 5) / 100.0
    grade_vol = mc_c4.slider("Grade Vol (±σ %)", 2, 25, 8, 2) / 100.0
    rec_vol = mc_c5.slider("Recovery Vol (±σ %)", 1, 15, 4, 1) / 100.0
    dist_df, mc_summary = run_monte_carlo(
        n_sims=n_sims,
        use_mining_template=use_mining_template,
        hurdle_rate=hurdle_rate,
        total_initial_outlay=total_initial_outlay,
        debt_schedule=debt_schedule,
        cash_flows=cash_flows,
        mining_df=edited_mining_df,
        price_vol=price_vol,
        opex_vol=opex_vol,
        grade_vol=grade_vol,
        rec_vol=rec_vol,
        covenant_threshold=1.30,
    )
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("P10 NPV", f"{currency_symbol}{mc_summary['npv_p10']:,.0f}")
    k2.metric("P50 NPV", f"{currency_symbol}{mc_summary['npv_p50']:,.0f}")
    k3.metric("P90 NPV", f"{currency_symbol}{mc_summary['npv_p90']:,.0f}")
    k4.metric("Prob(NPV > 0)", f"{mc_summary['prob_pos_npv']:.1f}%")
    k5.metric("Prob(DSCR < 1.30x)", f"{mc_summary['prob_breach']:.1f}%")
    st.plotly_chart(px.histogram(dist_df, x="NPV", nbins=40, title=f"Monte Carlo NPV ({n_sims} Draws)"), use_container_width=True)

# --- 3-CASE MATRIX & SNAPSHOTS ---
st.markdown("---")
st.subheader("📊 Side-by-Side Scenario & Deal Comparison")
if "deal_snapshots" not in st.session_state:
    st.session_state.deal_snapshots = []

comp_tab1, comp_tab2 = st.tabs(["⚖️ Downside / Base / Upside Matrix", "📌 Saved Deal Snapshots"])
with comp_tab1:
    sc1, sc2, sc3 = st.columns(3)
    down_price_pct = sc1.slider("Downside Price Shock (%)", -40, -5, -15, 5, key="p3_down_price")
    down_opex_pct = sc2.slider("Downside OpEx Shock (%)", 0, 35, 10, 5, key="p3_down_opex")
    up_price_pct = sc3.slider("Upside Price Shock (%)", 5, 40, 15, 5, key="p3_up_price")
    three_case_df = generate_three_case_matrix(
        use_mining_template=use_mining_template,
        base_cash_flows=net_cash_flows,
        total_initial_outlay=total_initial_outlay,
        hurdle_rate=hurdle_rate,
        debt_schedule=debt_schedule,
        loan_amount=loan_amount,
        interest_rate=interest_rate,
        mining_df=edited_mining_df,
        downside_price_shock=down_price_pct / 100.0,
        downside_opex_shock=down_opex_pct / 100.0,
        downside_capex_shock=0.15,
        upside_price_shock=up_price_pct / 100.0,
        upside_opex_shock=-0.05,
        upside_capex_shock=-0.05,
        operating_cash_flows=cash_flows,
    )
    st.dataframe(three_case_df, use_container_width=True, hide_index=True)
    st.plotly_chart(plot_scenario_comparison(three_case_df, currency_symbol=currency_symbol), use_container_width=True)

with comp_tab2:
    s1, s2, s3 = st.columns([2, 3, 1.5])
    snap_name = s1.text_input("Snapshot Label", value=f"Option {len(st.session_state.deal_snapshots) + 1}", key="p3_snap_name")
    snap_note = s2.text_input("Deal Note", key="p3_snap_note")
    if s3.button("📌 Save Snapshot", use_container_width=True, key="p3_save_snap"):
        st.session_state.deal_snapshots.append(
            make_snapshot_record(snap_name, snap_note, cash_flows, total_initial_outlay, hurdle_rate, debt_schedule, loan_amount, interest_rate)
        )
    if st.session_state.deal_snapshots:
        snap_df = pd.DataFrame(st.session_state.deal_snapshots)
        st.dataframe(snap_df, use_container_width=True, hide_index=True)

# --- EXPORTS (CSV, EXCEL DEAL BOOK, PDF) ---
st.markdown("---")
company_name = st.text_input(t["org_name_label"], value="Investment Appraisal Corp")
df_summary = pd.DataFrame(
    {
        "Metric": [t["loan_amount"], t["net_outlay"], t["annual_ds"], t["npv_label"], t["irr_label"], t["hurdle_rate"]],
        "Value": [
            f"{currency_symbol}{loan_amount:,.2f}",
            f"{currency_symbol}{total_initial_outlay:,.2f}",
            f"{currency_symbol}{annual_debt_service:,.2f}",
            f"{currency_symbol}{npv:,.2f}",
            f"{irr * 100:.2f}%" if _is_finite_number(irr) else "N/A",
            f"{hurdle_rate * 100:.2f}%",
        ],
    }
)
st.download_button(t["dl_csv"], data=df_summary.to_csv(index=False), file_name=f"{selected_preset_key.replace(' ', '_')}_Summary.csv", mime="text/csv")

excel_summary_rows = [
    ("Valuation", "Initial Capital Outlay", f"{currency_symbol}{total_initial_outlay:,.2f}"),
    ("Valuation", "Net Present Value (NPV)", f"{currency_symbol}{npv:,.2f}"),
    ("Valuation", "Internal Rate of Return (IRR)", f"{irr * 100:.2f}%" if _is_finite_number(irr) else "N/A"),
    ("Bankability", _t("Minimum DSCR", "RSCD minimum"), f"{bankability['min_dscr']:.2f}x" if isinstance(bankability, dict) and isinstance(bankability.get('min_dscr'), (int, float)) else 'N/A'),
    ("Bankability", "Covenant Assessment", str(bankability["status"])),
]
snapshots_export_df = pd.DataFrame(st.session_state.deal_snapshots) if st.session_state.deal_snapshots else None
excel_bytes = build_excel_deal_book(
    org_name=company_name,
    currency_symbol=currency_symbol,
    summary_metrics=excel_summary_rows,
    cash_flow_df=df,
    tax_waterfall_df=tax_waterfall_df if not tax_waterfall_df.empty else None,
    tornado_df=tornado_df,
    scenario_df=three_case_df,
    snapshots_df=snapshots_export_df,
)
st.download_button(
    "📊 Download Multi-Sheet Excel Deal Book (.xlsx)",
    data=excel_bytes,
    file_name="Investment_Appraisal_Deal_Book.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True,
)

pdf_data = generate_pdf_report(
    selected_scenario=selected_preset_key,
    npv=npv,
    irr=irr * 100 if _is_finite_number(irr) else 0.0,
    annual_ds=annual_debt_service,
    net_outlay=total_initial_outlay,
    hurdle_rate=hurdle_rate * 100,
    t_dict=t,
    currency=currency_symbol,
    company_name=company_name,
    bankability_result=bankability,
    nsr_royalty_pct=nsr_royalty_pct,
    corporate_tax_rate_pct=corporate_tax_rate_pct,
    debt_grace_years=debt_grace_years,
    tax_waterfall_df=tax_waterfall_df,
    tornado_df=tornado_df,
    mc_stats=mc_summary,
    scenario_df=three_case_df,
    lang=lang,
)
st.download_button(t["dl_pdf"], data=pdf_data, file_name=f"{selected_preset_key.replace(' ', '_')}_Report.pdf", mime="application/pdf")

# --- JURISDICTION, ESG & RECLAMATION OVERLAY ---
if active_persona in ("Project / Mining", "Lender / Credit"):
    st.markdown("---")
    st.markdown("### 🌍 Jurisdiction Presets, Closure Reserve & ESG Overlay" if lang == "EN" else "### 🌍 Juridiction Minière, Réserve de Fermeture & Profil ESG")
    _jur_keys = list(JURISDICTION_PRESETS.keys())
    _jur_selected = st.selectbox(
        "Jurisdiction / Tax Regime",
        options=_jur_keys,
        format_func=lambda k: JURISDICTION_PRESETS[k]["fr_label"] if lang == "FR" else JURISDICTION_PRESETS[k]["en_label"],
        key="step2_jurisdiction",
    )
    _jur_meta = JURISDICTION_PRESETS[_jur_selected]
    _c1, _c2, _c3 = st.columns(3)
    _reclam_pct = _c1.number_input("Closure / Reclamation Reserve (%)", 0.0, 25.0, float(_jur_meta["reclamation_pct"]), 0.5, key="step2_reclam_pct")
    _closure_yrs = _c2.number_input("Closure Years", 1, 5, 2, 1, key="step2_closure_yrs")
    _esg_score = _c3.slider("Indicative ESG Score (0–100)", 0, 100, 72, 1, key="step2_esg_score")
    _esg_notes = st.text_input("ESG, Community or Financial Assurance Notes", value="", key="step2_esg_notes")
    _esg_res = evaluate_esg_bankability_overlay(int(_esg_score), float(_reclam_pct), _esg_notes)
    _adj_cfs, _reclam_reserve_amt = apply_reclamation_overlay(cash_flows, float(_reclam_pct), int(_closure_yrs))
    _m1, _m2 = st.columns(2)
    _m1.metric("Est. Reclamation Reserve", f"{currency_symbol}{_reclam_reserve_amt:,.0f}")
    _m2.metric("ESG Score", f"{int(_esg_score)} / 100")
    st.info(f"**{_esg_res['fr_stance'] if lang == 'FR' else _esg_res['en_stance']}** — {_esg_res['fr_detail'] if lang == 'FR' else _esg_res['en_detail']}")
else:
    _adj_cfs = cash_flows

# --- FIRE / COAST FIRE BRIDGE ---
if active_persona in ("Individual / Wealth", "Project / Mining"):
    st.markdown("---")
    st.markdown("#### 🔥 Project-to-Personal Wealth Bridge (FIRE / Coast FIRE)")
    _f1, _f2, _f3, _f4 = st.columns(4)
    _p4_age = _f1.number_input("Current Age", 18, 85, 38, 1, key="step3_age")
    _p4_target_age = _f2.number_input("Target FIRE / Coast Age", 25, 90, 55, 1, key="step3_target_age")
    _p4_spend = _f3.number_input("Annual Retirement Spend", 10000.0, 500000.0, 65000.0, 5000.0, key="step3_spend")
    _p4_portfolio = _f4.number_input("Current Portfolio", 0.0, 25000000.0, 150000.0, 10000.0, key="step3_portfolio")
    _equity_proceeds_est = max(0.0, sum(max(0.0, x) for x in _adj_cfs))
    _fire_res = compute_fire_coast_bridge(_equity_proceeds_est, int(_p4_age), int(_p4_target_age), float(_p4_spend), float(_p4_portfolio))
    _fm1, _fm2, _fm3, _fm4 = st.columns(4)
    _fm1.metric("FIRE Number (4%)", f"{currency_symbol}{_fire_res['fire_number']:,.0f}")
    _fm2.metric("Coast FIRE Target Today", f"{currency_symbol}{_fire_res['coast_fire_target_today']:,.0f}")
    _fm3.metric("Coast FIRE Status", "Achieved" if _fire_res["coast_achieved"] else "In Progress")
    _fm4.metric("Est. FIRE Age (Post-Deal)", f"{_fire_res['estimated_fire_age']} yrs" if _fire_res["estimated_fire_age"] is not None else "N/A")
    _fire_launch_url = (
        "https://kabamba-fire-calculator.streamlit.app/"
        f"?portfolio={_fire_res['post_deal_portfolio']:.0f}"
        f"&spend={float(_p4_spend):.0f}"
        f"&age={int(_p4_age)}"
        f"&target_age={int(_p4_target_age)}"
        f"&currency={urllib.parse.quote(currency_symbol)}"
        f"&lang={urllib.parse.quote('fr' if lang == 'FR' else 'en')}"
    )
    st.link_button("🚀 Launch in Kabamba FIRE & Coast FIRE Goal Tracker (kabamba.org)", url=_fire_launch_url, use_container_width=True)

st.markdown("---")
st.caption("**kabamba.org** — Institutional-style capital, bankability, and wealth tools.")

st.sidebar.markdown("---")
st.sidebar.subheader(t["share_title"])
share_preset = {
    "👤 Custom / Individual Investor (Default)": "custom",
    "⛏ Junior Gold Mining Project": "mining_copper_10yr" if use_mining_template and selected_arch == "open_pit_copper" else "junior_mining",
    "🏦 Senior Project Finance Facility": "credit_senior_facility",
    "🏢 Commercial Real Estate": "commercial_real_estate",
    "🏗️ Infrastructure Project": "infrastructure_project",
    "⚡ 50 MW Solar + BESS (Base Case)": "infra_solar_bess",
    "⚡ 50 MW Solar + BESS (DSCR Stress-Test)": "infra_solar_bess_downside",
}.get(selected_preset_key, "custom")
share_params = {
    "preset": share_preset,
    "currency": currency_symbol,
    "lang": lang.lower(),
    "loan": f"{loan_amount:.0f}",
    "equity": f"{initial_equity:.0f}",
    "rate": f"{interest_rate * 100:.2f}",
    "term": f"{loan_term:.0f}",
    "fee": f"{discount_fee_pct * 100:.2f}",
    "hurdle": f"{hurdle_rate * 100:.2f}",}
if use_mining_template:
    share_params["archetype"] = selected_arch
    share_params["mine_life"] = str(int(mine_life_years))
share_params["cfs"] = "|".join(f"{float(cf):.2f}" for cf in active_live_cash_flows)
share_url = "https://kabamba-appraisal-tool.streamlit.app/?" + urllib.parse.urlencode(share_params)
st.sidebar.code(share_url, language="text")
st.sidebar.caption(t["share_caption"])
st.sidebar.markdown("---")
st.sidebar.markdown(t["feedback_text"])
from ui_footer import render_support_footer
render_support_footer(is_fr=locals().get("is_fr", False), location="main")
