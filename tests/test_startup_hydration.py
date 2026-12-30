import pytest
from startup_hydration import hydrate_startup_state


@pytest.mark.parametrize("param_name", ["preset", "scenario"])
def test_infra_preset_hydrates_and_locks_mode(param_name):
    state = {"guided_mining_template_mode": True}
    chosen = hydrate_startup_state({param_name: "infra_solar_bess"}, state)

    assert chosen == "infra_solar_bess"
    assert state["selected_preset_key"] == "infra_solar_bess"
    assert state["guided_mining_template_mode"] is False
    assert state["_startup_hydrated"] is True


def test_unknown_param_falls_back_safely():
    state = {}
    chosen = hydrate_startup_state({"preset": "bad_value"}, state, default_preset="junior_mining")
    assert chosen == "junior_mining"


def test_hydration_switches_when_deep_link_changes():
    state = {"selected_preset_key": "junior_mining", "_startup_hydrated": True}
    chosen = hydrate_startup_state({"preset": "infra_solar_bess"}, state)
    assert chosen == "infra_solar_bess"
