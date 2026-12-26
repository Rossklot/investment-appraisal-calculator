PRESETS = {
    "custom": {
        "label": "👤 Custom / Individual Investor (Default)",
        "currency": "$",
        "loan": 0.0,
        "equity": 100000.0,
        "rate": 6.0,
        "term": 10,
        "fee": 0.0,
        "hurdle": 10.0,
        "cfs": [-100000.0] + [20000.0] * 10,
    },

     "mining_copper_10yr": {
        "is_mining": True,
        "label": "⛏️ 10-Year Junior Copper Development",
        "currency": "$",
        "loan": 25_000_000.0,
        "equity": 5_000_000.0,
        "rate": 7.5,
        "term": 10,
        "fee": 1.0,
        "hurdle": 10.0,
        "cfs": [-5_000_000.0, 2_500_000, 5_200_000, 8_800_000, 9_500_000, 9_500_000, 8_200_000, 8_000_000, 7_100_000, 4_500_000, 2_800_000],
    },
     "mining_gold_junior": {
        "is_mining": True,
        "label": "⚱️ Junior Gold Mining Project",
        "currency": "$",
        "loan": 0.0,
        "equity": 2_000_000.0,
        "rate": 0.0,
        "term": 11,
        "fee": 0.0,
        "hurdle": 15.0,
        "cfs": [-2_000_000] + [1_500_000] * 9 + [-1_500_000],
    },
    "credit_senior_facility": {
        "is_mining": False,
        "label": "🏦 Senior Project Finance Facility",
        "currency": "$",
        "loan": 5_000_000.0,
        "equity": 2_500_000.0,
        "rate": 7.5,
        "term": 7,
        "fee": 1.5,
        "hurdle": 12.0,
        "cfs": [-7_500_000] + [2_100_000] * 7,
    },
    "infra_solar_bess": {
        "is_mining": False,
        "label": "⚡ 50 MW Solar + BESS (Base Case)",
        "currency": "$",
        "loan": 45_500_000.0,
        "equity": 19_500_000.0,
        "rate": 5.75,
        "term": 18,
        "fee": 1.0,
        "hurdle": 9.0,
        "cfs": [-19_500_000] + [6_200_000] * 20,
    },
    "infra_solar_bess_downside": {
        "is_mining": False,
        "label": "⚡ 50 MW Solar + BESS (DSCR Stress-Test)",
        "currency": "$",
        "loan": 45_500_000.0,
        "equity": 19_500_000.0,
        "rate": 6.5,
        "term": 18,
        "fee": 1.25,
        "hurdle": 10.5,
        "cfs": [-19_500_000] + [4_900_000] * 20,
    },
}


def apply_preset_to_state(st_session_state, preset_key: str) -> None:
    p = PRESETS.get(preset_key, PRESETS["custom"])
    st_session_state["selected_preset_key"] = preset_key if preset_key in PRESETS else "custom"
    st_session_state["input_loan_amount_text"] = f"{p['loan']:.2f}"
    st_session_state["input_initial_equity_text"] = f"{p['equity']:.2f}"
    st_session_state["input_interest_rate"] = float(p["rate"])
    st_session_state["input_loan_term"] = int(p["term"])
    st_session_state["input_discount_fee"] = float(p["fee"])
    st_session_state["input_hurdle_rate"] = float(p["hurdle"])
    st_session_state["cfs_text"] = ", ".join(f"{x:.2f}" for x in p["cfs"])
