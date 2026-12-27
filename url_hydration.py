from typing import Dict, Mapping, Optional

# Map canonical keys and legacy display labels to canonical preset keys
PRESET_ALIASES: Dict[str, str] = {
    "infra_solar_bess": "infra_solar_bess_base",
    "infra_solar_bess_base": "infra_solar_bess_base",
    "infra_solar_bess_downside": "infra_solar_bess_downside",
    "⚡ 50 MW Solar + BESS (Base Case)": "infra_solar_bess_base",
    "⚡ 50 MW Solar + BESS (DSCR Stress-Test)": "infra_solar_bess_downside",
}


def resolve_preset_key(query_params: Mapping[str, str]) -> Optional[str]:
    """Read `preset` first, then fall back to `scenario`."""
    raw = query_params.get("preset") or query_params.get("scenario")
    if not raw:
        return None
    if isinstance(raw, list):
        raw = raw[0] if raw else ""
    cleaned = str(raw).strip()
    return PRESET_ALIASES.get(cleaned, cleaned)


def is_infra_preset(preset_key: Optional[str]) -> bool:
    return bool(preset_key and preset_key.startswith("infra_"))


def hydrate_state_from_query(
    session_state: dict,
    query_params: Mapping[str, str],
    once_flag: str = "_url_hydrated",
) -> Optional[str]:
    """
    Hydrate Streamlit session_state from URL params exactly once per session.
    Must be called BEFORE instantiating widgets in app.py.
    """
    if session_state.get(once_flag):
        return session_state.get("active_preset_key")

    preset_key = resolve_preset_key(query_params)
    if preset_key:
        session_state["active_preset_key"] = preset_key
        if is_infra_preset(preset_key):
            # Prevent Guided Junior Mining Template Mode from bleeding into infra presets
            session_state["use_mining_template"] = False

    lang = query_params.get("lang")
    if lang:
        if isinstance(lang, list):
            lang = lang[0]
        if str(lang).lower() in ("en", "fr"):
            session_state["lang"] = str(lang).lower()

    currency = query_params.get("currency")
    if currency:
        if isinstance(currency, list):
            currency = currency[0]
        session_state["currency"] = str(currency)

    session_state[once_flag] = True
    return preset_key
