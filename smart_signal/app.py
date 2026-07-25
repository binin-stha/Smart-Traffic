"""Smart Signal — entry point (BatoDrishti operations center shell)."""

import streamlit as st

from state.session import init_state
from theme.styles import THEME_CSS, DASHBOARD_CSS
from ui.control_room import control_room
from ui.setup_view import setup_view

# ── BatoDrishti design tokens ──────────────────────────────────────────────────
C = {
    "bg":       "#121212",
    "surface":  "#1E1E1E",
    "text":     "#F0F0F0",
    "text-dim": "#A0A0A0",
    "primary":  "#EAEAEA",
    "emerald":  "#10B981",
    "blue":     "#3B82F6",
}
F = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"


def main() -> None:
    st.set_page_config(
        page_title="Smart Signal — Adaptive Signal Operations",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(THEME_CSS, unsafe_allow_html=True)
    st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)
    init_state()

    # ── Top navigation bar ─────────────────────────────────────────────────
    brand_col, switch_col = st.columns([3, 2])
    with brand_col:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:14px;padding:10px 4px;">'
            f'<div style="position:relative;flex:none;">'
            f'  <div style="width:10px;height:10px;border-radius:50%;background:{C["emerald"]};'
            f'  box-shadow:0 0 8px {C["emerald"]};animation:pulse-dot 2s infinite;"></div>'
            f'</div>'
            f'<div style="font-family:{F};font-size:17px;font-weight:700;'
            f'letter-spacing:-0.02em;color:{C["text"]};">Smart Signal</div>'
            f'<div style="font-family:{F};font-size:11px;color:{C["text-dim"]};'
            f'letter-spacing:0.03em;">Intersection Intelligence</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with switch_col:
        view = st.radio(
            "View", ["Control Room", "Setup"], horizontal=True,
            key="main_view", label_visibility="collapsed",
        )

    if view == "Control Room":
        control_room()
    else:
        setup_view()


if __name__ == "__main__":
    main()