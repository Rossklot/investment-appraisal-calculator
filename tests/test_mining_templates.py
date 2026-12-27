"""Unit tests for mining_templates helpers."""

import inspect
from mining_templates import build_phase_multipliers, generate_mining_schedule


def test_mining_template_helpers_have_expected_signatures():
    assert len(inspect.signature(build_phase_multipliers).parameters) >= 1
    assert len(inspect.signature(generate_mining_schedule).parameters) >= 1
