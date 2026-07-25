"""Reusable traffic-signal renderer (BatoDrishti dark housing with glowing lamps)."""

# Signal lamp colors — kept functionally identical, housing chrome updated
SIGNAL_COLORS = {
    "red":    ("#FF6B6B", "#E55B4D", "#2D0A0A", "#140505"),
    "yellow": ("#FFDF00", "#F59E0B", "#332700", "#1A1400"),
    "green":  ("#50C878", "#10B981", "#042110", "#020A05"),
}


def effective_lamp(state: str, remaining: float = None) -> str:
    """Green flips to yellow in the last 3 seconds before a phase change."""
    if state == "green" and remaining is not None and remaining < 3.0:
        return "yellow"
    return state if state in SIGNAL_COLORS else "red"


def traffic_light_html(state: str, scale: float = 1.0, horizontal: bool = False) -> str:
    """Return HTML for a dark-mode signal housing (BatoDrishti style) with glow lamps."""
    state = state if state in SIGNAL_COLORS else "red"

    # Calibrated base dimensions
    lamp = int(18 * scale)
    gap = int(10 * scale)
    pad = int(12 * scale)
    border_w = max(1, int(1.5 * scale))
    radius = max(2, int(4 * scale))

    lamps_html = ""
    for name in ("red", "yellow", "green"):
        on = name == state
        bright, main, off_base, off_dark = SIGNAL_COLORS[name]

        if on:
            # Warm glowing core on dark base
            bg = f"radial-gradient(circle at 50% 50%, {bright} 10%, {main} 60%, {off_dark} 100%)"
            glow = (
                f"box-shadow: "
                f"0 0 {int(12*scale)}px {int(2*scale)}px {main}BB, "
                f"0 0 {int(26*scale)}px {int(6*scale)}px {main}44, "
                f"inset 0 0 {int(4*scale)}px rgba(0,0,0,0.5);"
            )
        else:
            # Dark jewel tone for inactive lamp
            bg = f"linear-gradient(135deg, {off_base} 0%, {off_dark} 100%)"
            glow = (
                f"box-shadow: "
                f"inset 0 {int(3*scale)}px {int(6*scale)}px rgba(0,0,0,0.8), "
                f"0 {int(1*scale)}px 0px rgba(255,255,255,0.04);"
            )

        lamps_html += (
            f'<div style="width:{lamp}px; height:{lamp}px; border-radius:50%; '
            f'background:{bg}; {glow} '
            f'border: {border_w}px solid rgba(255,255,255,0.12); '
            f'position: relative; '
            f'transition: background 0.2s ease, box-shadow 0.2s ease;">'
            f'</div>'
        )

    direction = "row" if horizontal else "column"

    # BatoDrishti dark housing — rounded, no Art Deco corner accents
    return (
        f'<div style="display:inline-flex; flex-direction:{direction}; gap:{gap}px; '
        f'padding:{pad}px; '
        f'background: #1E1E1E; '
        f'border: {border_w}px solid rgba(255,255,255,0.12); '
        f'border-radius: {radius}px; '
        f'position: relative; '
        f'box-shadow: 0 4px 16px rgba(0,0,0,0.6), inset 0 0 12px rgba(0,0,0,0.5);">'
        f'{lamps_html}'
        f'</div>'
    )