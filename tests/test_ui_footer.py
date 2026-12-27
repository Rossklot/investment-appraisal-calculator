import pytest
import streamlit as st
import ui_footer


class _DummyCtx:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


@pytest.mark.parametrize("location", ["main", "sidebar"])
def test_render_support_footer_locations(monkeypatch, location):
    calls = []
    dummy = _DummyCtx()
    monkeypatch.setattr(st, "container", lambda: dummy)
    monkeypatch.setattr(st, "sidebar", dummy)
    monkeypatch.setattr(st, "divider", lambda: calls.append("divider"))
    monkeypatch.setattr(st, "markdown", lambda *args, **kwargs: calls.append("markdown"))

    ui_footer.render_support_footer(is_fr=False, location=location, url="https://buymeacoffee.com/example")
    assert calls == ["divider", "markdown"]
