"""Annotation panel — polygon/line drawing tool (BatoDrishti UI)."""

import base64
import os
from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image

from config.constants import DIRECTIONS, DIR_COLORS, CANVAS_HEIGHT
from visualization.annotate import annotate_frame
from video import live_stream as ls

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
    "amber":       "#F59E0B",
    "ruby":        "#E55B4D",
    "blue":        "#3B82F6",
    # keep gold as draw accent for the canvas tool
    "gold":        "#F59E0B",
}
F = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"


def _invalidate_control_room() -> None:
    """Stop live streams so the control room picks up freshly uploaded media."""
    ls.stop_all()
    ls.clear_state()
    st.session_state.pop("decision_flow", None)
    st.session_state.pop("_last_decision_t", None)
    st.session_state.live = False


# ── Register the drawing component ────────────────────────────────────────────
_TOOL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "polygon_tool")
_polygon_tool = components.declare_component("polygon_tool", path=_TOOL_DIR)


def draw_shape_tool(
    image_b64: str, width: int, height: int, mode: str, accent: str, key: str
) -> Optional[Dict[str, Any]]:
    """Render the pen-tool canvas. Returns {'points': [...], 'nonce': n} on save."""
    return _polygon_tool(
        image_b64=image_b64,
        width=width,
        height=height,
        mode=mode,
        accent=C["gold"],  # amber used as canvas draw accent
        key=key,
        default=None,
    )


def _frame_to_b64(frame: np.ndarray, disp_w: int, disp_h: int) -> str:
    resized = cv2.resize(frame, (disp_w, disp_h))
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    buf = BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def _section_label(text: str) -> None:
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:10px;'
        f'margin:22px 0 10px;padding-bottom:6px;'
        f'border-bottom:1px solid {C["border"]};">'
        f'  <div style="width:3px;height:14px;border-radius:2px;'
        f'  background:{C["blue"]};flex:none;"></div>'
        f'  <span style="font-family:{F};font-size:11px;font-weight:600;'
        f'  letter-spacing:0.07em;text-transform:uppercase;color:{C["text-dim"]};">'
        f'  {text}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ── Vertex editor (adjust saved shapes) ───────────────────────────────────────
def vertex_editor(direction: str, idx: int, shape: Dict[str, Any]) -> None:
    pts = shape["points"]
    with st.expander(f"Edit Vertices — {shape['label'].upper()} #{idx + 1}", expanded=False):
        new_pts: List[Tuple[float, float]] = []
        for i in range(0, len(pts), 4):
            cols = st.columns(4)
            for j, col in enumerate(cols):
                k = i + j
                if k >= len(pts):
                    break
                with col:
                    x = st.number_input(f"Pt {k+1} X", value=float(pts[k][0]), step=1.0,
                                        key=f"vx_{direction}_{idx}_{k}",
                                        label_visibility="collapsed")
                    y = st.number_input(f"Pt {k+1} Y", value=float(pts[k][1]), step=1.0,
                                        key=f"vy_{direction}_{idx}_{k}",
                                        label_visibility="collapsed")
                    new_pts.append((x, y))

        b1, b2 = st.columns(2)
        with b1:
            if st.button("✓ Apply Changes", key=f"applyv_{direction}_{idx}",
                         use_container_width=True):
                st.session_state.config[direction]["shapes"][idx]["points"] = new_pts
                st.rerun()
        with b2:
            if st.button("✕ Delete Shape", key=f"delv_{direction}_{idx}",
                         use_container_width=True):
                st.session_state.config[direction]["shapes"].pop(idx)
                st.rerun()


# ── Main panel ────────────────────────────────────────────────────────────────
def annotation_panel(direction: str) -> None:
    cfg = st.session_state.config[direction]

    # ── Header ────────────────────────────────────────────────────────────
    st.markdown(
        f'''
        <div style="padding:16px 20px;margin-bottom:18px;
                    background:{C["surface"]};
                    border:1px solid {C["border"]};
                    border-radius:8px;">
          <div style="display:flex;align-items:center;gap:12px;">
            <div style="width:32px;height:32px;border-radius:6px;
                        background:{C["blue"]}18;border:1px solid {C["blue"]}40;
                        display:flex;align-items:center;justify-content:center;
                        font-size:14px;flex:none;">📐</div>
            <div>
              <div style="font-family:{F};font-size:16px;font-weight:700;
                          letter-spacing:-0.01em;color:{C["text"]};">
                {direction.upper()} Sector
              </div>
              <div style="font-family:{F};font-size:11px;color:{C["text-dim"]};margin-top:2px;">
                Upload media, sketch vectors, and commit shapes.
              </div>
            </div>
          </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    # ── Upload ─────────────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        f"Upload media — {direction.title()}",
        type=["jpg", "jpeg", "png", "mp4", "mov", "avi"],
        key=f"upload_{direction}",
    )
    if uploaded is not None:
        file_sig = (uploaded.name, uploaded.size)
        sig_key = f"upload_sig_{direction}"
        if st.session_state.get(sig_key) != file_sig:
            st.session_state[sig_key] = file_sig

            is_video = bool(uploaded.type and uploaded.type.startswith("video"))
            cfg["media_type"] = "video" if is_video else "image"

            decoded = None
            if is_video:
                tmp = f"/tmp/ss_{direction}_{uploaded.name}"
                with open(tmp, "wb") as f:
                    f.write(uploaded.getbuffer())
                cap = cv2.VideoCapture(tmp)
                ok, decoded = cap.read()
                cap.release()
                if ok:
                    cfg["media_bytes"] = tmp
            else:
                buf = np.frombuffer(uploaded.getbuffer(), np.uint8)
                decoded = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                if decoded is not None:
                    cfg["media_bytes"] = uploaded.getbuffer()

            if decoded is None:
                st.error("Could not decode media file.")
                cfg["frame"] = None
            else:
                cfg["frame"] = decoded
                _invalidate_control_room()

    # ── Guard: no frame yet ─────────────────────────────────────────────────
    frame = cfg.get("frame")
    if frame is None:
        st.info("Awaiting media upload to begin annotation.")
        return

    # ── Compute display scale ──────────────────────────────────────────────
    h, w = frame.shape[:2]
    scale = CANVAS_HEIGHT / h
    cfg["scale"] = scale
    disp_w, disp_h = int(w * scale), CANVAS_HEIGHT

    # ── Tool selection ──────────────────────────────────────────────────────
    _section_label("Drawing Tool")
    draw_choice = st.radio(
        "Annotation tool",
        ["Lane (polygon)", "Zebra crossing (polygon)",
         "Stop line (line — 2 pts)", "Count line (line — 2 pts)"],
        key=f"drawmode_{direction}",
        horizontal=True,
        label_visibility="collapsed",
    )
    if "Lane" in draw_choice:
        shape_label, draw_mode = "lane", "polygon"
    elif "Zebra" in draw_choice:
        shape_label, draw_mode = "zebra_crossing", "polygon"
    elif "Stop" in draw_choice:
        shape_label, draw_mode = "stop_line", "line"
    else:
        shape_label, draw_mode = "count_line", "line"

    # ── Lane properties ─────────────────────────────────────────────────────
    lane_id = side = travel = None
    is_focus = False
    if shape_label == "lane":
        _section_label("Lane Metadata")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            lane_id = st.text_input(
                "Lane ID",
                value=f"{direction}_lane_{len([s for s in cfg['shapes'] if s['label']=='lane']) + 1}",
                key=f"laneid_{direction}",
            )
        with c2:
            side = st.selectbox("Cardinal Side", DIRECTIONS, index=DIRECTIONS.index(direction),
                                key=f"side_{direction}")
        with c3:
            travel = st.selectbox("Flow Direction", ["incoming", "outgoing"],
                                  key=f"travel_{direction}")
        with c4:
            is_focus = st.checkbox("Primary Focus", value=True, key=f"focus_{direction}")

    # ── Canvas ──────────────────────────────────────────────────────────────
    _section_label("Canvas")
    image_b64 = _frame_to_b64(frame, disp_w, disp_h)
    result = draw_shape_tool(
        image_b64=image_b64,
        width=disp_w,
        height=disp_h,
        mode=draw_mode,
        accent=C["gold"],
        key=f"tool_{direction}_{shape_label}",
    )

    # Commit the shape exactly once per save (nonce guard)
    if result and isinstance(result, dict) and "points" in result:
        nonce_key = f"tool_nonce_{direction}_{shape_label}"
        if st.session_state.get(nonce_key) != result.get("nonce"):
            st.session_state[nonce_key] = result.get("nonce")
            raw_pts = result["points"]
            min_pts = 2 if draw_mode == "line" else 3
            if len(raw_pts) >= min_pts:
                original_pts = [(p[0] / scale, p[1] / scale) for p in raw_pts]
                entry: Dict[str, Any] = {"label": shape_label, "points": original_pts}
                if shape_label == "lane":
                    entry.update({
                        "id": lane_id or f"{direction}_lane_{len(cfg['shapes']) + 1}",
                        "side": side or direction,
                        "travel": travel or "incoming",
                        "focus": is_focus,
                    })
                cfg["shapes"].append(entry)
                st.success(f"Saved {shape_label} with {len(original_pts)} points.")

    # ── Saved shapes + editor ──────────────────────────────────────────────
    _section_label(f"Saved Shapes · {len(cfg['shapes'])}")
    if not cfg["shapes"]:
        st.markdown(
            f'<div style="font-family:{F};font-size:12px;color:{C["text-faint"]};'
            f'padding:20px;text-align:center;background:{C["surface"]};'
            f'border:1px dashed {C["border-h"]};border-radius:8px;">'
            f'No shapes defined yet</div>',
            unsafe_allow_html=True,
        )
    else:
        for i, s in enumerate(cfg["shapes"]):
            if s["label"] == "lane":
                desc = (f"{s.get('id','?')} · {s.get('side','?')}/{s.get('travel','?')}"
                        f"{'  [Primary]' if s.get('focus') else ''}")
            elif s["label"] == "zebra_crossing":
                desc = f"Zebra Crossing ({len(s['points'])} nodes)"
            elif s["label"] == "stop_line":
                desc = "Stop Line"
            elif s["label"] == "count_line":
                desc = "Count Line"
            else:
                desc = s["label"].replace("_", " ").title()

            label_colors = {
                "lane": C["blue"],
                "zebra_crossing": C["amber"],
                "stop_line": C["ruby"],
                "count_line": C["emerald"],
            }
            lc = label_colors.get(s["label"], C["text-dim"])

            st.markdown(
                f'<div style="display:flex;align-items:center;gap:12px;padding:10px 14px;'
                f'margin-bottom:5px;background:{C["surface"]};'
                f'border:1px solid {C["border"]};border-radius:6px;'
                f'border-left:3px solid {lc};">'
                f'  <span style="font-family:{F};font-size:12px;font-weight:700;'
                f'  color:{C["text-faint"]};min-width:28px;">#{i + 1:02d}</span>'
                f'  <div style="width:1px;height:16px;background:{C["border"]};flex:none;"></div>'
                f'  <span style="font-family:{F};font-size:12px;font-weight:500;'
                f'  color:{C["text"]};flex:1;">{desc}</span>'
                f'  <span style="font-family:{F};font-size:10px;font-weight:600;'
                f'  color:{lc};text-transform:uppercase;letter-spacing:0.05em;">'
                f'  {s["label"].replace("_", " ")}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )
            vertex_editor(direction, i, s)

    # ── Preview overlay ────────────────────────────────────────────────────
    if cfg["shapes"]:
        _section_label("Overlay Preview")
        preview = annotate_frame(frame, [], cfg["shapes"])
        st.image(cv2.cvtColor(preview, cv2.COLOR_BGR2RGB),
                 caption=f"{direction.upper()} overlay",
                 width="stretch")