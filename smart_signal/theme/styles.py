"""BatoDrishti-inspired dark-mode design system for Smart Signal."""

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Base Canvas ── */
.stApp {
    background-color: #121212;
    background-image:
        radial-gradient(ellipse at 20% 10%, rgba(59,130,246,0.04) 0%, transparent 50%),
        radial-gradient(ellipse at 80% 90%, rgba(16,185,129,0.03) 0%, transparent 50%);
    color: #F0F0F0;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

header, #MainMenu, footer, [data-testid="stHeader"], [data-testid="stDecoration"] {
    visibility: hidden;
}
.block-container { padding-top: 1.2rem; max-width: 1500px; }

/* ── Typography ── */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Inter', sans-serif !important;
    color: #F0F0F0 !important;
    font-weight: 600 !important;
    letter-spacing: -0.02em !important;
    text-transform: none !important;
}
p, span, div, label {
    font-family: 'Inter', sans-serif;
    color: #F0F0F0;
}
small, [data-testid="stCaptionContainer"] {
    color: #A0A0A0 !important;
    font-size: 11px;
    letter-spacing: 0.03em;
}

/* ── Inputs — clean underline ── */
.stTextInput input,
.stSelectbox div[data-baseweb="select"],
.stNumberInput input {
    background-color: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.10) !important;
    border-radius: 6px !important;
    color: #F0F0F0 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 13px !important;
    box-shadow: none !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.stTextInput input:focus,
.stSelectbox div[data-baseweb="select"]:focus-within {
    border-color: rgba(255,255,255,0.30) !important;
    box-shadow: 0 0 0 3px rgba(255,255,255,0.05) !important;
}

/* ── Buttons ── */
.stButton > button {
    background-color: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.12) !important;
    color: #F0F0F0 !important;
    border-radius: 6px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    letter-spacing: 0.01em !important;
    padding: 0.45rem 1.1rem !important;
    transition: all 0.2s ease;
    text-transform: none !important;
}
.stButton > button:hover {
    background-color: rgba(255,255,255,0.10) !important;
    border-color: rgba(255,255,255,0.22) !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.3) !important;
    transform: translateY(-1px);
}
.stButton > button[kind="primary"] {
    background-color: rgba(59,130,246,0.15) !important;
    border: 1px solid rgba(59,130,246,0.40) !important;
    color: #93C5FD !important;
}
.stButton > button[kind="primary"]:hover {
    background-color: rgba(59,130,246,0.25) !important;
    border-color: rgba(59,130,246,0.60) !important;
    box-shadow: 0 0 16px rgba(59,130,246,0.20) !important;
}

/* ── Radio selectors ── */
[data-testid="stRadio"] label { color: #A0A0A0 !important; font-size: 13px; }
[data-testid="stRadio"] label[data-checked="true"],
[data-testid="stRadio"] label:has(input:checked) { color: #F0F0F0 !important; font-weight: 500; }

/* ── Bordered containers = elevated cards ── */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #1E1E1E !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 8px !important;
    transition: all 0.2s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: rgba(255,255,255,0.16) !important;
    box-shadow: 0 8px 24px rgba(0,0,0,0.4), 0 0 0 1px rgba(255,255,255,0.05);
}

/* ── Progress ── */
.stProgress > div > div > div {
    background: linear-gradient(90deg, #3B82F6, #60A5FA) !important;
    border-radius: 99px;
}
.stProgress > div { background: rgba(255,255,255,0.08) !important; border-radius: 99px; height: 6px; }

/* ── Dividers ── */
hr {
    border: none !important;
    border-top: 1px solid rgba(255,255,255,0.08) !important;
    margin: 1.5rem 0 !important;
}

/* ── Checkboxes ── */
.stCheckbox span[data-baseweb="checkbox"] div {
    border-radius: 4px !important;
    border: 1px solid rgba(255,255,255,0.20) !important;
    background-color: transparent !important;
}
.stCheckbox span[data-baseweb="checkbox"] div[aria-checked="true"] {
    background-color: #3B82F6 !important;
    border-color: #3B82F6 !important;
}

/* ── Alerts / info banners ── */
[data-testid="stAlert"] {
    border-radius: 8px !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 13px !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #121212; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.15); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.25); }
</style>
"""

DASHBOARD_CSS = """
<style>
/* ── BatoDrishti Control-Room Component Classes ── */

/* Decision rail — scrollable right panel */
.ss-rail {
    height: calc(100vh - 150px);
    overflow-y: auto;
    padding-right: 4px;
}

/* Camera dock — base */
.ss-dock {
    position: relative;
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid rgba(255,255,255,0.10);
    background: #121212;
    box-shadow: 0 4px 20px rgba(0,0,0,0.5);
}
.ss-dock img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

/* No-feed overlay */
.ss-nofeed {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 10px;
    color: #606060;
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    letter-spacing: 0.04em;
}

/* OSD overlays on camera docks */
.ss-osd-top {
    position: absolute;
    top: 0; left: 0; right: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 12px;
    background: linear-gradient(180deg, rgba(0,0,0,0.80), rgba(0,0,0,0));
}
.ss-osd-bot {
    position: absolute;
    bottom: 0; left: 0; right: 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 12px;
    background: linear-gradient(0deg, rgba(0,0,0,0.80), rgba(0,0,0,0));
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    color: #A0A0A0;
}
.ss-dir {
    font-family: 'Inter', sans-serif;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: #F0F0F0;
    flex: 1;
}
.ss-osd-counts { font-size: 11px; color: #A0A0A0; }

/* ── Decision cards ── */
.ss-card {
    background: #1E1E1E;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 8px;
    padding: 14px;
    margin-bottom: 10px;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
    position: relative;
}
.ss-card:hover {
    border-color: rgba(255,255,255,0.14);
    box-shadow: 0 4px 16px rgba(0,0,0,0.3);
}
.ss-card-active {
    border-left: 3px solid #10B981;
}
.ss-card-title {
    font-family: 'Inter', sans-serif;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #A0A0A0;
    margin-bottom: 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid rgba(255,255,255,0.06);
}
.ss-idle {
    color: #606060;
    font-size: 12px;
    font-family: 'Inter', sans-serif;
    text-align: center;
    padding: 14px 0;
    letter-spacing: 0.03em;
}
.ss-chain {
    font-size: 12px;
    color: #A0A0A0;
    padding: 3px 0;
}
.ss-chain-k { color: #606060; }
.ss-log {
    font-size: 11px;
    padding: 4px 0;
    border-bottom: 1px solid rgba(255,255,255,0.05);
}
.ss-rules {
    font-family: 'Inter', sans-serif;
    font-size: 11px;
    color: #A0A0A0;
    letter-spacing: 0.03em;
}

/* ── Status badge pills ── */
.ss-badge-live {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 8px; border-radius: 99px;
    background: rgba(16,185,129,0.15);
    border: 1px solid rgba(16,185,129,0.35);
    color: #10B981; font-size: 10px; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.06em;
}
.ss-badge-connecting {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 8px; border-radius: 99px;
    background: rgba(245,158,11,0.12);
    border: 1px solid rgba(245,158,11,0.30);
    color: #F59E0B; font-size: 10px; font-weight: 600;
    text-transform: uppercase; letter-spacing: 0.06em;
}

/* ── Keyframe animations ── */
@keyframes pulse-dot {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.4; transform: scale(0.85); }
}
@keyframes spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}
@keyframes fade-in {
    from { opacity: 0; transform: translateY(4px); }
    to { opacity: 1; transform: translateY(0); }
}

/* ── Tighten layout ── */
.block-container { padding-top: 0.8rem !important; }
[data-testid="stHorizontalBlock"] { gap: 0.6rem !important; }
</style>
"""