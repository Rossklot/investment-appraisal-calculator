from startup_hydration import CANONICAL_PRESETS, hydrate_startup_state


def test_hydrate_startup_state_resolves_infra_downside():
    state = {}
    calls = []
    preset = hydrate_startup_state(
        {"preset": "infra_solar_bess_downside"},
        state,
        apply_preset_fn=lambda key, s: calls.append(key),
    )
    assert preset == "infra_solar_bess_downside"
    assert state["selected_preset_key"] == "infra_solar_bess_downside"
    assert state["guided_mining_template_mode"] is False
    assert state["audience_view"] == "Lender / Credit"
    assert calls == ["infra_solar_bess_downside"]


def test_hydrate_startup_state_falls_back_to_junior_mining():
    state = {}
    preset = hydrate_startup_state({"preset": "unknown_preset"}, state)
    assert preset == "junior_mining"
    assert state["selected_preset_key"] == "junior_mining"
    assert state["_startup_hydrated"] is True


def test_hydration_runs_only_once():
    state = {}
    calls = []
    first = hydrate_startup_state(
        {"preset": "infra_solar_bess"},
        state,
        apply_preset_fn=lambda key, s: calls.append(key),
    )
    second = hydrate_startup_state(
        {"preset": "junior_mining"},
        state,
        apply_preset_fn=lambda key, s: calls.append(key),
    )
    assert first == "infra_solar_bess"
    assert second == "infra_solar_bess"
    assert calls == ["infra_solar_bess"]
    assert "junior_mining" in CANONICAL_PRESETS
