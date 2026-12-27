from url_hydration import hydrate_state_from_query, is_infra_preset, resolve_preset_key


def test_resolve_preset_supports_preset_and_legacy_scenario():
    assert resolve_preset_key({"preset": "infra_solar_bess_downside"}) == "infra_solar_bess_downside"
    assert resolve_preset_key({"preset": "infra_solar_bess"}) == "infra_solar_bess_base"
    assert (
        resolve_preset_key({"scenario": "⚡ 50 MW Solar + BESS (Base Case)"})
        == "infra_solar_bess_base"
    )


def test_infra_preset_disables_mining_template():
    state = {"use_mining_template": True}
    key = hydrate_state_from_query(
        state, {"preset": "infra_solar_bess_downside", "lang": "fr", "currency": "$"}
    )
    assert key == "infra_solar_bess_downside"
    assert is_infra_preset(key) is True
    assert state["use_mining_template"] is False
    assert state["lang"] == "fr"
    assert state["_url_hydrated"] is True


def test_hydration_runs_only_once():
    state = {"use_mining_template": True}
    hydrate_state_from_query(state, {"preset": "infra_solar_bess_base", "lang": "en"})
    # User switches manually in UI
    state["active_preset_key"] = "junior_gold"
    # Second rerun should NOT overwrite user choice
    hydrate_state_from_query(state, {"preset": "infra_solar_bess_downside", "lang": "fr"})
    assert state["active_preset_key"] == "junior_gold"
    assert state["lang"] == "en"
