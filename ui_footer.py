import os
import streamlit as st

DEFAULT_BMC_URL = "https://buymeacoffee.com/kabamba"


def get_bmc_url() -> str:
    try:
        secret_url = st.secrets.get("BUY_ME_A_COFFEE_URL", "")
    except Exception:
        secret_url = ""
    return (secret_url or os.getenv("BUY_ME_A_COFFEE_URL") or DEFAULT_BMC_URL).strip()


def render_support_footer(
    *,
    is_fr: bool = False,
    location: str = "main",
    url: str | None = None,
    compact: bool = False,
) -> None:
    href = (url or get_bmc_url()).strip()
    if not href:
        return

    label = "Offrir un caf\u00e9" if is_fr else "Buy Me a Coffee"
    note = (
        "Outil priv\u00e9 \u00b7 Aucune donn\u00e9e envoy\u00e9e au serveur"
        if is_fr
        else "Privacy-first \u00b7 No server-side data uploads"
    )

    container = st.sidebar if location == "sidebar" else st.container()
    with container:
        if not compact:
            st.divider()
        st.markdown(
            f"<div style=\"font-size:0.85rem;opacity:0.85;line-height:1.45;\"><div>{note}</div><div style=\"margin-top:0.25rem;\"><a href=\"{href}\" target=\"_blank\" rel=\"noopener noreferrer\" style=\"text-decoration:none;font-weight:600;\">{label} -></a></div></div>",
            unsafe_allow_html=True,
        )
