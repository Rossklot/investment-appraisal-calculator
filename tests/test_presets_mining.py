import presets


def _scenario_dicts():
    dicts = []
    for attr in ("SCENARIOS", "SCENARIO_PRESETS", "PRESETS"):
        obj = getattr(presets, attr, None)
        if isinstance(obj, dict) and obj:
            dicts.append(obj)
    assert dicts, "Expected at least one non-empty scenario dictionary in presets.py"
    return dicts


def test_is_mining_flags_explicit_and_accurate():
    for scenarios in _scenario_dicts():
        for name, cfg in scenarios.items():
            if name == "custom" or not isinstance(cfg, dict):
                continue
            assert isinstance(cfg.get("is_mining"), bool), f"{name} missing bool is_mining"

        if "mining_copper_10yr" in scenarios:
            assert scenarios["mining_copper_10yr"]["is_mining"] is True
        if "mining_gold_junior" in scenarios:
            assert scenarios["mining_gold_junior"]["is_mining"] is True
        if "infra_solar_bess" in scenarios:
            assert scenarios["infra_solar_bess"]["is_mining"] is False
        if "infra_solar_bess_downside" in scenarios:
            assert scenarios["infra_solar_bess_downside"]["is_mining"] is False
