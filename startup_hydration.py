from typing import Callable, Mapping, MutableMapping

CANONICAL_PRESETS: dict[str, str] = {
    "infra_solar_bess": "infra_solar_bess",
    "infra_solar_bess_downside": "infra_solar_bess_downside",
    "solar_bess": "infra_solar_bess",
    "50mw_solar_bess": "infra_solar_bess",
    "junior_mining": "junior_mining",
    "mining": "junior_mining",
}


def hydrate_startup_state(
    query_params: Mapping[str, object],
    session_state: MutableMapping[str, object],
    *,
    apply_preset_fn: Callable[[str, MutableMapping[str, object]], None] | None = None,
    default_preset: str = "junior_mining",
) -> str:
    """Hydrate st.session_state once from URL query params before widgets render."""
    if session_state.get("_startup_hydrated"):
        return str(session_state.get("selected_preset_key", default_preset))

    raw = query_params.get("preset") or query_params.get("scenario")
    if isinstance(raw, list):
        raw = raw[0] if raw else ""

    normalized = str(raw).strip().lower() if raw else ""
    preset_key = CANONICAL_PRESETS.get(normalized, default_preset)

    session_state["selected_preset_key"] = preset_key

    # Lock view mode: infra_* presets always bypass Guided Junior Mining Template Mode
    if preset_key.startswith("infra_"):
        session_state["guided_mining_template_mode"] = False
        session_state["audience_view"] = "Lender / Credit"

    if apply_preset_fn is not None:
        apply_preset_fn(preset_key, session_state)

    session_state["_startup_hydrated"] = True
    return preset_key
