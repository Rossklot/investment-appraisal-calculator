import io
import math
import numpy as np
import numpy_financial as npf
import pandas as pd
import plotly.express as px
import streamlit as st
import urllib.parse
from presets import PRESETS, apply_preset_to_state
from priority4_differentiators import (
    JURISDICTION_PRESETS,
    apply_reclamation_overlay,
    compute_fire_coast_bridge,
    evaluate_esg_bankability_overlay,
)
import plotly.graph_objects as go
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from decision_intelligence import (
    compute_robust_irr,
    evaluate_bankability,
    run_monte_carlo,
    run_tornado_analysis,
)
from scenario_comparison import (
    generate_three_case_matrix,
    make_snapshot_record,
    plot_scenario_comparison,
)
from mining_templates import (
    MINING_ARCHETYPES,
    generate_mining_schedule,
)
from deal_structuring import (
    apply_royalty_and_tax_waterfall,
    build_grace_period_debt_schedule,
)
from excel_deal_book import build_excel_deal_book

# Step 1: Translations Dictionary
TRANSLATIONS = {
    "EN": {
        "page_title": "Investment Appraisal Tool",
        "app_title": "💼 Business Investment & Loan Analysis",
        "app_caption": "⛏️ **Specialized for Junior Mining, Infrastructure, and Commercial Real Estate Valuation**",
        "preset_header": "🎯 Select Industry Preset",
        "preset_none": "Custom / Individual Investor (Default)",
        "preset_mining": "Junior Mining / Exploration",
        "preset_real_estate": "Commercial Real Estate",
        "preset_infrastructure": "Infrastructure Project",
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
        "profitable": "Profitable",
        "unprofitable": "Unprofitable",
        "advanced_setup": "⚙️ Advanced Financing & Compounding",
        "compounding_freq": "Compounding Frequency",
        "compounding_help": "Select compounding frequency for accurate lease, loan, or investment appraisal.",
        "eval_mode": "Evaluation Objective",
        "eval_help": "Switch between income-generating capital projects and cost-minimization procurement.",
        "mode_income": "Capital Investment (Income / NPV)",
        "mode_lease": "Equipment Lease vs. Buy (Cost Minimization)",
        "npc_label": "Net Present Cost (NPC)",
        "irr_na": "N/A (Cost Analysis)",
        "npv_desc": "- *Net Present Value (NPV):* Project creates *{}{:,.2f}* in value above your return target.",
        "ds_desc": "- *Debt Coverage:* Annual net cash flows are positive after covering the *{}{:,.2f}* annual loan repayment.",
        "risk_header": "📋 Investment Risk Assessment",
        "verdict_worth": "**Verdict: WORTH TAKING INVESTMENT**",
        "verdict_marginal": "**Verdict: MARGINAL / BREAK-EVEN**",
        "verdict_not_worth": "**Verdict: NOT WORTH TAKING INVESTMENT**",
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
        "preset_none": "Investisseur individuel / Personnalisé (Par défaut)",
        "preset_mining": "Minière junior / Exploration",
        "preset_real_estate": "Immobilier commercial",
        "preset_infrastructure": "Projet d'infrastructure",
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
        "profitable": "Rentable",
        "unprofitable": "Non rentable",
        "advanced_setup": "⚙️ Configuration avancée et capitalisation",
        "compounding_freq": "Fréquence de capitalisation",
        "compounding_help": "Sélectionnez la fréquence de capitalisation pour une évaluation précise du prêt, du bail ou de l'investissement.",
        "eval_mode": "Objectif d'évaluation",
        "eval_help": "Basculez entre les projets d'investissement générateurs de revenus et l'optimisation des coûts d'approvisionnement.",
        "mode_income": "Investissement en capital (Revenus / VAN)",
        "mode_lease": "Location d'équipement vs Achat (Minimisation des coûts)",
        "npc_label": "Coût Net Présent (NPC)",
        "irr_na": "N/D (Analyse de coûts)",
        "npv_desc": "- *Valeur Actuelle Nette (VAN) :* Le projet crée *{}{:,.2f}* de valeur au-delà de votre objectif.",
        "ds_desc": "- *Couverture de la dette :* Les flux nets sont positifs après le paiement de *{}{:,.2f}* pour la dette.",
        "risk_header": "📋 Évaluation des Risques d'Investissement",
        "verdict_worth": "**Décision : INVESTISSEMENT RECOMMANDÉ**",
        "verdict_marginal": "**Décision : MARGINAL / SEUIL DE RENTABILITÉ**",
        "verdict_not_worth": "**Décision : INVESTISSEMENT NON RECOMMANDÉ**",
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


# --- HELPER PARSER FOR COMMA NUMBERS ---
def parse_number(val_str, default=0.0):
    try:
        clean_str = str(val_str).replace(",", "").replace("$", "").strip()
        return float(clean_str)
    except ValueError:
        return default


# --- HELPER TO PARSE FLOAT FROM QUERY PARAMS ---
def get_qp_float(qp_dict, param_name, fallback):
    try:
        return float(qp_dict.get(param_name, fallback))
    except (ValueError, TypeError):
        return float(fallback)

def _append_institutional_reportlab_sections(
    story,
    styles,
    currency_symbol="$",
    lang="English",
    bankability_result=None,
    nsr_royalty_pct=0.0,
    corporate_tax_rate_pct=0.0,
    debt_grace_years=0,
    tax_waterfall_df=None,
    tornado_df=None,
    mc_stats=None,
    scenario_df=None,
):
    if lang != "Français":
        lang = st.session_state.get("lang", lang)
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

    is_fr = str(lang).lower().startswith("fr")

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
        avg_dscr = next((bankability_result[k] for k in ("avg_dscr", "mean_dscr", "average_dscr") if k in bankability_result), float("nan"))
        llcr = bankability_result.get("llcr", float("nan"))
        payback = next((bankability_result[k] for k in ("equity_payback", "payback_years", "payback_period", "payback") if k in bankability_result), float("nan"))
        raw_status = str(bankability_result.get("status", "N/A"))
        if is_fr:
            status_map = {
                "Likely bankable": "Probablement bancable",
                "Borderline / Conditional": "Limite / Conditionnel",
                "Unbankable as structured": "Non bancable tel que structuré",
            }
            status = status_map.get(raw_status, raw_status)
            data = [
                ["Indicateur de clause", "Valeur calculée", "Référence institutionnelle"],
                ["DSCR minimum", f"{min_dscr:.2f}x" if pd.notna(min_dscr) else "N/D", "Cible >= 1,25x - 1,35x"],
                ["DSCR moyen", f"{avg_dscr:.2f}x" if pd.notna(avg_dscr) else "N/D", "Couverture du service de la dette"],
                ["Ratio de couverture (LLCR)", f"{llcr:.2f}x" if pd.notna(llcr) else "N/D", "Cible >= 1,40x"],
                ["Délai de récupération", f"{payback:.1f} ans" if pd.notna(payback) else "N/D", "Récupération des capitaux propres"],
                ["Évaluation globale", status, "Analyse bancaire automatisée"],
            ]
        else:
            data = [
                ["Covenant Metric", "Calculated Value", "Institutional Benchmark"],
                ["Minimum DSCR", f"{min_dscr:.2f}x" if pd.notna(min_dscr) else "N/A", "Target >= 1.25x - 1.35x"],
                ["Average DSCR", f"{avg_dscr:.2f}x" if pd.notna(avg_dscr) else "N/A", "Debt service coverage over loan life"],
                ["Loan Life Coverage Ratio (LLCR)", f"{llcr:.2f}x" if pd.notna(llcr) else "N/A", "Target >= 1.40x"],
                ["Equity Payback Period", f"{payback:.1f} yrs" if pd.notna(payback) else "N/A", "Time to recover initial equity"],
                ["Covenant Assessment", raw_status, "Automated lender screen"],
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
        if is_fr:
            story.append(
                Paragraph(
                    f"<b>Redevance NSR :</b> {nsr_royalty_pct:.2f}% &nbsp;|&nbsp; "
                    f"<b>Taux d'imposition :</b> {corporate_tax_rate_pct:.2f}% &nbsp;|&nbsp; "
                    f"<b>Différé de remboursement :</b> {int(debt_grace_years)} an(s)",
                    note_style,
                )
            )
        else:
            story.append(
                Paragraph(
                    f"<b>NSR Royalty:</b> {nsr_royalty_pct:.2f}% &nbsp;|&nbsp; "
                    f"<b>Corporate Tax Rate:</b> {corporate_tax_rate_pct:.2f}% &nbsp;|&nbsp; "
                    f"<b>Debt Principal Grace Period:</b> {int(debt_grace_years)} yr(s)",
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
                "3. Facteurs clés de valeur (Analyse Tornado)"
                if is_fr
                else "3. Key Value Drivers (Tornado Sensitivity)",
                banner_style,
            )
        )
        t_data = [
            ["Paramètre du modèle", "VAN basse", "VAN haute", "Amplitude VAN"]
            if is_fr
            else ["Model Driver", "Downside NPV", "Upside NPV", "Total NPV Swing"]
        ]
        for _, r in tornado_df.head(6).iterrows():
            driver = str(r.get("Driver", r.get("Parameter", r.iloc[0]))).replace("( (", "(").replace("((", "(")
            if is_fr:
                for en_k, fr_v in [
                    ("Commodity Price", "Prix des matières premières"),
                    ("AISC/Operating Cost", "Coût AISC / Exploitation"),
                    ("AISC / Operating Cost", "Coût AISC / Exploitation"),
                    ("Head Grade", "Teneur de tête"),
                    ("Metallurgical Recovery", "Récupération métallurgique"),
                    ("Discount / Hurdle Rate", "Taux d'actualisation"),
                    ("Initial CapEx", "CapEx initial"),
                    ("Annual Cash Inflows", "Flux de trésorerie annuels"),
                    ("Loan Interest Rate", "Taux d'intérêt du prêt"),
                ]:
                    driver = driver.replace(en_k, fr_v)
            low_val = r.get("Low NPV", r.get("Downside NPV", r.iloc[1]))
            high_val = r.get("High NPV", r.get("Upside NPV", r.iloc[2]))
            swing = abs(float(high_val) - float(low_val)) if pd.notna(high_val) and pd.notna(low_val) else 0.0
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
        p10 = mc_stats.get("npv_p10", mc_stats.get("p10", float("nan")))
        p50 = mc_stats.get("npv_p50", mc_stats.get("p50", float("nan")))
        p90 = mc_stats.get("npv_p90", mc_stats.get("p90", float("nan")))
        prob_pos = next((mc_stats[k] for k in ("prob_positive", "prob_npv_positive", "prob_positive_npv", "prob_npv_gt_0", "win_rate") if k in mc_stats), float("nan"))
        if is_fr:
            mc_data = [
                ["Centile / Indicateur simulé", "Résultat simulé"],
                ["Scénario pessimiste P10 (10e centile)", f"{currency_symbol}{p10:,.0f}" if pd.notna(p10) else "N/D"],
                ["VAN médiane attendue P50 (50e centile)", f"{currency_symbol}{p50:,.0f}" if pd.notna(p50) else "N/D"],
                ["Scénario optimiste P90 (90e centile)", f"{currency_symbol}{p90:,.0f}" if pd.notna(p90) else "N/D"],
                ["Probabilité de VAN positive (> 0)", f"{prob_pos:.1f}%" if pd.notna(prob_pos) else "N/D"],
            ]
        else:
            mc_data = [
                ["Simulation Percentile / Metric", "Simulated Outcome"],
                ["P10 Downside Case (10th Percentile)", f"{currency_symbol}{p10:,.0f}" if pd.notna(p10) else "N/A"],
                ["P50 Median Expected NPV (50th Percentile)", f"{currency_symbol}{p50:,.0f}" if pd.notna(p50) else "N/A"],
                ["P90 Upside Case (90th Percentile)", f"{currency_symbol}{p90:,.0f}" if pd.notna(p90) else "N/A"],
                ["Probability of Positive NPV (> 0)", f"{prob_pos:.1f}%" if pd.notna(prob_pos) else "N/A"],
            ]
        story.append(_styled_table(mc_data, [320, 220]))
        story.append(Spacer(1, 8))

    if scenario_df is not None and not scenario_df.empty:
        story.append(
            Paragraph(
                "5. Matrice comparative des scénarios"
                if is_fr
                else "5. Executive Scenario Comparison Matrix",
                banner_style,
            )
        )
        cols = list(scenario_df.columns[:5])
        col_w = int(540 / max(1, len(cols)))
        widths = [col_w] * len(cols)
        widths[0] = 540 - sum(widths[1:])
        if is_fr:
            col_fr_map = {
                "Scenario": "Scénario",
                "Assumptions": "Hypothèses",
                "Initial Outlay": "Mise de fonds",
                "Cumulative Net CF": "Flux net cumulé",
                "NPV": "VAN",
                "IRR": "TRI",
            }
            header_row = [col_fr_map.get(str(c), str(c)) for c in cols]
        else:
            header_row = [str(c) for c in cols]
        s_data = [header_row]
        for _, r in scenario_df.iterrows():
            row_cells = []
            for c in cols:
                val = r[c]
                if isinstance(val, (int, float)) and pd.notna(val):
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
    currency="$",
    company_name="Investment Appraisal Corp",
    bankability_result=None,
    nsr_royalty_pct=0.0,
    corporate_tax_rate_pct=0.0,
    debt_grace_years=0,
    tax_waterfall_df=None,
    tornado_df=None,
    mc_stats=None,
    scenario_df=None, lang="English"):
    if lang != "Français":
        lang = st.session_state.get("lang", lang)



    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    story = []

    styles = getSampleStyleSheet()

    company_style = ParagraphStyle(
        "CompanyHeader",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#7F8C8D"),
        alignment=0,
        spaceAfter=4,
    )
    story.append(Paragraph(f"<b>ORGANIZATION:</b> {company_name.upper()}", company_style))
    story.append(Paragraph("<b>REPORT TYPE:</b> Executive Investment Evaluation", company_style))
    story.append(Spacer(1, 10))

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=12,
    )
    story.append(Paragraph(f"Project Appraisal: {selected_scenario}", title_style))
    story.append(Spacer(1, 10))

    data = [
        ["Indicateur" if lang == "Français" else "Metric", "Valeur" if lang == "Français" else "Value"],
        [t["npv_label"], f"{currency}{npv:,.2f}"],
        [t["irr_label"], f"{irr:.2f}%" if not math.isnan(irr) else "N/A"],
        [t["hurdle_rate"], f"{hurdle_rate:.2f}%"],
        [t["net_outlay"], f"{currency}{net_outlay:,.2f}"],
        [t["annual_ds"], f"{currency}{annual_ds:,.2f}"],
    ]

    table = Table(data, colWidths=[240, 210])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ]
        )
    )

    story.append(table)
    _append_institutional_reportlab_sections(
        story=story,
        styles=styles,
        currency_symbol=currency if "currency" in locals() else currency_symbol,
        lang=locals().get("lang", "English"),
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


# --- INITIAL PAGE CONFIG ---
st.set_page_config(page_title="Investment Appraisal Tool", layout="wide")

# --- Infrastructure Deep-Link Presets (kabamba.org Door 04) ---
INFRA_PRESETS = {
    "infra_solar_bess": {
        "label_en": "50 MW Solar + BESS (Base Case)",
        "label_fr": "Solaire 50 MW + BESS (Scénario de base)",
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
        "label_en": "50 MW Solar + BESS (DSCR Stress-Test)",
        "label_fr": "Solaire 50 MW + BESS (Test de résistance DSCR)",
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

if "params_initialized" not in st.session_state:
    qp = st.query_params

    url_lang = qp.get("lang", "en").lower()
    st.session_state["lang"] = "FR" if url_lang == "fr" else "EN"

    url_preset = qp.get("preset", "infra_solar_bess")
    preset_key = url_preset if url_preset in PRESETS else "infra_solar_bess"
    if st.session_state.get("_applied_url_preset") != preset_key:
        # Clear stale widget values so no numbers bleed over from another preset
        for _k in list(st.session_state.keys()):
            if _k not in ("lang", "_applied_url_preset"):
                del st.session_state[_k]
                # Ignore conflicting URL cash-flow/sizing overrides when a valid preset is set
        for _qp_key in ("cfs", "loan", "equity", "rate", "fee", "hurdle"):
            st.query_params.pop(_qp_key, None)
        apply_preset_to_state(st.session_state, preset_key)
        st.session_state["preset_selectbox_unique"] = preset_key
        st.session_state["_applied_url_preset"] = preset_key
    st.session_state["active_preset"] = preset_key

    for k, v in INFRA_PRESETS[preset_key].items():
        if k not in ("label_en", "label_fr"):
            st.session_state[k] = v

    st.session_state["params_initialized"] = True


def on_lang_change():
    st.query_params["lang"] = str(st.session_state["lang"]).lower()


def on_preset_change():
    preset_key = st.session_state["active_preset"]
    st.query_params["preset"] = preset_key
    for k, v in INFRA_PRESETS[preset_key].items():
        if k not in ("label_en", "label_fr"):
            st.session_state[k] = v
# --- End Infrastructure Deep-Link Presets ---


_persona_labels = {
    "Individual / Wealth": (
        "👤 Patrimoine & FIRE" if (locals().get("lang") == "Français") else "👤 Individual & Wealth"
    ),
    "Project / Mining": (
        "⛏️ Projet & Minier" if (locals().get("lang") == "Français") else "⛏️ Project & Mining"
    ),
    "Lender / Credit": (
        "🏦 Prêteur & Crédit" if (locals().get("lang") == "Français") else "🏦 Lender & Credit"
    ),
}
persona_mode = st.segmented_control(
    "Vue / Profil" if (locals().get("lang") == "Français") else "Audience View",
    options=["Individual / Wealth", "Project / Mining", "Lender / Credit"],
    default=st.session_state.get("p45_persona_mode", "Project / Mining"),
    format_func=lambda k: _persona_labels.get(k, k),
    key="p45_persona_selector",
)
if persona_mode:
    st.session_state["p45_persona_mode"] = persona_mode
active_persona = st.session_state.get("p45_persona_mode", "Project / Mining")

p45_is_readonly = str(st.query_params.get("readonly", "0")).strip().lower() in ("1", "true", "yes")
if p45_is_readonly:
    st.info(
        "🔒 **Mode Lecture Seule (Salle des Marchés Partenaire / Prêteur)** — Vue verrouillée pour revue exécutive et export PDF/Excel."
        if (locals().get("lang") == "Français")
        else "🔒 **Read-Only Partner / Lender Deal Room View** — Locked presentation view for executive review and PDF/Excel export."
    )
    st.markdown(
        "<style>[data-testid='stSidebar'] {display: none;}</style>",
        unsafe_allow_html=True,
    )

# Language Selector Logic
if "lang" not in st.session_state:
    st.session_state.lang = "EN"


if "p45_persona_mode" not in st.session_state:
    _view_alias = {
        "individual": "Individual / Wealth",
        "wealth": "Individual / Wealth",
        "fire": "Individual / Wealth",
        "mining": "Project / Mining",
        "project": "Project / Mining",
        "developer": "Project / Mining",
        "lender": "Lender / Credit",
        "credit": "Lender / Credit",
        "bank": "Lender / Credit",
    }
    st.session_state["p45_persona_mode"] = _view_alias.get(locals().get("qp_view", ""), "Project / Mining")

selected_lang = st.sidebar.selectbox(
    "🌐 Language / Langue",
    options=["EN", "FR"],
    format_func=lambda x: "English" if x == "EN" else "Français",
    key="lang_selector",
)
lang = selected_lang
st.session_state.lang = selected_lang

t = TRANSLATIONS[selected_lang]

st.title(t["app_title"])
st.caption(t["app_caption"])

# --- SCENARIO PRESETS DICTIONARY ---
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
    },
    "⚡ 50 MW Solar + BESS (DSCR Stress-Test)": {
        "loan_amount": 45_500_000.0,
        "interest_rate": 7.50,
        "loan_term": 18,
        "discount_fee": 0.0,
        "equity": 19_500_000.0,
        "hurdle": 8.0,
    },
    "⛏ Junior Gold Mining Project": {
        "loan_amount": 2500000.0,
        "interest_rate": 8.5,
        "loan_term": 7,
        "discount_fee": 2.0,
        "equity": 500000.0,
        "hurdle": 12.0,
        "flows": [800000.0, 950000.0, 1100000.0, 1000000.0, 850000.0],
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
    "☀️ Utility-Scale Solar Farm": {
        "loan_amount": 1500000.0,
        "interest_rate": 5.0,
        "loan_term": 5,
        "discount_fee": 1.0,
        "equity": 20000.0,
        "hurdle": 8.0,
        "flows": [35000.0, 35000.0, 35000.0, 35000.0, 35000.0],
    },
}

currency_symbols = {
    "USD ($)": "$",
    "CAD (C$)": "C$",
    "EUR (€)": "€",
    "GBP (£)": "£",
    "AUD (A$)": "A$",
}

# --- SCENARIO SELECTBOX & QUERY PARAMS READING ---
st.sidebar.markdown(f"### {t['preset_header']}")

query_params = st.query_params
qp_view = str(query_params.get("view", "mining")).strip().lower()
qp_lang_raw = query_params.get("lang", None)
if isinstance(qp_lang_raw, list):
    qp_lang_raw = qp_lang_raw[0] if qp_lang_raw else None
lang_map = {"en": "English", "fr": "Français", "English": "English", "Français": "Français"}
qp_lang = lang_map.get(qp_lang_raw)
if qp_lang and "lang" not in st.session_state:
    st.session_state["lang"] = qp_lang
qp_nsr = float(query_params["nsr"]) if "nsr" in query_params else 0.0
qp_tax = float(query_params["tax"]) if "tax" in query_params else 26.5
qp_grace = int(float(query_params["grace"])) if "grace" in query_params else 0
scenario_keys = list(scenarios.keys())

default_param = query_params.get("scenario", scenario_keys[0])
default_index = scenario_keys.index(default_param) if default_param in scenario_keys else 0

# Auto-select preset from ?preset= URL parameter
_preset_url_map = {
    "custom": "👤 Custom / Individual Investor (Default)",
    "mining_copper_10yr": "⛏️ 10-Year Junior Copper Development",
    "mining_gold_junior": "⚱️ Junior Gold Mining Project",
    "credit_senior_facility": "🏦 Senior Project Finance Facility",
    "infra_solar_bess": "⚡ 50 MW Solar + BESS (Base Case)",
    "infra_solar_bess_downside": "⚡ 50 MW Solar + BESS (DSCR Stress-Test)",
    "custom": "👤 Custom / Individual Investor (Default)",
}
_url_preset_key = st.query_params.get("preset", "").lower()
if _url_preset_key in _preset_url_map and _preset_url_map[_url_preset_key] in scenario_keys:
    default_index = scenario_keys.index(_preset_url_map[_url_preset_key])

preset_param = query_params.get("preset")
if (
    preset_param in scenarios
    and st.session_state.get("_applied_preset_qp") != preset_param
):
    st.session_state["preset_selectbox_unique"] = preset_param
    st.session_state["_applied_preset_qp"] = preset_param

selected_preset_key = st.sidebar.selectbox(
    label=t["select_preset"],
    options=scenario_keys,
    index=default_index,
    key="preset_selectbox_unique",
)

selected_scenario = scenarios[selected_preset_key]
_MINING_CACHE_KEYS = (
    "mining_archetype",
    "mining_price_deck",
    "mining_active_price",
    "mining_tonnes",
    "mining_grade",
    "mining_recovery",
    "mining_aisc",
    "mining_life",
    "mining_capex",
)

_MINING_NUMERIC_KEYS = (
    "mining_active_price",
    "mining_tonnes",
    "mining_grade",
    "mining_recovery",
    "mining_aisc",
    "mining_life",
    "mining_capex",
)

def _clear_mining_cache() -> None:
    st.session_state["mining_mode"] = False
    for _k in _MINING_CACHE_KEYS:
        if _k in _MINING_NUMERIC_KEYS:
            st.session_state[_k] = 0.0
        else:
            st.session_state.pop(_k, None)



def _auto_select_mining_archetype(scenario_name: str, scenario: dict) -> None:
    """Sync mining_archetype session state when switching to a mining preset."""
    if not scenario.get("is_mining", False):
        return
    explicit = scenario.get("mining_archetype")
    if explicit:
        st.session_state["mining_archetype"] = explicit
        return
    name_l = (scenario_name or "").lower()
    if "gold" in name_l:
        target_kw = "gold"
    elif "copper" in name_l:
        target_kw = "copper"
    else:
        return
    # Match against whichever archetype dict/list is available in globals()
    for sym in ("MINING_ARCHETYPES", "ARCHETYPES", "MINING_TEMPLATES"):
        pool = globals().get(sym)
        if isinstance(pool, dict):
            for k in pool.keys():
                if target_kw in str(k).lower():
                    st.session_state["mining_archetype"] = k
                    return

def apply_scenario(scenario_name: str, scenario: dict, source: str = "preset") -> None:
    """Apply a scenario dict deterministically without stale query-param or mining leakage."""
    _auto_select_mining_archetype(scenario_name, scenario)
    is_mining = bool(scenario.get("is_mining", False))
    if "mining_mode" in st.session_state:
        st.session_state["mining_mode"] = is_mining
    if not is_mining:
        for k in (
            "mining_archetype",
            "mining_price_deck",
            "mining_active_price",
            "mining_tonnes",
            "mining_grade",
            "mining_recovery",
            "mining_aisc",
            "mining_life",
            "mining_capex",
        ):
            st.session_state.pop(k, None)

    mapping = {
        "loan": ("input_loan_amount", float),
        "rate": ("input_loan_rate", float),
        "term": ("input_loan_term", float),
        "discount_fee": ("input_discount_fee", float),
        "equity": ("input_initial_equity_text", str),
        "hurdle": ("input_hurdle_rate", float),
    }
    for src_key, (state_key, caster) in mapping.items():
        if src_key in scenario and state_key in st.session_state:
            st.session_state[state_key] = caster(scenario[src_key])

    if "cfs" in scenario and "cash_flows" in st.session_state:
        st.session_state["cash_flows"] = list(scenario["cfs"])

    if source == "preset":
        st.query_params["scenario"] = scenario_name
        for stale in ("loan", "equity", "cfs", "rate", "term", "fee"):
            if stale in st.query_params:
                del st.query_params[stale]



if st.session_state.get("_last_applied_preset") != selected_preset_key:
    st.session_state["_last_applied_preset"] = selected_preset_key
    st.session_state["input_loan_amount_text"] = f"{selected_scenario['loan_amount']:.0f}"
    st.session_state["input_interest_rate"] = float(selected_scenario["interest_rate"])
    st.session_state["input_loan_term"] = int(selected_scenario["loan_term"])
    apply_scenario(selected_preset_key, selected_scenario, source="preset")

default_curr = query_params.get("currency", "$")
curr_index = (
    list(currency_symbols.values()).index(default_curr)
    if default_curr in currency_symbols.values()
    else 0
)
selected_currency_label = st.sidebar.selectbox(
    t["select_currency"],
    list(currency_symbols.keys()),
    index=curr_index,
    key="currency_selectbox_unique",
)
currency_symbol = currency_symbols[selected_currency_label]

# Parse inputs directly from query params if available, else fallback to selected scenario preset
default_loan = get_qp_float(query_params, "loan", selected_scenario.get("loan_amount", 500000.0))
default_rate = get_qp_float(query_params, "rate", selected_scenario.get("interest_rate", 6.5))
default_term = get_qp_float(query_params, "term", selected_scenario.get("loan_term", 10.0))
default_fee = get_qp_float(query_params, "fee", selected_scenario.get("discount_fee", 0.0))
default_equity = get_qp_float(query_params, "equity", selected_scenario.get("equity", 50000.0))
default_hurdle = get_qp_float(query_params, "hurdle", selected_scenario.get("hurdle", 8.0))

custom_cfs_raw = query_params.get("cfs", "")
if custom_cfs_raw:
    try:
        url_flows = [float(x.strip()) for x in custom_cfs_raw.split(",")]
    except ValueError:
        url_flows = selected_scenario.get("flows", [])
else:
    url_flows = selected_scenario.get("flows", [])

# --- 1. LOAN SETUP ---
st.sidebar.header(t["loan_header"])

loan_amount_raw = st.sidebar.text_input(
    label=t["loan_amount"],
    value=f"{default_loan:,.2f}",
    help=t["loan_amount_help"],
    key="input_loan_amount_text",
)
loan_amount = parse_number(loan_amount_raw, default=default_loan)

interest_rate = (
    st.sidebar.number_input(
        t["interest_rate"],
        value=default_rate,
        step=0.25,
        help=t["interest_rate_help"],
        key="input_interest_rate",
    )
    / 100
)

loan_term = st.sidebar.number_input(
    label=t["loan_term"],
    min_value=1.0,
    max_value=50.0,
    value=default_term,
    step=1.0,
    help=t["loan_term_help"],
    key="input_loan_term",
)

discount_fee_pct = (
    st.sidebar.number_input(
        t["discount_fee"],
        value=default_fee,
        step=0.1,
        help=t["discount_fee_help"],
        key="input_discount_fee",
    )
    / 100
)

# --- 2. INVESTMENT METRICS ---
st.sidebar.header(t["metrics_header"])

initial_equity_raw = st.sidebar.text_input(
    label=t["initial_equity"],
    value=f"{default_equity:,.2f}",
    help=t["initial_equity_help"],
    key="input_initial_equity_text",
)
initial_equity = parse_number(initial_equity_raw, default=default_equity)

hurdle_rate = (
    st.sidebar.number_input(
        t["hurdle_rate"],
        value=default_hurdle,
        step=0.5,
        help=t["hurdle_rate_help"],
        key="input_hurdle_rate",
    )
    / 100
)

st.sidebar.markdown("---")
st.sidebar.subheader("🏛️ Royalty, Tax & Debt Grace")

nsr_royalty_pct = st.sidebar.slider(
    "Redevance NSR (%)" if lang == "Français" else "Redevance NSR (%)" if lang == "Français" else "Redevance NSR (%)" if lang == "Français" else "NSR Royalty (%)",
    min_value=0.0,
    max_value=10.0,
    value=0.0,
    step=0.25,
    help="Net Smelter Return (NSR) top-line royalty deducted from gross revenue.",
)

corporate_tax_rate_pct = st.sidebar.slider(
    "Taux d'imposition des sociétés (%)" if lang == "Français" else "Taux d'imposition des sociétés (%)" if lang == "Français" else "Taux d'imposition des sociétés (%)" if lang == "Français" else "Taux d'impôt sur les sociétés (%)" if lang == "Français" else "Corporate Income Tax Rate (%)",
    min_value=0.0,
    max_value=45.0,
    value=26.5,
    step=0.5,
    help="Applied to positive taxable income after straight-line CapEx depreciation & interest shield.",
)

debt_grace_years = st.sidebar.number_input(
    "Différé de remboursement du capital (Années)" if lang == "Français" else "Différé de remboursement du capital (Années)" if lang == "Français" else "Différé de remboursement du capital (Années)" if lang == "Français" else "Période de grâce du capital (Années)" if lang == "Français" else "Debt Principal Grace Period (Years)",
    min_value=0,
    max_value=max(0, int(loan_term) - 1) if loan_term > 1 else 0,
    value=0,
    step=1,
    help="Interest-only construction/ramp-up period before principal amortization starts.",
)

# --- Advanced Financing & Compounding Setup ---
with st.sidebar.expander(t["advanced_setup"]):
    compounding_freq = st.selectbox(
        t["compounding_freq"],
        ["Annual", "Semi-Annual", "Quarterly", "Monthly"],
        index=0,
        help=t["compounding_help"],
    )
    eval_mode = st.radio(
        t["eval_mode"],
        [t["mode_income"], t["mode_lease"]],
        help=t["eval_help"],
    )

freq_map = {"Annual": 1, "Semi-Annual": 2, "Quarterly": 4, "Monthly": 12}
m = freq_map[compounding_freq]
periodic_rate = hurdle_rate / m

# --- BASE LOAN & DEBT SERVICE CALCULATIONS ---
net_loan_proceeds = loan_amount * (1 - discount_fee_pct)
monthly_interest_rate = interest_rate / 12
total_months = int(loan_term * 12)

if loan_amount > 0 and monthly_interest_rate > 0:
    monthly_payment = float(-npf.pmt(monthly_interest_rate, total_months, loan_amount))
elif loan_amount > 0:
    monthly_payment = float(loan_amount / max(1, total_months))
else:
    monthly_payment = 0.0
annual_debt_service = monthly_payment * 12

# --- MODE SWITCH: STANDARD VS. GUIDED JUNIOR MINING TEMPLATE ---
mining_toggle_label = (
    "⛏️ Guided Junior Mining Template Mode (Ramp-Up → Steady-State → Closure)"
    if lang == "EN"
    else "⛏️ Mode Modèle Minier Guidé (Montée en puissance → Régime permanent → Fermeture)"
)
_preset_key = str(
    globals().get("selected_preset_key")
    or st.session_state.get("preset")
    or st.query_params.get("preset")
    or ""
)
_scen_obj = globals().get("selected_scenario")
if isinstance(_scen_obj, dict) and "is_mining" in _scen_obj:
    _is_mining_preset = bool(_scen_obj["is_mining"])
elif _preset_key:
    _is_mining_preset = _preset_key.startswith("mining_")
else:
    _is_mining_preset = False

if not _is_mining_preset:
    if "_clear_mining_cache" in globals():
        _clear_mining_cache()
    use_mining_template = False
else:
    _preset_key = str(
    globals().get("selected_preset_key")
    or st.session_state.get("preset")
    or st.query_params.get("preset")
    or ""
)
_scen_obj = globals().get("selected_scenario")
if isinstance(_scen_obj, dict) and "is_mining" in _scen_obj:
    _is_mining_preset = bool(_scen_obj["is_mining"])
elif _preset_key:
    _is_mining_preset = _preset_key.startswith("mining_")
else:
    _is_mining_preset = False

if not _is_mining_preset:
    if "_clear_mining_cache" in globals():
        _clear_mining_cache()
    use_mining_template = False
else:
    use_mining_template = st.toggle(mining_toggle_label, value=True)

if not use_mining_template:
    st.subheader(t["expected_cf"])
    cash_flows = []
    cols = st.columns(min(int(loan_term), 5))

    for year in range(1, int(loan_term) + 1):
        with cols[(year - 1) % len(cols)]:
            if year <= len(url_flows):
                default_cf = float(url_flows[year - 1])
            else:
                def _get_preset_cf(year_idx: int, default: float = 0.0) -> float:
                    for _src in (st.session_state.get('preset_cash_flows'), st.session_state.get('cash_flows')):
                        if isinstance(_src, (list, tuple)) and year_idx < len(_src):
                            try:
                                return float(_src[year_idx])
                            except (TypeError, ValueError):
                                pass
                    for _k in ('selected_scenario', 'active_scenario'):
                        _scen = globals().get(_k)
                        if isinstance(_scen, dict):
                            for _fk in ('cash_flows', 'cfs', 'annual_noi'):
                                _vals = _scen.get(_fk)
                                if isinstance(_vals, (list, tuple)) and year_idx < len(_vals):
                                    try:
                                        return float(_vals[year_idx])
                                    except (TypeError, ValueError):
                                        pass
                    return float(default)
                _cf_list = (
                    st.session_state.get('preset_cash_flows')
                    or st.session_state.get('cash_flows')
                    or (globals().get('selected_scenario') or {}).get('cash_flows')
                    or (globals().get('selected_scenario') or {}).get('cfs')
                    or (globals().get('selected_scenario') or {}).get('annual_noi')
                    or [0.0]
                )
                _cf_series = _cf_list if isinstance(_cf_list, (list, tuple)) and len(_cf_list) > 0 else [0.0]
                _cf_pos = locals().get('i', 0)
                _cf_idx = min(_cf_pos, len(_cf_series) - 1) if isinstance(_cf_pos, int) else 0
                default_cf = float(url_flows[-1]) if url_flows else float(_cf_series[_cf_idx])

            cf_raw = st.text_input(
                label=t["year_noi"].format(year),
                value=f"{default_cf:,.2f}",
                key=f"cf_text_{year}",
            )

            cf_val = parse_number(cf_raw, default=default_cf)
            cash_flows.append(cf_val)
else:
    # --- PRIORITY 1: GUIDED JUNIOR MINING TEMPLATE & FULL OVERRIDE ---
    archetype_keys = list(MINING_ARCHETYPES.keys())
    _url_preset_key = st.query_params.get("preset", "").strip()
    _url_preset_map = {
        "mining_gold_junior": "small_scale_gold",
        "credit_senior_facility": "open_pit_copper",
        "infra_solar_bess": "open_pit_copper",
        "infra_solar_bess_downside": "open_pit_copper",
    }
    _mapped_arch = _url_preset_map.get(_url_preset_key)
    _arch_default_idx = archetype_keys.index(_mapped_arch) if _mapped_arch in archetype_keys else 0
    if _url_preset_key in _url_preset_map:
        st.caption(f"Preset loaded from URL: `{_url_preset_key}`")
    selected_arch = st.selectbox(
        "Mining Archetype" if lang == "EN" else "Archétype Minier",
        options=archetype_keys,
        format_func=lambda k: MINING_ARCHETYPES[k]["label"][lang],
        key="mining_archetype_select",
        index=_arch_default_idx,
    )

    arch_cfg = MINING_ARCHETYPES[selected_arch]
    defaults = arch_cfg["defaults"]
    is_copper = selected_arch == "open_pit_copper"

    # Commodity Price Deck + Active Spot/Deck Price Input
    deck_col1, deck_col2 = st.columns([2, 1])
    with deck_col1:
        price_deck = st.radio(
            f"Commodity Price Deck ({arch_cfg['commodity']} - {arch_cfg['price_unit']})"
            if lang == "EN"
            else f"Scénario de Prix ({arch_cfg['commodity']} - {arch_cfg['price_unit']})",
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

    # 6 High-Level Operational Inputs
    c1, c2, c3 = st.columns(3)
    with c1:
        annual_tonnes = st.number_input(
            "Steady-State Tonnes / Yr" if lang == "EN" else "Tonnes / An (Croisière)",
            min_value=1_000.0,
            value=float(defaults["annual_tonnes"]),
            step=50_000.0 if is_copper else 10_000.0,
            key=f"tonnes_{selected_arch}",
        )
        aisc_per_unit = st.number_input(
            f"AISC ({arch_cfg['price_unit']})",
            min_value=0.0,
            value=float(defaults["aisc_per_unit"]),
            step=0.10 if is_copper else 25.0,
            key=f"aisc_{selected_arch}",
        )

    with c2:
        default_grade = defaults["grade_pct"] if is_copper else defaults["grade_g_t"]
        grade_label = "Head Grade (% Cu)" if is_copper else "Head Grade (g/t Au)"
        grade_value = st.number_input(
            grade_label,
            min_value=0.01,
            value=float(default_grade),
            step=0.05 if is_copper else 0.10,
            key=f"grade_{selected_arch}",
        )
        mine_life_years = st.number_input(
            "Mine Life (Years)" if lang == "EN" else "Durée de Vie (Ans)",
            min_value=1,
            max_value=30,
            value=int(defaults["mine_life_years"]),
            step=1,
            key=f"mine_life_{selected_arch}",
        )

    with c3:
        recovery_pct = st.number_input(
            "Metallurgical Recovery (%)"
            if lang == "EN"
            else "Récupération Métallurgique (%)",
            min_value=1.0,
            max_value=100.0,
            value=float(defaults["recovery_pct"]),
            step=0.5,
            key=f"recovery_{selected_arch}",
        )
        template_capex = st.number_input(
            "Initial CapEx ($)" if lang == "EN" else "CapEx Initial ($)",
            min_value=0.0,
            value=float(defaults["capex"]),
            step=1_000_000.0,
            key=f"capex_{selected_arch}",
        )

    # Regenerate base schedule only when template inputs change (preserves manual cell edits)
    current_sig = (
        selected_arch,
        price_deck,
        commodity_price,
        annual_tonnes,
        grade_value,
        recovery_pct,
        aisc_per_unit,
        int(mine_life_years),
        template_capex,
    )

    if (
        "mining_base_df" not in st.session_state
        or st.session_state.get("mining_template_sig") != current_sig
    ):
        st.session_state["mining_base_df"] = generate_mining_schedule(
            archetype_key=selected_arch,
            annual_tonnes=annual_tonnes,
            grade_value=grade_value,
            recovery_pct=recovery_pct,
            aisc_per_unit=aisc_per_unit,
            mine_life_years=int(mine_life_years),
            capex=template_capex,
            commodity_price=commodity_price,
            closure_pct_of_capex=defaults["closure_pct_of_capex"],
            ramp_up_factor=defaults["ramp_up_factor"],
            closure_factor=defaults["closure_factor"],
        )
        st.session_state["mining_template_sig"] = current_sig

    # Button to reset manual table edits back to template defaults
    hdr_col, reset_col = st.columns([4, 1])
    with hdr_col:
        st.caption(
            "Edit any cell below to override individual years (Annual NOI feeds directly into NPV, IRR & DSCR)."
            if lang == "EN"
            else "Modifiez n'importe quelle cellule ci-dessous pour ajuster chaque année (le NOI annuel alimente VAN, TRI et DSCR)."
        )
    with reset_col:
        if st.button("Reset Table" if lang == "EN" else "Réinitialiser", use_container_width=True):
            st.session_state["mining_template_sig"] = None
            st.rerun()

    # Full Year-by-Year Override Grid
    edited_mining_df = st.data_editor(
        st.session_state["mining_base_df"],
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        disabled=["Year"],
        column_config={
            "Year": st.column_config.NumberColumn("Year", format="%d"),
            "Phase": st.column_config.SelectboxColumn(
                "Phase", options=["Ramp-Up", "Steady-State", "Closure"]
            ),
            "Tonnes_Milled": st.column_config.NumberColumn("Tonnes Milled", format="%,.0f"),
            "Payable_Metal": st.column_config.NumberColumn(
                f"Payable ({'lbs' if is_copper else 'oz'})", format="%,.0f"
            ),
            "Gross_Revenue": st.column_config.NumberColumn("Gross Revenue ($)", format="$%,.0f"),
            "AISC_Cost": st.column_config.NumberColumn("AISC Cost ($)", format="$%,.0f"),
            "Closure_Reserve": st.column_config.NumberColumn("Closure ($)", format="$%,.0f"),
            "Annual_NOI": st.column_config.NumberColumn("Annual NOI ($)", format="$%,.0f"),
        },
        key="mining_schedule_editor",
    )

    # Scale debt, equity & annual debt service to match the Mining Template CapEx
    sidebar_total_cap = max(1.0, loan_amount + initial_equity)
    debt_ratio = loan_amount / sidebar_total_cap
    loan_amount = template_capex * debt_ratio
    initial_equity = template_capex * (1.0 - debt_ratio)
    if loan_amount > 0 and monthly_interest_rate > 0:
        annual_debt_service = float(-npf.pmt(monthly_interest_rate, total_months, loan_amount) * 12)
    elif loan_amount > 0:
        annual_debt_service = float(loan_amount / max(1, loan_term))
    else:
        annual_debt_service = 0.0

    # Pull Annual NOI from the mining grid and align horizon with loan_term
    cash_flows = edited_mining_df["Annual_NOI"].astype(float).tolist()
    horizon_years = max(len(cash_flows), int(loan_term))
    if len(cash_flows) < horizon_years:
        cash_flows = cash_flows + [0.0] * (horizon_years - len(cash_flows))

# --- QUERY PARAMS & PERMALINK SYNC ---
cfs_str = ",".join([f"{cf:.2f}" for cf in cash_flows])

permalink_params = {
    "scenario": selected_preset_key,
    "currency": currency_symbol,
    "loan": f"{loan_amount:.2f}",
    "rate": f"{interest_rate * 100:.2f}",
    "term": f"{loan_term:.0f}",
    "fee": f"{discount_fee_pct * 100:.2f}",
    "equity": f"{initial_equity:.2f}",
    "hurdle": f"{hurdle_rate * 100:.2f}",
    "cfs": cfs_str,
}

_preset_active = st.session_state.get("_applied_url_preset") in globals().get("SCENARIOS", globals().get("PRESETS", {})) or (
    "selected_preset_key" in locals() and selected_preset_key in SCENARIOS and st.session_state.get("scenario_mode") != "custom"
)
if _preset_active:
    for _k in ("loan", "equity", "cfs", "rate", "term", "fee"):
        permalink_params.pop(_k, None)
    for _k in ("loan", "equity", "cfs", "rate", "term", "fee"):
        if _k in st.query_params:
            del st.query_params[_k]
st.query_params.update(permalink_params)

base_url = "https://kabamba-appraisal-tool.streamlit.app/?"
param_str = "&".join([f"{k}={v.replace(' ', '%20')}" for k, v in permalink_params.items()])
share_url = base_url + param_str

# --- SIDEBAR FOOTER (SUPPORT & PERMALINK) ---
st.sidebar.markdown("---")
st.sidebar.subheader(t["support_title"])
st.sidebar.markdown(
    """
    <a href="https://buymeacoffee.com/Kabamba" target="_blank">
        <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 45px !important;width: 160px !important;" >
    </a>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("---")
st.sidebar.subheader(t["share_title"])
st.sidebar.code(share_url, language="text")
st.sidebar.caption(t["share_caption"])

st.sidebar.markdown("---")
st.sidebar.markdown(t["feedback_text"])

# --- CALCULATE OUTLAYS & CASH FLOW STREAMS (RUNS FOR BOTH MODES) ---
total_initial_outlay = initial_equity + (loan_amount * discount_fee_pct)
# --- PRIORITY 3B: APPLY DEBT GRACE PERIOD, NSR ROYALTY & AFTER-TAX WATERFALL ---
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
    debt_schedule = [
        grace_payments[yr - 1] if yr <= len(grace_payments) else 0.0
        for yr in range(1, len(cash_flows) + 1)
    ]
else:
    debt_schedule = [
        annual_debt_service if yr <= int(loan_term) else 0.0
        for yr in range(1, len(cash_flows) + 1)
    ]

pre_tax_cash_flows = list(cash_flows)
cash_flows, tax_waterfall_df = apply_royalty_and_tax_waterfall(
    pre_tax_cash_flows=pre_tax_cash_flows,
    total_initial_outlay=total_initial_outlay,
    nsr_royalty_pct=nsr_royalty_pct,
    corporate_tax_rate_pct=corporate_tax_rate_pct,
    use_mining_template=use_mining_template,
    mining_df=edited_mining_df if use_mining_template else None,
    debt_schedule=grace_df if not grace_df.empty else None,
    tax_shield_interest=True,
)
net_cash_flows = [cf - ds for cf, ds in zip(cash_flows, debt_schedule)]
full_cash_stream = [-total_initial_outlay] + net_cash_flows

# --- RESULTS & PERFORMANCE CALCULATIONS ---
if eval_mode == t["mode_lease"]:
    npv = (
        sum(cf / ((1 + periodic_rate) ** (yr * m)) for yr, cf in enumerate(cash_flows, 1))
        - total_initial_outlay
    )
    irr = None
else:
    npv = float(npf.npv(hurdle_rate, full_cash_stream))
    raw_irr = compute_robust_irr(full_cash_stream, hurdle_rate)
    irr = float(raw_irr) if (raw_irr is not None and not np.isnan(raw_irr)) else None

# Render Metric Cards with Dynamic Labels
st.markdown("---")
st.subheader(t["results_header"])
m1, m2, m3, m4 = st.columns(4)
m1.metric(t["annual_ds"], f"{currency_symbol}{annual_debt_service:,.2f}")
m2.metric(t["net_outlay"], f"{currency_symbol}{total_initial_outlay:,.2f}")

if eval_mode == t["mode_lease"]:
    m3.metric(t["npc_label"], f"{currency_symbol}{abs(npv):,.2f}")
    m4.metric(t["irr_label"], t["irr_na"])
else:
    m3.metric(t["npv_label"], f"{currency_symbol}{npv:,.2f}")
    m4.metric(t["irr_label"], f"{irr * 100:.2f}%" if irr is not None and not math.isnan(irr) else "N/A")

df = pd.DataFrame(
    {
        "Year": list(range(1, len(cash_flows) + 1)),
        "Operating Cash Flow (NOI)": cash_flows,
        "Debt Service": debt_schedule,
        "Net Cash Flow": net_cash_flows,
    }
)
fig = px.bar(
    df,
    x="Year",
    y=["Operating Cash Flow (NOI)", "Debt Service"],
    barmode="group",
    title=t["chart_title"],
)
st.plotly_chart(fig, use_container_width=True)
st.dataframe(df, use_container_width=True)
if not tax_waterfall_df.empty and (nsr_royalty_pct > 0 or corporate_tax_rate_pct > 0):
    with st.expander("🏛️ Voir la cascade de redevances NSR et flux après impôt" if lang == "Français" else "🏛️ Voir la cascade redevance NSR et flux après impôts" if lang == "Français" else "🏛️ View NSR Royalty & After-Tax Cash Flow Waterfall", expanded=False):
        fmt_waterfall = tax_waterfall_df.copy()
        for col in [
            "Pre-Tax / Pre-Royalty CF",
            "NSR Royalty",
            "Depreciation Shield",
            "Taxable Income",
            "Corporate Tax",
            "After-Tax Net CF",
        ]:
            fmt_waterfall[col] = fmt_waterfall[col].map(lambda x: f"{currency_symbol}{x:,.0f}")
        st.dataframe(fmt_waterfall, use_container_width=True, hide_index=True)

# --- SUMMARY DATAFRAME FOR CSV & PDF DOWNLOAD ---
df_summary = pd.DataFrame(
    {
        "Indicateur" if lang == "Français" else "Metric": [
            t["loan_amount"],
            t["net_outlay"],
            t["annual_ds"],
            t["npv_label"],
            t["irr_label"],
            t["hurdle_rate"],
        ],
        "Valeur" if lang == "Français" else "Value": [
            f"{currency_symbol}{loan_amount:,.2f}",
            f"{currency_symbol}{total_initial_outlay:,.2f}",
            f"{currency_symbol}{annual_debt_service:,.2f}",
            f"{currency_symbol}{npv:,.2f}",
            f"{irr * 100:.2f}%" if irr is not None and not math.isnan(irr) else "N/A",
            f"{hurdle_rate * 100:.2f}%",
        ],
    }
)
company_name = st.text_input(t["org_name_label"], value="Investment Appraisal Corp")
st.download_button(
        label=t["dl_csv"],
        data=df_summary.to_csv(index=False),
        file_name=f"{selected_preset_key.replace(' ', '_')}_Summary.csv",
        mime="text/csv",
        key="csv_download_btn",
    )
# --- PRIORITY 3C: MULTI-SHEET EXCEL DEAL BOOK (.XLSX) EXPORT ---
excel_summary_rows = [
    ("Valuation", "Initial Capital Outlay", f"{currency_symbol}{total_initial_outlay:,.2f}"),
    ("Valuation", "Net Present Value (NPV)", f"{currency_symbol}{npv:,.2f}"),
    ("Valuation", "Internal Rate of Return (IRR)", f"{irr * 100:.2f}%" if (irr is not None and isinstance(irr, (int, float, np.number)) and not np.isnan(irr)) else "N/A"),
    ("Valuation", "Discount / Hurdle Rate", f"{hurdle_rate * 100:.2f}%"),
    ("Capital & Structuring", "Debt Financing Amount", f"{currency_symbol}{loan_amount:,.2f}"),
    ("Capital & Structuring", "Interest Rate", f"{interest_rate * 100:.2f}%"),
    ("Capital & Structuring", "Loan Term (Years)", int(loan_term)),
    ("Capital & Structuring", "Debt Grace Period (Years)", int(debt_grace_years)),
    ("Capital & Structuring", "Redevance NSR (%)" if lang == "Français" else "Redevance NSR (%)" if lang == "Français" else "Redevance NSR (%)" if lang == "Français" else "NSR Royalty (%)", f"{nsr_royalty_pct:.2f}%"),
    ("Capital & Structuring", "Taux d'imposition des sociétés (%)" if lang == "Français" else "Taux d'imposition des sociétés (%)" if lang == "Français" else "Taux d'imposition des sociétés (%)" if lang == "Français" else "Taux d'impôt sur les sociétés (%)" if lang == "Français" else "Corporate Income Tax Rate (%)", f"{corporate_tax_rate_pct:.2f}%"),
]

# Safely pull Bankability, Tornado, Scenario & Snapshot tables if defined in current run
_bank_res = locals().get("bankability_result") or locals().get("bank_metrics")
if isinstance(_bank_res, dict):
    if "min_dscr" in _bank_res and not np.isnan(_bank_res["min_dscr"]):
        excel_summary_rows.append(("Bankability", "Minimum DSCR", f"{_bank_res['min_dscr']:.2f}x"))
    if "llcr" in _bank_res and not np.isnan(_bank_res["llcr"]):
        excel_summary_rows.append(("Bankability", "Loan Life Coverage Ratio (LLCR)", f"{_bank_res['llcr']:.2f}x"))
    if "status" in _bank_res:
        excel_summary_rows.append(("Bankability", "Covenant Assessment", str(_bank_res["status"])))

_tornado_export = locals().get("tornado_df")
_scenario_export = locals().get("three_case_df") or locals().get("scenario_df")
_snapshots_export = (
    pd.DataFrame(st.session_state["deal_snapshots"])
    if "deal_snapshots" in st.session_state and st.session_state["deal_snapshots"]
    else None
)

excel_bytes = build_excel_deal_book(
    org_name=locals().get("org_name", "Investment Appraisal"),
    currency_symbol=currency_symbol,
    summary_metrics=excel_summary_rows,
    cash_flow_df=df if "df" in locals() else pd.DataFrame(),
    tax_waterfall_df=tax_waterfall_df if "tax_waterfall_df" in locals() else None,
    tornado_df=_tornado_export,
    scenario_df=_scenario_export,
    snapshots_df=_snapshots_export,
)

st.download_button(
    label="📊 Télécharger le classeur financier Excel (.xlsx)" if lang == "Français" else "📊 Télécharger le classeur financier Excel (.xlsx)" if lang == "Français" else "📊 Télécharger le classeur financier Excel (.xlsx)" if lang == "Français" else "📊 Download Multi-Sheet Excel Deal Book (.xlsx)",
    data=excel_bytes,
    file_name="Investment_Appraisal_Deal_Book.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True,
)
# --- NPV SENSITIVITY CHART ---
st.markdown("---")
st.subheader(t["sensitivity_header"])
rates = [r / 100 for r in range(1, 30)]
npvs = [npf.npv(r, full_cash_stream) for r in rates]
sens_df = pd.DataFrame({"Discount Rate (%)": [r * 100 for r in rates], "NPV ($)": npvs})
sens_fig = px.line(sens_df, x="Discount Rate (%)", y="NPV ($)", title=t["sensitivity_title"])
sens_fig.add_hline(y=0, line_dash="dash", line_color="red")
st.plotly_chart(sens_fig, use_container_width=True)

# ==============================================================================
# 💎 STEP 1: INSTITUTIONAL RISK & DSCR AUDIT MODULE (BILINGUAL)
# ==============================================================================
st.markdown("---")
st.markdown(f"## {t.get('audit_title', '💎 Institutional Risk & DSCR Audit')}")
st.caption(
    t.get(
        "audit_caption",
        "Evaluate debt service safety buffers and revenue stress sensitivity across operational lifecycles.",
    )
)
with st.expander(t.get("audit_expander", "📊 Debt Service Coverage & Sensitivity Matrix"), expanded=True):
    col_rev, col_metrics = st.columns([1, 1])
    with col_rev:
        st.subheader(t.get("stress_inputs", "Live Stress Inputs"))

        revenue_stress = st.slider(
            t.get("rev_stress_label", "Revenue / Commodity Spot Price Stress (%)"),
            min_value=-30,
            max_value=30,
            value=0,
            step=5,
            help=t.get(
                "rev_stress_help",
                "Simulates market price shifts (e.g., Gold spot adjustments relative to baseline).",
            ),
        )

        cost_stress = st.slider(
            t.get("cost_stress_label", "OPEX Cost Inflation Stress (%)"),
            min_value=-20,
            max_value=40,
            value=0,
            step=5,
            help=t.get(
                "cost_stress_help",
                "Simulates operational cost overruns or supply chain inflation.",
            ),
        )

    # Dynamic Stress & DSCR Calculations
    stress_multiplier = 1.0 + (revenue_stress / 100.0) - (cost_stress / 100.0)
    rate_decimal = (hurdle_rate / 100.0) if hurdle_rate > 1.0 else hurdle_rate

    stressed_op_cfs = [cf * stress_multiplier for cf in cash_flows]
    stressed_net_cfs = [cf - ds for cf, ds in zip(stressed_op_cfs, debt_schedule)]
    stressed_stream = [-total_initial_outlay] + stressed_net_cfs
    stressed_npv = float(npf.npv(rate_decimal, stressed_stream))

    active_debt_years = [
        op_cf / ds for op_cf, ds in zip(stressed_op_cfs, debt_schedule) if ds > 0
    ]
    if active_debt_years:
        live_dscr = float(np.mean(active_debt_years))
    else:
        live_dscr = 1.45 * stress_multiplier

    with col_metrics:
        st.subheader(t.get("valuation_impact", "Valuation Impact"))

        st.metric(
            label=f"{t.get('stressed_npv_label', 'Stressed NPV')} (@ {rate_decimal * 100:.1f}% Hurdle)",
            value=f"{currency_symbol}{stressed_npv:,.2f}",
            delta=f"{revenue_stress - cost_stress}% {t.get('net_stress_shift', 'Net Stress Shift')}",
            delta_color="normal" if (revenue_stress - cost_stress) >= 0 else "inverse",
        )

        st.markdown(t.get("covenant_status", "**Senior Debt Covenants Status:**"))
        if live_dscr >= 1.30:
            st.success(
                t.get(
                    "dscr_success",
                    "✅ Peak DSCR Protection: **{dscr:.2f}x** (Exceeds 1.30x Banking Standard)",
                ).format(dscr=live_dscr)
            )
        elif live_dscr >= 1.0:
            st.warning(
                t.get(
                    "dscr_warning",
                    "⚠️ Debt Coverage Tight: **{dscr:.2f}x** (Breaches 1.30x covenant buffer)",
                ).format(dscr=live_dscr)
            )
        else:
            st.error(
                t.get(
                    "dscr_error",
                    "🚨 DSCR Deficit: **{dscr:.2f}x** (Requires Debt Service Reserve Fund drawdown)",
                ).format(dscr=live_dscr)
            )

    st.info(
        t.get(
            "audit_note",
            "💡 **Institutional Audit Note:** Senior lenders require minimum Debt Service Coverage Ratios (DSCR) of **1.25x–1.35x**.",
        )
    )

    # ==============================================================================
# 🧠 PRIORITY 2: DECISION INTELLIGENCE (BANKABILITY, TORNADO & MONTE CARLO)
# ==============================================================================
st.markdown("---")
st.markdown("## 🧠 Decision Intelligence & Credit Committee Screening")
st.caption("Audit automatisé de bancabilité de la dette senior, analyse Tornado classée et modélisation stochastique Monte Carlo." if lang == "Français" else "Automated senior-debt bankability audit, ranked Tornado sensitivity, and stochastic Monte Carlo risk modeling.")

# 1. Automated Bankability / Covenant Flag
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

b_col1, b_col2, b_col3, b_col4 = st.columns([1.4, 1, 1, 1])
with b_col1:
    if bankability["badge"] == "success":
        st.success(f"### 🏦 Status: {bankability['status']}")
    elif bankability["badge"] == "warning":
        st.warning(f"### ⚠️ Status: {bankability['status']}")
    else:
        st.error(f"### 🚨 Status: {bankability['status']}")

b_col2.metric(
    "Minimum DSCR",
    f"{bankability['min_dscr']:.2f}x",
    help="Senior lenders typically require >= 1.25x–1.35x",
)
b_col3.metric(
    "LLCR",
    f"{bankability['llcr']:.2f}x" if not np.isnan(bankability["llcr"]) else "N/A",
    help="Loan Life Coverage Ratio = PV(CFADS over loan tenor) / Initial Debt",
)
b_col4.metric(
    "Equity Payback",
    f"{bankability['payback_year']:.1f} yrs" if bankability["payback_year"] is not None else "Unrecovered",
)

for r in bankability["reasons_fail"]:
    st.markdown(f"- ❌ {r}")
for r in bankability["reasons_warn"]:
    st.markdown(f"- ⚠️ {r}")
for r in bankability["reasons_pass"]:
    st.markdown(f"- ✅ {r}")

# 2. Tabs for Tornado Sensitivity & Monte Carlo Simulation
tab_tornado, tab_mc = st.tabs(
    ["🌪️ Classement des Facteurs Tornado" if lang == "Français" else "🌪️ Tornado Driver Ranking", "🎲 Simulation Monte Carlo (500 à 1 000 tirages)" if lang == "Français" else "🎲 Monte Carlo Simulation (500–1,000 Draws)"]
)

with tab_tornado:
    shock_pct = (
        st.slider("Choc de perturbation des paramètres (±%)" if lang == "Français" else "Parameter Perturbation Shock (±%)", min_value=5, max_value=30, value=15, step=5)
        / 100.0
    )
    sidebar_total_cap = max(1.0, loan_amount + initial_equity)
    debt_ratio_val = loan_amount / sidebar_total_cap

    tornado_df = run_tornado_analysis(
        use_mining_template=use_mining_template,
        base_npv=npv,
        base_irr=irr,
        hurdle_rate=hurdle_rate,
        cash_flows=cash_flows,
        total_initial_outlay=total_initial_outlay,
        debt_schedule=debt_schedule,
        mining_df=edited_mining_df if use_mining_template else None,
        base_capex=float(template_capex) if use_mining_template else total_initial_outlay,
        debt_ratio=debt_ratio_val,
        discount_fee_pct=discount_fee_pct,
        monthly_interest_rate=monthly_interest_rate,
        total_months=total_months,
        loan_term=loan_term,
        shock_pct=shock_pct,
    )

    top_drivers = tornado_df.head(5)
    st.markdown("**Top Value Drivers (Ranked by NPV & IRR Swing):**")
    for idx, row in top_drivers.iterrows():
        st.markdown(
            f"**#{idx + 1} {row['Driver']}** — NPV Swing: **{currency_symbol}{row['NPV_Swing']:,.0f}** "
            f"| IRR Swing: **{row['IRR_Swing_Pct']:.1f} percentage pts**"
        )

    tornado_plot_df = top_drivers.iloc[::-1]
    t_fig = go.Figure()
    t_fig.add_trace(
        go.Bar(
            y=tornado_plot_df["Driver"],
            x=tornado_plot_df["Downside_Delta"],
            name="Downside Impact",
            orientation="h",
            marker_color="#EF4444",
        )
    )
    t_fig.add_trace(
        go.Bar(
            y=tornado_plot_df["Driver"],
            x=tornado_plot_df["Upside_Delta"],
            name="Upside Impact",
            orientation="h",
            marker_color="#10B981",
        )
    )
    t_fig.update_layout(
        title=f"Tornado Chart: NPV Delta vs. Base ({currency_symbol}{npv:,.0f})",
        barmode="overlay",
        xaxis_title=f"NPV Change ({currency_symbol})",
        height=360,
    )
    st.plotly_chart(t_fig, use_container_width=True)

with tab_mc:
    mc_c1, mc_c2, mc_c3, mc_c4, mc_c5 = st.columns(5)
    n_sims = mc_c1.select_slider("Simulations", options=[500, 750, 1000], value=1000)
    price_vol = mc_c2.slider("Price Volatility (±σ %)", 5, 35, 15, 5) / 100.0
    opex_vol = mc_c3.slider("OPEX Volatility (±σ %)", 5, 30, 10, 5) / 100.0
    grade_vol = mc_c4.slider("Grade Volatility (±σ %)", 2, 25, 8, 2) / 100.0
    rec_vol = mc_c5.slider("Recovery Vol (±σ %)", 1, 15, 4, 1) / 100.0

    dist_df, mc_summary = run_monte_carlo(
        n_sims=n_sims,
        use_mining_template=use_mining_template,
        hurdle_rate=hurdle_rate,
        total_initial_outlay=total_initial_outlay,
        debt_schedule=debt_schedule,
        cash_flows=cash_flows,
        mining_df=edited_mining_df if use_mining_template else None,
        price_vol=price_vol,
        opex_vol=opex_vol,
        grade_vol=grade_vol,
        rec_vol=rec_vol,
        covenant_threshold=1.30,
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("P10 NPV (Downside)", f"{currency_symbol}{mc_summary['npv_p10']:,.0f}")
    k2.metric("P50 NPV (Median)", f"{currency_symbol}{mc_summary['npv_p50']:,.0f}")
    k3.metric("P90 NPV (Upside)", f"{currency_symbol}{mc_summary['npv_p90']:,.0f}")
    k4.metric("Prob(NPV > 0)", f"{mc_summary['prob_pos_npv']:.1f}%")
    k5.metric("Prob(DSCR < 1.30x)", f"{mc_summary['prob_breach']:.1f}%")

    pct_table = pd.DataFrame(
        {
            "Indicateur" if lang == "Français" else "Metric": ["NPV", "IRR (%)", "Min DSCR (x)"],
            "P10 (Conservative)": [
                f"{currency_symbol}{mc_summary['npv_p10']:,.0f}",
                f"{mc_summary['irr_p10']:.1f}%",
                f"{mc_summary['dscr_p10']:.2f}x",
            ],
            "P50 (Base Median)": [
                f"{currency_symbol}{mc_summary['npv_p50']:,.0f}",
                f"{mc_summary['irr_p50']:.1f}%",
                f"{mc_summary['dscr_p50']:.2f}x",
            ],
            "P90 (Optimistic)": [
                f"{currency_symbol}{mc_summary['npv_p90']:,.0f}",
                f"{mc_summary['irr_p90']:.1f}%",
                f"{mc_summary['dscr_p90']:.2f}x",
            ],
        }
    )
    st.dataframe(pct_table, use_container_width=True, hide_index=True)

    hist_fig = px.histogram(
        dist_df,
        x="NPV",
        nbins=40,
        title=f"Monte Carlo NPV Distribution ({n_sims} Draws)",
        color_discrete_sequence=["#2563EB"],
    )
    hist_fig.add_vline(x=0, line_dash="dash", line_color="red", annotation_text="Break-Even ($0)")
    hist_fig.add_vline(x=mc_summary["npv_p50"], line_dash="dot", line_color="green", annotation_text="P50")
    st.plotly_chart(hist_fig, use_container_width=True)

    # ==============================================================================
# PRIORITY 3A: SIDE-BY-SIDE SCENARIO & DEAL COMPARISON
# ==============================================================================
st.markdown("---")
st.subheader("📊 Side-by-Side Scenario & Deal Comparison")
st.caption(
    "Compare Downside Stress, Base Case, and Upside Case automatically—or snapshot "
    "alternative debt/template configurations to benchmark deals side by side."
)

if "deal_snapshots" not in st.session_state:
    st.session_state.deal_snapshots = []

comp_tab1, comp_tab2 = st.tabs(
    ["⚖️ Matrice Pessimiste / Base / Optimiste" if lang == "Français" else "⚖️ Downside / Base / Upside Matrix", "📌 Instantanés de Transactions Enregistrés" if lang == "Français" else "📌 Saved Deal Snapshots"]
)

with comp_tab1:
    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        down_price_pct = st.slider(
            "Choc Pessimiste Prix / Revenus (%)" if lang == "Français" else "Downside Price / Inflow Shock (%)",
            min_value=-40,
            max_value=-5,
            value=-15,
            step=5,
            key="p3_down_price",
        )
    with sc2:
        down_opex_pct = st.slider(
            "Choc Pessimiste Coûts OpEx / AISC (%)" if lang == "Français" else "Downside OpEx / AISC Shock (%)",
            min_value=0,
            max_value=35,
            value=10,
            step=5,
            key="p3_down_opex",
        )
    with sc3:
        up_price_pct = st.slider(
            "Choc Optimiste Prix / Revenus (%)" if lang == "Français" else "Upside Price / Inflow Shock (%)",
            min_value=5,
            max_value=40,
            value=15,
            step=5,
            key="p3_up_price",
        )

    three_case_df = generate_three_case_matrix(
        use_mining_template=use_mining_template,
        base_cash_flows=cash_flows,
        total_initial_outlay=total_initial_outlay,
        hurdle_rate=hurdle_rate,
        debt_schedule=debt_schedule,
        loan_amount=loan_amount,
        interest_rate=interest_rate,
        mining_df=edited_mining_df if use_mining_template else None,
        downside_price_shock=down_price_pct / 100.0,
        downside_opex_shock=down_opex_pct / 100.0,
        downside_capex_shock=0.15,
        upside_price_shock=up_price_pct / 100.0,
        upside_opex_shock=-0.05,
        upside_capex_shock=-0.05,
    )

    display_three_df = three_case_df.copy()
    display_three_df["Initial Outlay"] = display_three_df["Initial Outlay"].map(
        lambda x: f"{currency_symbol}{x:,.0f}"
    )
    display_three_df["Cumulative Net CF"] = display_three_df["Cumulative Net CF"].map(
        lambda x: f"{currency_symbol}{x:,.0f}"
    )
    display_three_df["NPV"] = display_three_df["NPV"].map(
        lambda x: f"{currency_symbol}{x:,.0f}"
    )
    display_three_df["IRR (%)"] = display_three_df["IRR (%)"].map(
        lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A"
    )
    display_three_df["Profitability Index"] = display_three_df["Profitability Index"].map(
        lambda x: f"{x:.2f}x" if pd.notna(x) else "N/A"
    )
    display_three_df["Min DSCR"] = display_three_df["Min DSCR"].map(
        lambda x: f"{x:.2f}x" if pd.notna(x) else "N/A"
    )
    display_three_df["LLCR"] = display_three_df["LLCR"].map(
        lambda x: f"{x:.2f}x" if pd.notna(x) else "N/A"
    )
    display_three_df["Payback (Yrs)"] = display_three_df["Payback (Yrs)"].map(
        lambda x: f"{x:.1f} yrs" if pd.notna(x) else "Unrecovered"
    )

    st.dataframe(display_three_df, use_container_width=True, hide_index=True)
    st.plotly_chart(
        plot_scenario_comparison(three_case_df, currency_symbol=currency_symbol),
        use_container_width=True,
    )

with comp_tab2:
    snap_col1, snap_col2, snap_col3 = st.columns([2, 3, 1.5])
    with snap_col1:
        snap_name = st.text_input(
            "Snapshot Label",
            value=f"Option {len(st.session_state.deal_snapshots) + 1}",
            key="p3_snap_name",
        )
    with snap_col2:
        snap_note = st.text_input(
            "Deal Structure / Financing Note",
            placeholder="e.g., 60% Senior Debt @ 7.5% vs All-Equity",
            key="p3_snap_note",
        )
    with snap_col3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("📌 Save Snapshot", use_container_width=True, key="p3_save_snap"):
            rec = make_snapshot_record(
                snapshot_name=snap_name,
                notes=snap_note,
                cash_flows=cash_flows,
                total_initial_outlay=total_initial_outlay,
                hurdle_rate=hurdle_rate,
                debt_schedule=debt_schedule,
                loan_amount=loan_amount,
                interest_rate=interest_rate,
            )
            st.session_state.deal_snapshots.append(rec)
            st.success(f"Saved '{snap_name}' to comparison deck.")

    if st.session_state.deal_snapshots:
        snap_df = pd.DataFrame(st.session_state.deal_snapshots)
        display_snap_df = snap_df.copy()
        for col in ["Initial Outlay", "Cumulative Net CF", "NPV"]:
            display_snap_df[col] = display_snap_df[col].map(
                lambda x: f"{currency_symbol}{x:,.0f}"
            )
        display_snap_df["IRR (%)"] = display_snap_df["IRR (%)"].map(
            lambda x: f"{x:.2f}%" if pd.notna(x) else "N/A"
        )
        display_snap_df["Profitability Index"] = display_snap_df["Profitability Index"].map(
            lambda x: f"{x:.2f}x" if pd.notna(x) else "N/A"
        )
        display_snap_df["Min DSCR"] = display_snap_df["Min DSCR"].map(
            lambda x: f"{x:.2f}x" if pd.notna(x) else "N/A"
        )
        display_snap_df["LLCR"] = display_snap_df["LLCR"].map(
            lambda x: f"{x:.2f}x" if pd.notna(x) else "N/A"
        )
        display_snap_df["Payback (Yrs)"] = display_snap_df["Payback (Yrs)"].map(
            lambda x: f"{x:.1f} yrs" if pd.notna(x) else "Unrecovered"
        )

        st.dataframe(display_snap_df, use_container_width=True, hide_index=True)
        if len(snap_df) >= 2:
            st.plotly_chart(
                plot_scenario_comparison(snap_df, currency_symbol=currency_symbol),
                use_container_width=True,
            )
        if st.button("🗑️ Clear All Snapshots", key="p3_clear_snaps"):
            st.session_state.deal_snapshots = []
            st.rerun()
    else:
        st.info(
            "No custom snapshots saved yet. Configure any template or debt structure in the sidebar, "
            "label it above, and click **📌 Save Snapshot** to compare multiple deals side by side."
        )

# ==============================================================================
# 📄 EXECUTIVE BOARDROOM PDF REPORT EXPORT (ALL INSTITUTIONAL MODULES INCLUDED)
# ==============================================================================
st.markdown("---")
st.markdown("## 📄 Rapport PDF exécutif complet" if lang == "Français" else "## 📄 Executive Boardroom PDF Report")
pdf_data = generate_pdf_report(
    selected_scenario=selected_preset_key,
    npv=npv,
    irr=irr * 100 if irr is not None and not math.isnan(irr) else 0.0,
    annual_ds=annual_debt_service,
    net_outlay=total_initial_outlay,
    hurdle_rate=hurdle_rate * 100,
    currency=currency_symbol,
    company_name=company_name,
    bankability_result=locals().get("bankability"),
    nsr_royalty_pct=nsr_royalty_pct if "nsr_royalty_pct" in locals() else 0.0,
    corporate_tax_rate_pct=corporate_tax_rate_pct if "corporate_tax_rate_pct" in locals() else 0.0,
    debt_grace_years=debt_grace_years if "debt_grace_years" in locals() else 0,
    tax_waterfall_df=tax_waterfall_df if "tax_waterfall_df" in locals() else None,
    tornado_df=locals().get("tornado_df"),
    mc_stats=locals().get("mc_summary") or locals().get("mc_stats"),
    scenario_df=locals().get("three_case_df") if "three_case_df" in locals() else locals().get("scenario_df"),
)
st.download_button(
        label=t["dl_pdf"],
        data=pdf_data,
        file_name=f"{selected_preset_key.replace(' ', '_')}_Rapport.pdf" if lang == "Français" else "_Report.pdf",
        mime="application/pdf",
        key="pdf_download_btn",
    )



# --- STEP 2: JURISDICTION PRESETS & ESG / RECLAMATION OVERLAY ---
if active_persona in ("Project / Mining", "Lender / Credit"):
    st.markdown("---")
    st.markdown(
        "### 🌍 Juridiction Minière, Réserve de Fermeture & Profil ESG"
        if (locals().get("lang") == "Français")
        else "### 🌍 Jurisdiction Presets, Closure Reserve & ESG Overlay"
    )

    _jur_keys = list(JURISDICTION_PRESETS.keys())
    _jur_selected = st.selectbox(
        "Juridiction / Cadre fiscal" if (locals().get("lang") == "Français") else "Jurisdiction / Tax Regime",
        options=_jur_keys,
        index=0,
        format_func=lambda k: (
            JURISDICTION_PRESETS[k]["fr_label"]
            if (locals().get("lang") == "Français")
            else JURISDICTION_PRESETS[k]["en_label"]
        ),
        key="step2_jurisdiction",
    )
    _jur_meta = JURISDICTION_PRESETS[_jur_selected]
    st.caption(
        f"{_jur_meta['fr_note']} *(Réf. indicative : Redevance NSR ~{_jur_meta['nsr_pct']} %, Impôt ~{_jur_meta['tax_pct']} %)*"
        if (locals().get("lang") == "Français")
        else f"{_jur_meta['en_note']} *(Indicative benchmark: NSR ~{_jur_meta['nsr_pct']}%, Tax ~{_jur_meta['tax_pct']}%)*"
    )

    _c1, _c2, _c3 = st.columns(3)
    with _c1:
        _reclam_pct = st.number_input(
            "Réserve fermeture / réhabilitation (%)"
            if (locals().get("lang") == "Français")
            else "Closure / Reclamation Reserve (%)",
            min_value=0.0,
            max_value=25.0,
            value=float(_jur_meta["reclamation_pct"]),
            step=0.5,
            key="step2_reclam_pct",
        )
    with _c2:
        _closure_yrs = st.number_input(
            "Années de fermeture" if (locals().get("lang") == "Français") else "Closure Years",
            min_value=1,
            max_value=5,
            value=2,
            step=1,
            key="step2_closure_yrs",
        )
    with _c3:
        _esg_score = st.slider(
            "Score ESG indicatif (0–100)" if (locals().get("lang") == "Français") else "Indicative ESG Score (0–100)",
            min_value=0,
            max_value=100,
            value=72,
            step=1,
            key="step2_esg_score",
        )

    _esg_notes = st.text_input(
        "Notes ESG, communautés ou garanties financières"
        if (locals().get("lang") == "Français")
        else "ESG, Community or Financial Assurance Notes",
        value="",
        placeholder=(
            "Ex. : Garantie de réhabilitation en cours, dialogue communautaire actif..."
            if (locals().get("lang") == "Français")
            else "e.g., Reclamation bond planned, community engagement active..."
        ),
        key="step2_esg_notes",
    )

    _esg_res = evaluate_esg_bankability_overlay(
        esg_score=int(_esg_score),
        reclamation_pct=float(_reclam_pct),
        esg_notes=_esg_notes,
    )
    _cf_source = []
    for _k in ("after_tax_cfs", "net_cash_flows", "cash_flows", "annual_no_debt_cf"):
        if _k in locals() and isinstance(locals()[_k], (list, tuple)) and len(locals()[_k]) > 0:
            _cf_source = [float(x) for x in locals()[_k]]
            break
    _, _reclam_reserve_amt = apply_reclamation_overlay(
        cash_flows=_cf_source if _cf_source else [113620077.13, 174800118.67, 174800118.67, 76200059.33],
        reclamation_pct=float(_reclam_pct),
        closure_years=int(_closure_yrs),
    )

    _cur_sym = currency_symbol if "currency_symbol" in locals() else "$"
    _m1, _m2 = st.columns(2)
    with _m1:
        st.metric(
            "Réserve réhabilitation estimée"
            if (locals().get("lang") == "Français")
            else "Est. Reclamation Reserve",
            f"{_cur_sym}{_reclam_reserve_amt:,.0f}",
        )
    with _m2:
        st.metric(
            "Score ESG" if (locals().get("lang") == "Français") else "ESG Score",
            f"{int(_esg_score)} / 100",
        )

    st.info(
        f"**{_esg_res['fr_stance'] if ('lang' in locals() and lang == 'Français') else _esg_res['en_stance']}** — "
        f"{_esg_res['fr_detail'] if ('lang' in locals() and lang == 'Français') else _esg_res['en_detail']}"
        + (f" | {_esg_res['notes']}" if _esg_res["notes"] else "")
    )


# --- STEP 3: PROJECT-TO-PERSONAL FIRE BRIDGE & CROSS-APP HANDOFF ---
if active_persona in ("Individual / Wealth", "Project / Mining"):
    st.markdown("---")
    st.markdown(
        "#### 🔥 Pont Projet → Patrimoine Personnel (FIRE / Coast FIRE)"
        if (locals().get("lang") == "Français")
        else "#### 🔥 Project-to-Personal Wealth Bridge (FIRE / Coast FIRE)"
    )

    _f1, _f2, _f3, _f4 = st.columns(4)
    with _f1:
        _p4_age = st.number_input(
            "Âge actuel" if (locals().get("lang") == "Français") else "Current Age",
            min_value=18,
            max_value=85,
            value=38,
            step=1,
            key="step3_age",
        )
    with _f2:
        _p4_target_age = st.number_input(
            "Âge cible FIRE / Coast" if (locals().get("lang") == "Français") else "Target FIRE / Coast Age",
            min_value=25,
            max_value=90,
            value=55,
            step=1,
            key="step3_target_age",
        )
    with _f3:
        _p4_spend = st.number_input(
            "Dépenses annuelles visées" if (locals().get("lang") == "Français") else "Annual Retirement Spend",
            min_value=10000.0,
            max_value=500000.0,
            value=65000.0,
            step=5000.0,
            key="step3_spend",
        )
    with _f4:
        _p4_portfolio = st.number_input(
            "Portefeuille actuel" if (locals().get("lang") == "Français") else "Current Portfolio",
            min_value=0.0,
            max_value=25000000.0,
            value=150000.0,
            step=10000.0,
            key="step3_portfolio",
        )

    _cf_base = []
    for _cf_key in ("after_tax_cfs", "net_cash_flows", "cash_flows", "annual_no_debt_cf"):
        if _cf_key in locals() and isinstance(locals()[_cf_key], (list, tuple)) and len(locals()[_cf_key]) > 0:
            _cf_base = [float(x) for x in locals()[_cf_key]]
            break
    if not _cf_base:
        _cf_base = [113620077.13, 174800118.67, 174800118.67, 76200059.33]

    _reclam_val = float(locals().get("_reclam_pct", 0.0))
    _closure_val = int(locals().get("_closure_yrs", 2))
    _adj_cfs, _ = apply_reclamation_overlay(
        cash_flows=_cf_base,
        reclamation_pct=_reclam_val,
        closure_years=_closure_val,
    )
    _equity_proceeds_est = max(0.0, sum(max(0.0, x) for x in _adj_cfs))

    _fire_res = compute_fire_coast_bridge(
        equity_proceeds_total=_equity_proceeds_est,
        current_age=int(_p4_age),
        target_fire_age=int(_p4_target_age),
        annual_retirement_spend=float(_p4_spend),
        current_portfolio=float(_p4_portfolio),
    )

    _cur_sym = currency_symbol if "currency_symbol" in locals() else "$"
    _lang_val = locals().get("lang", "English")

    _fm1, _fm2, _fm3, _fm4 = st.columns(4)
    with _fm1:
        st.metric(
            "Objectif FIRE (4 %)" if _lang_val == "Français" else "FIRE Number (4%)",
            f"{_cur_sym}{_fire_res['fire_number']:,.0f}",
        )
    with _fm2:
        st.metric(
            "Cap Coast FIRE aujourd'hui" if _lang_val == "Français" else "Coast FIRE Target Today",
            f"{_cur_sym}{_fire_res['coast_fire_target_today']:,.0f}",
        )
    with _fm3:
        _coast_status = (
            ("Atteint" if _fire_res["coast_achieved"] else "En progression")
            if _lang_val == "Français"
            else ("Achieved" if _fire_res["coast_achieved"] else "In Progress")
        )
        st.metric(
            "Statut Coast FIRE" if _lang_val == "Français" else "Coast FIRE Status",
            _coast_status,
        )
    with _fm4:
        _est_age = _fire_res["estimated_fire_age"]
        if _est_age is not None:
            _est_age_label = f"{_est_age} ans" if _lang_val == "Français" else f"{_est_age} yrs"
        else:
            _est_age_label = "N/A"
        st.metric(
            "Âge FIRE estimé (post-projet)" if _lang_val == "Français" else "Est. FIRE Age (Post-Deal)",
            _est_age_label,
        )

    _fire_launch_url = (
        "https://kabamba-fire-calculator.streamlit.app/"
        f"?portfolio={_fire_res['post_deal_portfolio']:.0f}"
        f"&spend={float(_p4_spend):.0f}"
        f"&age={int(_p4_age)}"
        f"&target_age={int(_p4_target_age)}"
        f"&currency={urllib.parse.quote(_cur_sym)}"
        f"&lang={urllib.parse.quote(_lang_val)}"
    )
    st.link_button(
        "🚀 Ouvrir dans le Calculateur FIRE & Coast FIRE (kabamba.org)"
        if _lang_val == "Français"
        else "🚀 Launch in Kabamba FIRE & Coast FIRE Goal Tracker (kabamba.org)",
        url=_fire_launch_url,
        use_container_width=True,
    )


# --- STEP 4: KABAMBA.ORG ECOSYSTEM POSITIONING ---
st.markdown("---")
st.caption(
    "**kabamba.org** — Outils d'analyse financière et patrimoniale de calibre institutionnel pour minières juniors, promoteurs de projets, prêteurs et investisseurs individuels. "
    "[Calculateur FIRE & Coast FIRE](https://kabamba-fire-calculator.streamlit.app/)"
    if (locals().get("lang") == "Français")
    else "**kabamba.org** — Institutional-style capital, bankability, and wealth tools for junior miners, project developers, lenders, and individual investors. "
    "[FIRE & Coast FIRE Goal Tracker](https://kabamba-fire-calculator.streamlit.app/)"
)
