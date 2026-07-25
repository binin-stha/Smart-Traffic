"""Control Room — real-time MJPEG live tracking dashboard (BatoDrishti UI)."""

import time

import streamlit as st

from config.constants import DIRECTIONS, DIR_META
from engine.decision_flow import DecisionFlow, MAX_HOLD_TIME, PHASE_LABEL, PHASES, YELLOW_TIME
from ui.traffic_light import traffic_light_html
from video import live_stream as ls
from video.sources import ImageSource, VideoSource, CameraSource

MODE_LABEL = {"image": "Still Image", "video": "Video", "live": "Live Camera"}
DOCK_HEIGHT = {"2 × 2": 36, "1 × 4": 58, "4 × 1": 18}
MODEL_LABELS = {
    "yolov8n.pt": "YOLOv8n · Swift", "yolov8s.pt": "YOLOv8s · Balanced",
    "yolo11n.pt": "YOLO11n · Modern Swift", "yolo11s.pt": "YOLO11s · Modern Precise",
}
TRACKER_LABELS = {"botsort.yaml": "BoT-SORT · Stable", "bytetrack.yaml": "ByteTrack · Rapid"}

# ── BatoDrishti Design tokens ─────────────────────────────────────────────────
C = {
    "bg":          "#121212",                     # Deep dark canvas
    "surface":     "#1E1E1E",                     # Mid-slate panel
    "surface-2":   "#252525",                     # Slightly elevated surface
    "border":      "rgba(255,255,255,0.08)",      # Subtle transparent border
    "border-h":    "rgba(255,255,255,0.18)",      # Active border
    "text":        "#F0F0F0",                     # Crisp off-white
    "text-dim":    "#A0A0A0",                     # Muted secondary
    "text-faint":  "#606060",                     # Dim tertiary
    "primary":     "#EAEAEA",                     # Active/primary state
    "emerald":     "#10B981",                     # Live / success / go
    "emerald-dim": "rgba(16,185,129,0.15)",       # Emerald subtle bg
    "amber":       "#F59E0B",                     # Warning / yellow phase
    "amber-dim":   "rgba(245,158,11,0.12)",       # Amber subtle bg
    "ruby":        "#E55B4D",                     # Error / stop / danger
    "ruby-dim":    "rgba(229,91,77,0.12)",        # Ruby subtle bg
    "blue":        "#3B82F6",                     # Info / primary action
    "blue-dim":    "rgba(59,130,246,0.12)",       # Blue subtle bg
}
F = "'Inter', -apple-system, BlinkMacSystemFont, sans-serif"


def _inject_dashboard_css() -> None:
    """BatoDrishti global polish for native Streamlit widgets."""
    st.markdown(
        f"""
        <style>
          @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

          /* ── Button System ── */
          div[data-testid="stButton"] button, .stButton > button {{
              border-radius: 6px !important;
              border: 1px solid {C['border-h']} !important;
              background: rgba(255,255,255,0.05) !important;
              color: {C['text']} !important;
              font-family: {F} !important;
              font-weight: 500 !important;
              font-size: 13px !important;
              letter-spacing: 0.01em !important;
              text-transform: none !important;
              transition: all 0.2s ease;
              min-height: 40px;
          }}
          div[data-testid="stButton"] button:hover {{
              background: rgba(255,255,255,0.10) !important;
              border-color: rgba(255,255,255,0.28) !important;
              box-shadow: 0 4px 12px rgba(0,0,0,0.35) !important;
              transform: translateY(-1px);
          }}
          div[data-testid="stButton"] button[kind="primary"] {{
              background: rgba(59,130,246,0.12) !important;
              border: 1px solid rgba(59,130,246,0.40) !important;
              color: #93C5FD !important;
          }}
          div[data-testid="stButton"] button[kind="primary"]:hover {{
              background: rgba(59,130,246,0.22) !important;
              border-color: rgba(59,130,246,0.65) !important;
              box-shadow: 0 0 20px rgba(59,130,246,0.20) !important;
          }}

          /* ── Widget labels ── */
          div[data-testid="stRadio"] label, div[data-testid="stSelectbox"] label,
          div[data-testid="stSlider"] label, div[data-testid="stNumberInput"] label {{
              font-family: {F} !important;
              font-size: 11px !important;
              font-weight: 600 !important;
              letter-spacing: 0.06em !important;
              text-transform: uppercase !important;
              color: {C['text-dim']} !important;
          }}

          /* ── Input fields ── */
          .stSelectbox div[data-baseweb="select"], .stNumberInput input {{
              background-color: rgba(255,255,255,0.04) !important;
              border: 1px solid {C['border']} !important;
              border-radius: 6px !important;
              color: {C['text']} !important;
              font-family: {F} !important;
              font-size: 13px !important;
              box-shadow: none !important;
          }}

          /* ── Card hover ── */
          .ss-card {{
              background: {C['surface']};
              border: 1px solid {C['border']};
              border-radius: 8px;
              padding: 14px;
              margin-bottom: 10px;
              transition: border-color 0.2s ease, box-shadow 0.2s ease;
          }}
          .ss-card:hover {{
              border-color: {C['border-h']};
              box-shadow: 0 4px 16px rgba(0,0,0,0.35);
          }}

          /* ── Slider track ── */
          [data-testid="stSlider"] > div > div > div {{
              background: {C['blue']} !important;
          }}

          /* ── Geometric Scrollbar ── */
          ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
          ::-webkit-scrollbar-track {{ background: {C['bg']}; }}
          ::-webkit-scrollbar-thumb {{ background: rgba(255,255,255,0.15); border-radius: 3px; }}
          ::-webkit-scrollbar-thumb:hover {{ background: rgba(255,255,255,0.25); }}

          /* ── Animations ── */
          @keyframes pulse-dot {{
              0%, 100% {{ opacity: 1; box-shadow: 0 0 8px {C['emerald']}; }}
              50% {{ opacity: 0.4; box-shadow: 0 0 2px {C['emerald']}; }}
          }}
          @keyframes pulse-amber {{
              0%, 100% {{ opacity: 1; box-shadow: 0 0 8px {C['amber']}; }}
              50% {{ opacity: 0.4; box-shadow: 0 0 2px {C['amber']}; }}
          }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _live_dock(direction: str, port: int, h_vh: int) -> str:
    meta = DIR_META[direction]
    url = f"http://127.0.0.1:{port}/video?dir={direction}"
    return (
        f'<div class="ss-dock" style="height:{h_vh}vh;">'
        f'<img src="{url}" style="width:100%;height:100%;object-fit:cover;display:block;"/>'
        # Top OSD
        f'<div class="ss-osd-top">'
        f'  <div style="display:flex;align-items:center;gap:6px;">'
        f'    <div style="width:7px;height:7px;border-radius:50%;background:{C["emerald"]};'
        f'    animation:pulse-dot 2s infinite;flex:none;"></div>'
        f'    <span class="ss-badge-live">LIVE</span>'
        f'  </div>'
        f'  <span class="ss-dir" style="margin-left:8px;">{meta["arrow"]} {direction.upper()}</span>'
        f'</div>'
        f'</div>'
    )


def _idle_dock(direction: str, h_vh: int) -> str:
    meta = DIR_META[direction]
    return (
        f'<div class="ss-dock" style="height:{h_vh}vh;'
        f'background:repeating-linear-gradient(135deg,{C["surface"]} 0 1px,transparent 1px 12px);'
        f'border:1px dashed {C["border-h"]};">'
        f'<div class="ss-nofeed">'
        f'  <div style="width:32px;height:32px;border-radius:50%;border:2px solid {C["border-h"]};'
        f'  display:flex;align-items:center;justify-content:center;opacity:0.4;">'
        f'    <span style="font-size:14px;">{meta["arrow"]}</span>'
        f'  </div>'
        f'  <span style="font-family:{F};font-size:11px;font-weight:500;color:{C["text-faint"]};'
        f'  letter-spacing:0.05em;text-transform:uppercase;">{direction.upper()} · Awaiting Signal</span>'
        f'</div>'
        f'</div>'
    )


def _card_title(label: str) -> str:
    return (
        f'<div class="ss-card-title">{label}</div>'
    )


def _empty(msg: str) -> str:
    """Small placeholder note for empty cards."""
    return (
        f'<div style="font-family:{F};font-size:12px;color:{C["text-faint"]};'
        f'letter-spacing:0.03em;padding:6px 0;">{msg}</div>'
    )


def _pill(label: str, color: str, bg: str) -> str:
    """Inline status pill badge."""
    return (
        f'<span style="display:inline-flex;align-items:center;gap:4px;'
        f'padding:2px 8px;border-radius:99px;background:{bg};'
        f'border:1px solid {color}55;color:{color};'
        f'font-family:{F};font-size:10px;font-weight:600;'
        f'letter-spacing:0.06em;text-transform:uppercase;">{label}</span>'
    )


def _decision_rail(result) -> str:
    dec = result["decision"] if "decision" in result else result
    phase_curr = dec.get("current_phase")
    light_phase = dec.get("light_phase", "green")
    pending = dec.get("pending_phase")
    held = dec.get("green_held_for", 0.0)
    yellow_timer = dec.get("yellow_timer", 0.0)
    phase_counts = dec.get("phase_counts", {})
    phase_wait = dec.get("phase_wait", {})

    is_yellow = light_phase == "yellow"
    lamp_state = "yellow" if is_yellow else "green"
    light = traffic_light_html(lamp_state, scale=1.15)

    if is_yellow:
        yellow_remaining = max(0.0, YELLOW_TIME - yellow_timer)
        title = f'{PHASE_LABEL.get(phase_curr, "—")} · Clearing'
        title_color = C["amber"]
        subtitle = f'Switching to {PHASE_LABEL.get(pending, "—")} · {yellow_remaining:.0f}s'
        bar_pct = min(yellow_timer / YELLOW_TIME, 1.0) * 100
        bar_color = C["amber"]
        phase_pill = _pill("Yellow Phase", C["amber"], C["amber-dim"])
    else:
        held_disp = min(held, MAX_HOLD_TIME)
        title = PHASE_LABEL.get(phase_curr, "—")
        title_color = C["emerald"]
        subtitle = f'Flow Enabled · {held_disp:.0f}s / {MAX_HOLD_TIME}s'
        bar_pct = min(held / MAX_HOLD_TIME, 1.0) * 100
        bar_color = C["emerald"]
        phase_pill = _pill("Green Phase", C["emerald"], C["emerald-dim"])

    active = (
        f'<div class="ss-card ss-card-active">{_card_title("Active Phase")}'
        f'<div style="display:flex;align-items:center;gap:14px;">{light}'
        f'<div style="flex:1;">'
        f'  <div style="font-family:{F};font-size:20px;font-weight:700;'
        f'  letter-spacing:-0.02em;color:{title_color};">{title}</div>'
        f'  <div style="font-family:{F};font-size:11px;color:{C["text-dim"]};'
        f'  margin-top:4px;">{subtitle}</div>'
        f'  <div style="margin-top:8px;">{phase_pill}</div>'
        f'</div></div>'
        f'<div style="margin-top:14px;height:3px;background:rgba(255,255,255,0.06);'
        f'border-radius:99px;overflow:hidden;">'
        f'  <div style="width:{bar_pct:.0f}%;height:100%;background:{bar_color};'
        f'  border-radius:99px;transition:width .3s;'
        f'  box-shadow:0 0 8px {bar_color}44;"></div>'
        f'</div>'
        f'<div style="margin-top:10px;font-size:11px;color:{C["text-faint"]};font-family:{F};">'
        f'  <span style="color:{C["text-dim"]};">{dec.get("last_rule", "")}</span>'
        f'  <br/>{dec.get("last_reason", "")}'
        f'</div></div>'
    )

    # ── Phase interlock ───────────────────────────────────────────────────────
    lock_rows = ""
    for p in PHASES:
        arrow = DIR_META[p]["arrow"]
        if p == phase_curr and is_yellow:
            pill = _pill("Clearing", C["amber"], C["amber-dim"])
            edge = f"border-left:3px solid {C['amber']};"
            dim = ""
        elif p == phase_curr:
            pill = _pill("Clear", C["emerald"], C["emerald-dim"])
            edge = f"border-left:3px solid {C['emerald']};"
            dim = ""
        elif p == pending:
            pill = _pill("Next", C["blue"], C["blue-dim"])
            edge = f"border-left:3px dashed rgba(59,130,246,0.50);"
            dim = ""
        else:
            pill = _pill("Halted", C["ruby"], C["ruby-dim"])
            edge = f"border-left:3px solid {C['ruby']};"
            dim = "opacity:.55;"
        lock_rows += (
            f'<div style="display:flex;align-items:center;justify-content:space-between;'
            f'padding:10px 12px;margin:5px 0;background:{C["bg"]};'
            f'border-radius:6px;{edge}{dim}">'
            f'  <span style="font-family:{F};font-size:14px;font-weight:500;color:{C["text"]};">'
            f'  {arrow}&nbsp; {PHASE_LABEL[p]}</span>'
            f'  {pill}'
            f'</div>'
        )
    conflict_card = (
        f'<div class="ss-card">{_card_title("Phase Interlock")}'
        f'{lock_rows}'
        f'<div style="font-size:10px;font-family:{F};color:{C["text-faint"]};'
        f'margin-top:10px;line-height:1.6;">'
        f'Strict mechanical exclusivity — only one phase may proceed at a time.</div></div>'
    )

    max_c = max(phase_counts.values()) if phase_counts else 1
    bars = ""
    for p, c in phase_counts.items():
        pct = int(c / max_c * 100) if max_c else 0
        bars += (
            f'<div style="display:flex;align-items:center;gap:12px;margin:10px 0;">'
            f'  <span style="width:48px;font-family:{F};font-size:11px;font-weight:600;'
            f'  color:{C["text-dim"]};">{PHASE_LABEL[p]}</span>'
            f'  <div style="flex:1;height:4px;background:rgba(255,255,255,0.06);border-radius:99px;">'
            f'    <div style="width:{pct}%;height:100%;background:{C["blue"]};'
            f'    border-radius:99px;transition:width .4s ease-out;"></div>'
            f'  </div>'
            f'  <span style="width:30px;text-align:right;font-family:{F};'
            f'  font-size:14px;font-weight:600;color:{C["text"]};">{c}</span>'
            f'</div>'
        )
    load_card = f'<div class="ss-card">{_card_title("Volume Tracking")}{bars}</div>'

    wcells = ""
    for p, w in phase_wait.items():
        alert = w > 90
        b_color = C["ruby"] if alert else C["border-h"]
        t_color = C["ruby"] if alert else C["text"]
        bg_c = C["ruby-dim"] if alert else "rgba(255,255,255,0.04)"
        wcells += (
            f'<div style="flex:1;text-align:center;padding:12px 2px;'
            f'background:{bg_c};border-radius:6px;border:1px solid {b_color}40;">'
            f'  <div style="font-family:{F};font-size:9px;font-weight:600;'
            f'  color:{C["text-faint"]};text-transform:uppercase;letter-spacing:0.06em;">{p[:3]}</div>'
            f'  <div style="font-family:{F};font-size:16px;font-weight:700;'
            f'  margin-top:4px;color:{t_color};">{w:.0f}s</div>'
            f'</div>'
        )
    wait_card = (
        f'<div class="ss-card">{_card_title("Delay Metrics")}'
        f'<div style="font-family:{F};font-size:10px;color:{C["text-faint"]};'
        f'margin-bottom:10px;text-transform:uppercase;letter-spacing:0.06em;">'
        f'Starvation threshold &gt; 90s</div>'
        f'<div style="display:flex;gap:4px;">{wcells}</div></div>'
    )

    chain = ""
    for step in dec["steps"]:
        name = step["name"]
        if name == "DECISION":
            chain += (
                f'<div class="ss-chain" style="font-family:{F};font-size:11px;'
                f'margin-bottom:5px;border-bottom:1px solid {C["border"]};padding-bottom:4px;">'
                f'  <span style="color:{C["text-faint"]};">Decision →</span> '
                f'  <b style="color:{C["primary"]};">{PHASE_LABEL.get(step["detail"]["phase"], "")}</b> '
                f'  · <span style="color:{C["text-dim"]};">{step["detail"]["rule"]}</span>'
                f'</div>'
            )
        elif name == "PHASE" and step.get("alert"):
            chain += (
                f'<div class="ss-chain" style="font-family:{F};font-size:11px;'
                f'margin-bottom:5px;border-bottom:1px solid {C["border"]};padding-bottom:4px;">'
                f'  <span style="color:{C["text-faint"]};">Phase →</span> '
                f'  <b style="color:{C["amber"]};">{step["detail"]}</b>'
                f'</div>'
            )
        elif name == "CONFLICT LOCK":
            chain += (
                f'<div class="ss-chain" style="font-family:{F};font-size:11px;'
                f'margin-bottom:5px;border-bottom:1px solid {C["border"]};padding-bottom:4px;">'
                f'  <span style="color:{C["text-faint"]};">Interlock →</span> '
                f'  <b style="color:{C["ruby"]};">{step["detail"]}</b>'
                f'</div>'
            )
        elif step.get("alert") and name in ("CONGESTION", "STARVATION", "PEDESTRIANS"):
            color = {"CONGESTION": C["amber"], "STARVATION": C["ruby"], "PEDESTRIANS": C["emerald"]}[name]
            chain += (
                f'<div class="ss-chain" style="font-family:{F};font-size:11px;'
                f'margin-bottom:5px;border-bottom:1px solid {C["border"]};padding-bottom:4px;">'
                f'  <span style="color:{C["text-faint"]};">{name.title()} →</span> '
                f'  <b style="color:{color};">{step["detail"]}</b>'
                f'</div>'
            )
    chain_card = (
        f'<div class="ss-card">{_card_title("Logic Chain")}'
        f'{chain or _empty("Awaiting directives…")}'
        f'</div>'
    )

    log = ""
    for e in reversed(dec["decision_log"][-6:]):
        log += (
            f'<div class="ss-log" style="font-family:{F};font-size:11px;margin-bottom:5px;">'
            f'  <span style="color:{C["text-faint"]};">[{e["time"]:.0f}s]</span> '
            f'  <b style="color:{C["primary"]};">{PHASE_LABEL.get(e["to"], e["to"])}</b> '
            f'  <span style="color:{C["text-dim"]};">← {e["rule"]}</span>'
            f'</div>'
        )
    log_card = (
        f'<div class="ss-card">{_card_title("Audit Log")}'
        f'{log or _empty("No entries yet")}'
        f'</div>'
    )

    rules = (
        f'<div class="ss-card">{_card_title("Operational Parameters")}'
        f'<div style="font-family:{F};font-size:11px;color:{C["text-dim"]};'
        f'line-height:2;padding:8px;border-radius:6px;background:rgba(255,255,255,0.03);">'
        f'Low ≤ 5 · High ≥ 15<br>'
        f'Min Green {10}s · Hold {MAX_HOLD_TIME}s<br>'
        f'Amber {YELLOW_TIME}s · Starve 90s'
        f'</div></div>'
    )

    return (
        f'<div class="ss-rail">{active}{conflict_card}{load_card}{wait_card}'
        f'{chain_card}{log_card}{rules}</div>'
    )


def _get_flow() -> DecisionFlow:
    if "decision_flow" not in st.session_state:
        st.session_state.decision_flow = DecisionFlow()
    return st.session_state.decision_flow


@st.fragment(run_every=0.5)
def decision_panel(dirs):
    """Reads the workers' latest counts, runs the rules, feeds lamps back."""
    with ls.shared.lock:
        counts_by_dir = {d: dict(ls.shared.counts[d]) for d in dirs if d in ls.shared.counts}
    if not counts_by_dir:
        st.markdown(
            f'<div class="ss-card" style="text-align:center;padding:30px 10px;'
            f'border:1px dashed {C["border-h"]};">'
            f'  <div class="ss-idle">Awaiting sensor input…</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        return

    now = time.time()
    last = st.session_state.get("_last_decision_t", now)
    dt = max(now - last, 0.05)
    st.session_state._last_decision_t = now

    result = _get_flow().evaluate(counts_by_dir, dt)

    with ls.shared.lock:
        for d, s in result["signal_state"].items():
            ls.shared.signal[d] = s          # workers read this for their lamps

    st.markdown(_decision_rail(result), unsafe_allow_html=True)


def _make_source(direction: str, mode: str):
    cfg = st.session_state.config[direction]
    if mode == "image" and cfg["frame"] is not None:
        return ImageSource(cfg["frame"])
    if mode == "video" and cfg["media_bytes"]:
        return VideoSource(cfg["media_bytes"])
    if mode == "live":
        return CameraSource(st.session_state.get(f"cam_index_{direction}", 0))
    return None


def control_room() -> None:
    _inject_dashboard_css()
    active = st.session_state.get("active_directions", list(DIRECTIONS))

    # ── Dashboard header ───────────────────────────────────────────────────
    st.markdown(
        f'''
        <div style="display:flex;align-items:center;justify-content:space-between;
                    padding:18px 24px;margin-bottom:20px;
                    background:{C["surface"]};
                    border:1px solid {C["border"]};
                    border-radius:10px;
                    box-shadow:0 4px 20px rgba(0,0,0,0.4);">
          <div style="display:flex;align-items:center;gap:16px;">
            <div style="position:relative;">
              <div style="width:10px;height:10px;border-radius:50%;background:{C["emerald"]};
                          box-shadow:0 0 10px {C["emerald"]};animation:pulse-dot 2s infinite;"></div>
            </div>
            <div>
              <div style="font-family:{F};font-size:20px;font-weight:700;
                          letter-spacing:-0.02em;color:{C["text"]};">Control Room</div>
              <div style="font-family:{F};font-size:11px;color:{C["text-dim"]};margin-top:1px;">
                Operational Command Interface</div>
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:8px;">
            <div style="padding:4px 12px;border-radius:99px;background:rgba(16,185,129,0.10);
                        border:1px solid rgba(16,185,129,0.25);
                        font-family:{F};font-size:11px;font-weight:600;
                        color:{C["emerald"]};letter-spacing:0.04em;">
              SYSTEM ONLINE
            </div>
          </div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    # ── Detection settings ─────────────────────────────────────────────────
    d1, d2, d3, d4 = st.columns(4)
    with d1:
        model_name = st.selectbox("Detection Engine", list(MODEL_LABELS),
                                  format_func=MODEL_LABELS.get, key="model_name")
    with d2:
        tracker_name = st.selectbox("Tracking Protocol", list(TRACKER_LABELS),
                                    format_func=TRACKER_LABELS.get, key="tracker_name")
    with d3:
        det_conf = st.slider("Precision Threshold", 0.10, 0.70, 0.25, 0.05, key="det_conf")
    with d4:
        imgsz = st.selectbox("Resolution Matrix", [416, 640, 960], index=1, key="imgsz")
    current_key = (model_name, tracker_name, imgsz)

    # ── Thin section divider ───────────────────────────────────────────────
    st.markdown(
        f'<div style="height:1px;background:{C["border"]};margin:20px 0;'
        f'border-radius:99px;"></div>',
        unsafe_allow_html=True,
    )

    # ── Control strip ──────────────────────────────────────────────────────
    cA, cB, cC = st.columns([2, 2, 3])
    with cA:
        mode = st.radio(
            "Signal Origin", ["image", "video", "live"],
            format_func=lambda m: {"image": "Archival", "video": "Motion", "live": "Live"}[m],
            horizontal=True, key="cr_mode",
        )
    with cB:
        st.radio("Viewport Matrix", ["2 × 2", "1 × 4", "4 × 1"], horizontal=True, key="feed_layout")
    with cC:
        b1, b2, b3 = st.columns(3)
        with b1:
            if st.button("▶ Initiate", type="primary", use_container_width=True):
                port = ls.ensure_server()
                st.session_state.mjpeg_port = port
                st.session_state.active_model_key = current_key
                for d in active:
                    src = _make_source(d, mode)
                    if src is not None:
                        shapes = st.session_state.config[d]["shapes"]
                        ls.start_stream(d, src, model_name, tracker_name,
                                        det_conf, imgsz, 3.0, shapes)
                st.session_state.live = True
                st.rerun()
        with b2:
            if st.button("⏸ Suspend", use_container_width=True):
                ls.pause_all()
                st.session_state.live = False
        with b3:
            if st.button("⏹ Purge", use_container_width=True):
                ls.stop_all()
                ls.clear_state()
                st.session_state.pop("decision_flow", None)
                st.session_state.pop("_last_decision_t", None)
                st.session_state.live = False
                st.rerun()

    # ── Settings change → clean restart ───────────────────────────────────
    if st.session_state.get("live") and st.session_state.get("active_model_key") != current_key:
        ls.stop_all()
        ls.clear_state()
        st.session_state.pop("decision_flow", None)
        st.session_state.live = False
        st.info("System parameters modified — Initiate required to bind changes.")

    # ── Available sources ──────────────────────────────────────────────────
    if mode == "image":
        avail = [d for d in active if st.session_state.config[d]["media_type"] == "image"
                 and st.session_state.config[d]["frame"] is not None]
    elif mode == "video":
        avail = [d for d in active if st.session_state.config[d]["media_type"] == "video"
                 and st.session_state.config[d]["media_bytes"]]
    else:
        avail = list(active)

    if not avail:
        st.warning(f"No {MODE_LABEL[mode].lower()} signals acquired. Ensure configurations in Setup are complete.")
        return

    if mode == "live":
        cam_cols = st.columns(len(avail))
        for col, d in zip(cam_cols, avail):
            with col:
                st.number_input(
                    f"{d.upper()} Camera Index", 0, 9,
                    value=st.session_state.get(f"cam_index_{d}", 0),
                    key=f"cam_index_{d}",
                )

    st.markdown(
        f'<div style="height:1px;background:{C["border"]};margin:20px 0;border-radius:99px;"></div>',
        unsafe_allow_html=True,
    )

    # ── Live feed grid + decision rail ────────────────────────────────────
    layout = st.session_state.get("feed_layout", "2 × 2")
    h = DOCK_HEIGHT.get(layout, 36)
    port = st.session_state.get("mjpeg_port")

    feed_col, rail_col = st.columns([72, 28], gap="large")
    with feed_col:
        if layout == "2 × 2":
            r1 = st.columns(2, gap="medium")
            r2 = st.columns(2, gap="medium")
            slots = [r1[0], r1[1], r2[0], r2[1]]
        elif layout == "1 × 4":
            slots = st.columns(max(len(avail), 1), gap="medium")
        else:
            slots = [st.columns(1)[0] for _ in avail]
        for i, d in enumerate(avail):
            with slots[i % len(slots)]:
                if port:
                    st.markdown(_live_dock(d, port, h), unsafe_allow_html=True)
                else:
                    st.markdown(_idle_dock(d, h), unsafe_allow_html=True)

    with rail_col:
        decision_panel(avail)