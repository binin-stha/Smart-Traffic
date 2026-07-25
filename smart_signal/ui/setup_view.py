"""Setup view — top-down intersection layout, BatoDrishti UI."""

from typing import List

import cv2
import streamlit as st

from config.constants import DIRECTIONS, DIR_META
from ui.annotation_panel import annotation_panel

# ── BatoDrishti design tokens ──────────────────────────────────────────────────
C = {
    "bg":          "#121212",
    "surface":     "#1E1E1E",
    "surface-2":   "#252525",
    "border":      "rgba(255,255,255,0.08)",
    "border-h":    "rgba(255,255,255,0.18)",
    "text":        "#F0F0F0",
    "text-dim":    "#A0A0A0",
    "text-faint":  "#606060",
    "primary":     "#EAEAEA",
    "emerald":     "#10B981",
    "emerald-dim": "rgba(16,185,129,0.12)",
    "amber":       "#F59E0B",
    "ruby":        "#E55B4D",
    "blue":        "#3B82F6",
}
F = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"


def _get_active() -> List[str]:
    if "active_directions" not in st.session_state:
        st.session_state.active_directions = list(DIRECTIONS)
    return st.session_state.active_directions


def _toggle_direction(d: str) -> None:
    active = _get_active()
    if d in active:
        active.remove(d)
    else:
        active.append(d)
    st.session_state.active_directions = active


def _signal_state(d: str) -> str:
    return st.session_state.get("signal_state", {}).get(d, "red")


def _status_badge(label: str, color: str, bg: str) -> str:
    return (
        f'<span style="display:inline-flex;align-items:center;gap:5px;'
        f'padding:2px 8px;border-radius:99px;background:{bg};'
        f'border:1px solid {color}40;color:{color};'
        f'font-family:{F};font-size:10px;font-weight:600;'
        f'letter-spacing:0.06em;text-transform:uppercase;">'
        f'<span style="width:5px;height:5px;border-radius:50%;background:{color};"></span>'
        f'{label}</span>'
    )


def _direction_cell(d: str) -> None:
    meta = DIR_META[d]
    cfg = st.session_state.config[d]
    active = d in _get_active()
    selected = st.session_state.get("annotate_dir") == d
    sig = _signal_state(d)

    # Signal color mapping
    sig_colors = {"green": C["emerald"], "yellow": C["amber"], "red": C["ruby"]}
    sig_c = sig_colors.get(sig, C["ruby"])

    with st.container(border=True):
        st.markdown(
            f'<div style="padding:6px 2px 10px;position:relative;">'
            f'  <div style="display:flex;align-items:center;justify-content:space-between;'
            f'  margin-bottom:6px;">'
            f'    <div style="font-family:{F};font-size:18px;font-weight:700;'
            f'    letter-spacing:-0.02em;color:{C["text"]};">'
            f'    {meta["arrow"]} {meta["label"]}</div>'
            f'    <div style="width:8px;height:8px;border-radius:50%;background:{sig_c};'
            f'    box-shadow:0 0 6px {sig_c};flex:none;"></div>'
            f'  </div>'
            f'  <div style="display:flex;gap:6px;flex-wrap:wrap;">'
            f'    {_status_badge("Active" if active else "Disabled", C["emerald"] if active else C["text-faint"], C["emerald-dim"] if active else "rgba(255,255,255,0.04)")}'
            f'    {_status_badge(f"Signal {sig.upper()}", sig_c, sig_c + "18")}'
            f'  </div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if cfg["frame"] is not None:
            kind = (cfg["media_type"] or "media").upper()
            n_lanes = len([s for s in cfg["shapes"] if s["label"] == "lane"])
            has_xing = any(s["label"] == "zebra_crossing" for s in cfg["shapes"])
            st.caption(f"{kind} · {n_lanes} lane(s) · {'Crossing' if has_xing else 'No crossing'}")
        else:
            st.caption("Awaiting media")

        if cfg["frame"] is not None:
            h, w = cfg["frame"].shape[:2]
            thumb = cv2.resize(cfg["frame"], (max(int(w * 90 / h), 1), 90))
            st.image(cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB), width="stretch")

        b1, b2 = st.columns(2)
        with b1:
            if st.button(
                "📍 Close" if selected else "📍 Annotate", key=f"anno_{d}",
                use_container_width=True, type="primary" if selected else "secondary",
            ):
                st.session_state.annotate_dir = d
                st.rerun()
        with b2:
            if st.button(
                "Disable" if active else "Enable", key=f"act_{d}",
                use_container_width=True,
            ):
                _toggle_direction(d)
                st.rerun()


def _center_cell() -> None:
    with st.container(border=True):
        st.markdown(
            f'<div style="text-align:center;padding:24px 8px;">'
            f'  <div style="width:36px;height:36px;border-radius:50%;'
            f'  border:2px solid {C["border-h"]};margin:0 auto 12px;'
            f'  display:flex;align-items:center;justify-content:center;'
            f'  background:rgba(255,255,255,0.04);">'
            f'    <span style="font-size:16px;">✕</span>'
            f'  </div>'
            f'  <div style="font-family:{F};font-size:14px;font-weight:700;'
            f'  letter-spacing:-0.01em;color:{C["text"]};">Junction</div>'
            f'  <div style="font-family:{F};font-size:10px;color:{C["text-faint"]};'
            f'  margin-top:4px;text-transform:uppercase;letter-spacing:0.05em;">'
            f'  Signalized · Adaptive</div>'
            f'</div>',
            unsafe_allow_html=True,
        )


def _corner_cell() -> None:
    st.markdown(
        f'<div style="height:60px;border-radius:6px;'
        f'background:repeating-linear-gradient(135deg,{C["surface"]} 0 1px,transparent 1px 12px);'
        f'border:1px solid {C["border"]};opacity:0.6;"></div>',
        unsafe_allow_html=True,
    )


def setup_view() -> None:
    active = _get_active()

    st.markdown(
        f'''
        <div style="padding:18px 24px;margin-bottom:16px;
                    background:{C["surface"]};
                    border:1px solid {C["border"]};
                    border-radius:10px;
                    box-shadow:0 4px 20px rgba(0,0,0,0.4);">
          <div style="display:flex;align-items:center;justify-content:space-between;">
            <div>
              <div style="font-family:{F};font-size:20px;font-weight:700;
                          letter-spacing:-0.02em;color:{C["text"]};">Intersection Setup</div>
              <div style="font-family:{F};font-size:11px;color:{C["text-dim"]};margin-top:4px;">
                Top-down survey · {len(active)}-way junction ·
                Active: {', '.join(d.upper() for d in active) if active else 'none'}
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:6px;padding:6px 14px;
                        border-radius:99px;background:rgba(59,130,246,0.10);
                        border:1px solid rgba(59,130,246,0.25);
                        font-family:{F};font-size:11px;font-weight:600;color:#93C5FD;">
              {len(active)} Active
            </div>
          </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    r0a, r0b, r0c = st.columns([1, 1.6, 1])
    r1a, r1b, r1c = st.columns([1, 1.6, 1])
    r2a, r2b, r2c = st.columns([1, 1.6, 1])

    with r0a: _corner_cell()
    with r0b: _direction_cell("north")
    with r0c: _corner_cell()
    with r1a: _direction_cell("west")
    with r1b: _center_cell()
    with r1c: _direction_cell("east")
    with r2a: _corner_cell()
    with r2b: _direction_cell("south")
    with r2c: _corner_cell()

    selected = st.session_state.get("annotate_dir")
    if selected:
        st.markdown(
            f'<div style="height:1px;background:{C["border"]};margin:24px 0;border-radius:99px;"></div>',
            unsafe_allow_html=True,
        )
        annotation_panel(selected)
    else:
        st.markdown(
            f'<div style="font-family:{F};font-size:13px;color:{C["text-faint"]};'
            f'text-align:center;padding:24px;background:{C["surface"]};'
            f'border:1px dashed {C["border-h"]};border-radius:8px;margin-top:16px;">'
            f'Select a sector to begin annotation</div>',
            unsafe_allow_html=True,
        )