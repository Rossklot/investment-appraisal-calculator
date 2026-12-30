from typing import Callable, Mapping, MutableMapping

CANONICAL_PRESETS: dict[str, str] = {
    "infra_solar_bess": "infra_solar_bess",
    "infra_solar_bess_downside": "infra_solar_bess_downside",
    "solar_bess": "infra_solar_bess",
    "⚡ 50 mw solar + bess (base case)": "infra_solar_bess",
    "⚡ 50 mw solar + bess (dscr stress-test)": "infra_solar_bess_downside",
    "50mw_solar_bess": "infra_solar_bess",
    "junior_mining": "junior_mining",
    "junior-gold-mining": "junior_mining",
    "junior gold mining project": "junior_mining",
    "mining": "junior_mining",
    "custom": "custom",
    "individual": "custom",
    "custom_individual_investor": "custom",
    "👤 custom / individual investor (default)": "custom",
    "mining_copper_10yr": "mining_copper_10yr",
    "open_pit_copper_10yr": "mining_copper_10yr",
    "open-pit copper 10yr": "mining_copper_10yr",
    "open-pit copper 10-year": "mining_copper_10yr",
    "10-year junior copper development": "mining_copper_10yr",
    "credit_senior_facility": "credit_senior_facility",
    "senior project finance facility": "credit_senior_facility",
    "🏦 senior project finance facility": "credit_senior_facility",
    "commercial_real_estate": "commercial_real_estate",
    "commercial real estate": "commercial_real_estate",
    "🏢 commercial real estate": "commercial_real_estate",
    "infrastructure_project": "infrastructure_project",
    "infrastructure project": "infrastructure_project",
    "🏗️ infrastructure project": "infrastructure_project",
}

SCENARIO_NAMES: dict[str, str] = {
    "custom": "👤 Custom / Individual Investor (Default)",
    "junior_mining": "⛏ Junior Gold Mining Project",
    "mining_copper_10yr": "⛏ Junior Gold Mining Project",
    "mining_gold_junior": "⛏ Junior Gold Mining Project",
    "credit_senior_facility": "🏦 Senior Project Finance Facility",
    "infra_solar_bess": "⚡ 50 MW Solar + BESS (Base Case)",
    "infra_solar_bess_downside": "⚡ 50 MW Solar + BESS (DSCR Stress-Test)",
    "commercial_real_estate": "🏢 Commercial Real Estate",
    "infrastructure_project": "🏗️ Infrastructure Project",
}

ARCHETYPE_ALIASES: dict[str, str] = {
    "open_pit_copper": "open_pit_copper",
    "open-pit-copper": "open_pit_copper",
    "open-pit copper 10yr": "open_pit_copper",
    "open-pit copper 10-year": "open_pit_copper",
    "open-pit copper": "open_pit_copper",
    "open pit copper": "open_pit_copper",
    "copper": "open_pit_copper",
    "small_scale_gold": "small_scale_gold",
    "small-scale-gold": "small_scale_gold",
    "small scale gold": "small_scale_gold",
    "gold": "small_scale_gold",
}


def resolve_preset_key(raw: object, default_preset: str = "junior_mining") -> str:
    if isinstance(raw, list):
        raw = raw[0] if raw else ""
    normalized = str(raw).strip().lower() if raw else ""
    return CANONICAL_PRESETS.get(normalized, default_preset)


def resolve_scenario_name(raw: object, default_name: str = "👤 Custom / Individual Investor (Default)") -> str:
    preset_key = resolve_preset_key(raw, default_preset="custom")
    return SCENARIO_NAMES.get(preset_key, default_name)


def resolve_archetype_key(raw: object) -> str | None:
    if not raw:
        return None
    normalized = str(raw).strip().lower()
    return ARCHETYPE_ALIASES.get(normalized)


def hydrate_startup_state(
    query_params: Mapping[str, object],
    session_state: MutableMapping[str, object],
    *,
    apply_preset_fn: Callable[[str, MutableMapping[str, object]], None] | None = None,
    default_preset: str = "junior_mining",
) -> str:
    """Hydrate st.session_state deterministically from URL query params."""

    raw = query_params.get("preset") or query_params.get("scenario")
    preset_key = resolve_preset_key(raw, default_preset)

    archetype = resolve_archetype_key(query_params.get("archetype"))
    signature = tuple(
        str(query_params.get(key, "") or "")
        for key in ("preset", "scenario", "archetype", "currency", "lang", "loan", "rate", "term", "fee", "equity", "hurdle", "mine_life", "cfs")
    )
    if session_state.get("_deep_link_signature") == signature:
        return str(session_state.get("selected_preset_key", preset_key))

    session_state["_deep_link_signature"] = signature
    session_state["selected_preset_key"] = preset_key

    # Lock view mode: infra_* presets always bypass Guided Junior Mining Template Mode
    if preset_key.startswith("infra_"):
        session_state["guided_mining_template_mode"] = False
        session_state["audience_view"] = "Lender / Credit"
    elif preset_key in ("mining_copper_10yr", "mining_gold_junior", "junior_mining"):
        session_state["guided_mining_template_mode"] = True
        session_state["audience_view"] = "Project / Mining"
    else:
        session_state["guided_mining_template_mode"] = False

    if archetype:
        session_state["mining_archetype_select"] = archetype
        session_state["guided_mining_template_mode"] = True

    if apply_preset_fn is not None:
        apply_preset_fn(preset_key, session_state)

    session_state["_startup_hydrated"] = True
    return preset_key
