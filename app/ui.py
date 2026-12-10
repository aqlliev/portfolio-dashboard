"""
ui.py - look and feel of the Panthers Portfolio Dashboard.

Layout style: a clean SaaS workspace (warm grey canvas, white panels with hairline borders,
black primary buttons, small coloured status pills, compact Inter type). Colour is saved for data.

Colours are chosen by the JOB they do (and checked for colour-blind safety):
  - Blue   = your portfolio. Blue reads as trust and stability, the usual colour of finance brands.
  - Grey   = the benchmark. Neutral, so it reads as "the reference", not as a competitor.
  - Aqua   = Korea, Orange = USA. Two clearly different hues for the two markets.
  - Green / Red = gain / loss (global convention). In Korea the convention is the opposite
    (red = up, blue = down), so the sidebar has a switch. Gains and losses always also carry
    a +/- sign and an arrow, so colour is never the only signal.
  - Amber = "look here" highlights (insights). Warm colours pull attention.
"""
import plotly.graph_objects as go

# --- Palette ---------------------------------------------------------------
BLUE = "#257de0"        # portfolio, primary brand colour
BLUE_DARK = "#1757ac"
GREY = "#6b7280"        # benchmark
KOREA = "#00a888"       # aqua
USA = "#f47230"         # orange
AMBER = "#f2a600"       # highlights
INK = "#111827"
INK_2 = "#4b5563"
GRID = "#e5e7eb"

MARKET_COLOR = {"KR": KOREA, "US": USA}
MARKET_FLAG = {"KR": "🇰🇷", "US": "🇺🇸"}
MARKET_NAME = {"KR": "Korea", "US": "USA"}

# Up/down colours for the two conventions
CONVENTIONS = {
    "Global (green = up)": {"up": "#0a9f22", "up_text": "#047a17", "down": "#dc3c3d", "down_text": "#c42b2c"},
    "Korean (red = up)":   {"up": "#dc3c3d", "up_text": "#c42b2c", "down": "#1f6fd1", "down_text": "#1757ac"},
}

import base64 as _b64
from pathlib import Path as _Path
_LOGO = _Path(__file__).resolve().parent / "assets" / "panthers_logo.png"
LOGO_URI = ("data:image/png;base64," + _b64.b64encode(_LOGO.read_bytes()).decode()) if _LOGO.exists() else ""
ICON_PATH = str(_Path(__file__).resolve().parent / "assets" / "panthers_icon.png")

CURRENCY = {   # symbol, amount invested in the "money" KPI, label
    "USD": ("$", 1_000, "US dollar ($)"),
    "KRW": ("₩", 1_000_000, "Korean won (₩)"),
    "Local": ("", 100, "Local currency (no FX)"),
}

# Shared Plotly config: hide the floating hover modebar so it never collides with legends/titles
PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


# --- Number & text formatting ----------------------------------------------
def pct(x, digits=1, sign=False):
    return f"{x:+.{digits}%}" if sign else f"{x:.{digits}%}"


def article_for_pct(fraction, digits=1):
    """Return 'an' or 'a' for a formatted percentage, e.g. 0.111 -> 'an' ('an 11.1%')."""
    txt = f"{abs(fraction) * 100:.{digits}f}"
    leading = txt.split(".")[0]
    if leading in {"8", "11", "18"} or leading.startswith("8"):
        return "an"
    return "a"


def money(x, sym, compact=True):
    """₩33,460,000 -> ₩33.5M. Compact keeps KPI cards from being cut off."""
    if not compact:
        return f"{sym}{x:,.0f}"
    if abs(x) < 1e4:                                   # $3,229 reads better than $3.23K
        return f"{sym}{x:,.0f}"
    for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= div:
            num = f"{x / div:,.2f}" if abs(x) < 10 * div else f"{x / div:,.1f}"
            return f"{sym}{num.rstrip('0').rstrip('.')}{suf}"      # $10.0K -> $10K
    return f"{sym}{x:,.0f}"


# --- CSS ---------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..24,400..500,0..1,0');

:root { --ink:#18181b; --ink2:#52525b; --muted:#71717a; --line:#e7e5e4; --soft:#f4f4f5; --canvas:#f5f5f4; }
html, body, .stMarkdown, .stText, button, input, textarea { font-family: 'Inter', system-ui, sans-serif; }
h1, h2, h3, h4 { font-family: 'Inter', system-ui, sans-serif; letter-spacing: -0.3px; }
.block-container, [data-testid="stMainBlockContainer"] {
  padding-top: 3.1rem !important; padding-bottom: 3rem !important;
  padding-left: 2rem !important; padding-right: 2rem !important;
  max-width: 100% !important; width: 100% !important;
}
header[data-testid="stHeader"] { background: transparent !important; height: 2.8rem !important; }
.ms { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; line-height: 1;
      display: inline-block; vertical-align: middle; font-size: 1.15em; font-variation-settings: 'FILL' 0, 'wght' 400; }

/* Top bar: breadcrumb + team */
.topbar { display: flex; justify-content: space-between; align-items: center; padding: 2px 0 12px 0;
          border-bottom: 1px solid var(--line); margin-bottom: 14px; }
.crumb { font-size: .84rem; color: var(--muted); }
.crumb b { color: var(--ink); font-weight: 600; }
.avatars { display: flex; align-items: center; }
.av { width: 30px; height: 30px; border-radius: 50%; border: 2px solid #fff; margin-left: -8px; display: inline-flex;
      align-items: center; justify-content: center; font-size: .72rem; font-weight: 700; color: #fff; }
.av-label { font-size: .78rem; color: var(--muted); margin-left: 8px; }

/* Page header */
.page-title { font-size: 1.75rem; font-weight: 800; color: var(--ink); margin: 0 0 4px 0; letter-spacing: -0.6px; }
.page-sub { color: var(--muted); font-size: .92rem; margin: 0 0 12px 0; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 14px 0; }
.chip { background: #fff; border: 1px solid var(--line); color: var(--ink2); border-radius: 8px;
        padding: 3px 10px; font-size: .78rem; font-weight: 500; white-space: nowrap; }
.chip .ms { font-size: 1.05em; color: var(--muted); margin-right: 3px; }

/* Bottom dock navigation (app style, 5 essential views) */
.st-key-nav_wrap {
  position: fixed; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 999990;
  width: min(640px, calc(100vw - 24px)); background: rgba(255,255,255,.94);
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--line); border-radius: 20px; padding: 6px;
  box-shadow: 0 10px 30px rgba(17,24,39,.14), 0 2px 6px rgba(17,24,39,.06);
}
.st-key-nav_wrap [data-testid="stElementContainer"], .st-key-nav_wrap [data-testid="stButtonGroup"] { width: 100% !important; }
.st-key-nav_wrap [role="radiogroup"], .st-key-nav_wrap [data-testid="stButtonGroup"] > div { display: flex; flex-wrap: nowrap; gap: 4px; width: 100%; }
.st-key-nav_wrap [data-testid="stButtonGroup"] button {
  flex: 1 1 0; flex-direction: column; justify-content: center; gap: 2px; min-width: 0;
  border: none !important; border-radius: 14px !important; padding: 7px 4px !important;
  font-size: .74rem !important; font-weight: 600 !important; background: transparent !important; color: var(--muted) !important;
}
.st-key-nav_wrap [data-testid="stButtonGroup"] button p { font-size: .74rem !important; white-space: nowrap; margin: 0; }
.st-key-nav_wrap button > div, .st-key-nav_wrap button span[data-has-shortcut] { width: 100%; overflow: visible !important; }
.st-key-nav_wrap [role="radiogroup"] { width: 100% !important; max-width: none !important; }
.st-key-nav_wrap [role="radiogroup"] button { flex: 1 1 0 !important; width: auto !important; max-width: none !important;
  height: auto !important; min-height: 54px !important; overflow: visible !important; }
.st-key-nav_wrap button span[data-has-shortcut] { display: flex !important; flex-direction: column; align-items: center; gap: 1px; }
.st-key-nav_wrap [data-testid="stButtonGroup"] button [data-testid="stIconMaterial"] { font-size: 1.35rem !important; }
.st-key-nav_wrap [data-testid="stButtonGroup"] button[kind="segmented_controlActive"],
.st-key-nav_wrap [data-testid="stButtonGroup"] button[aria-checked="true"] {
  background: #eef4fd !important; color: #257de0 !important;
}
section.main .block-container, [data-testid="stMainBlockContainer"] { padding-bottom: 110px !important; }
.more-crumb { font-size: .82rem; color: var(--ink2); font-weight: 600; margin: 0 0 10px 0; }
.more-crumb span { color: var(--muted); font-weight: 500; }
.sb-label { font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
            color: var(--muted); margin: 6px 0 4px 2px; }

/* Announcement banner */
.banner { display: flex; align-items: center; gap: 12px; background: #efefed; border: 1px solid var(--line);
          border-radius: 14px; padding: 10px 12px; margin-bottom: 14px; }
.banner .tile { width: 34px; height: 34px; border-radius: 9px; flex: none; display: flex; align-items: center;
                justify-content: center; color: #fff; background: linear-gradient(135deg, #f97316, #ec4899 55%, #8b5cf6); }
.banner .txt { flex: 1; font-size: .88rem; color: var(--ink2); }
.banner .txt b { color: var(--ink); }
.banner a.btn { background: #fff; border: 1px solid var(--line); border-radius: 9px; padding: 6px 12px; font-size: .8rem;
                font-weight: 600; color: var(--ink) !important; text-decoration: none; white-space: nowrap; }

/* Stat cards: balanced 3x2 grid (6 cards) and 4x1 grid (4 cards) */
.kpi-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 10px; }
.kpi-grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 12px; }
.kpi { background: #fff; border-radius: 14px; padding: 14px 16px 12px 16px; border: 1px solid var(--line);
       border-top: 3px solid var(--kpi-accent, transparent); }
.kpi .top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; margin-bottom: 12px; }
.kpi .ic { width: 34px; height: 34px; border-radius: 9px; border: 1px solid var(--line); display: flex;
           align-items: center; justify-content: center; color: var(--ink); flex: none; }
.kpi .ic .ms { font-size: 1.25rem; }
.kpi .cmp { font-size: .74rem; color: var(--muted); text-align: right; line-height: 1.5; min-width: 0; }
.kpi .value { color: var(--ink); font-size: 1.5rem; font-weight: 700; letter-spacing: -0.5px; white-space: nowrap; }
.kpi .label { color: var(--muted); font-size: .8rem; margin-top: 2px; }
.badge { display: inline-block; border-radius: 6px; padding: 1px 7px; font-weight: 600; font-size: .72rem;
         border: 1px solid; white-space: nowrap; }
.vs { white-space: nowrap; }

/* Pills (status tags) */
.pill { display: inline-flex; align-items: center; gap: 3px; border-radius: 6px; padding: 1px 7px; font-size: .72rem;
        font-weight: 600; border: 1px solid; white-space: nowrap; }
.pill .ms { font-size: 1.0em; }

/* Insights card */
.welcome { display: grid; grid-template-columns: 1.1fr 1fr 1.2fr; gap: 12px; margin: 4px 0 16px 0; }
.welcome .w { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 13px 16px; }
.welcome .w.ans { border-color: #257de055; background: #257de00a; }
.welcome .k { font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--ink2); margin-bottom: 6px; }
.welcome .q { font-size: .95rem; color: var(--ink); line-height: 1.45; }
.welcome .big { font-size: 1.45rem; font-weight: 800; color: var(--ink); line-height: 1.2; }
.welcome .sm { font-size: .84rem; color: var(--ink2); margin-top: 4px; line-height: 1.4; }
.welcome ol { margin: 0; padding-left: 18px; color: var(--ink); font-size: .88rem; line-height: 1.6; }
@media (max-width: 900px) { .welcome { grid-template-columns: 1fr; } }
.insights { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 14px 18px; margin: 10px 0 18px 0; }
.insights h4 { margin: 0 0 8px 0; color: var(--ink); font-size: .98rem; font-weight: 700; }
.insights ul { margin: 0; padding-left: 0; list-style: none; }
.insights li { margin: 0; padding: 7px 0; color: var(--ink2); font-size: .9rem; border-top: 1px solid var(--soft); }
.insights li:first-child { border-top: none; }

/* Board (stocks grouped in columns, kanban style) */
.col { background: #efefed; border-radius: 14px; padding: 10px; border: 1px solid var(--line); }
.col-head { display: flex; align-items: center; justify-content: space-between; margin: 2px 2px 10px 2px; }
.col-head .count { background: #fff; border: 1px solid var(--line); border-radius: 6px; font-size: .72rem;
                   font-weight: 600; padding: 0 7px; color: var(--ink2); margin-left: 6px; }
.tcard { background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 12px 13px 10px 13px;
         margin-bottom: 10px; box-shadow: 0 1px 2px rgba(0,0,0,.03); }
.tcard .row1 { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.tcard .tick { font-size: .74rem; color: var(--muted); font-weight: 500; }
.tcard .tick .ms { font-size: 1.05em; margin-right: 2px; }
.tcard .name { font-weight: 700; font-size: .95rem; color: var(--ink); }
.tcard .sub { font-size: .78rem; color: var(--muted); margin: 1px 0 6px 0; }
.tcard .desc { font-size: .78rem; color: var(--ink2); margin-bottom: 8px; line-height: 1.4; }
.tcard .facts { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 9px; }
.tcard .fact { background: var(--soft); border-radius: 6px; padding: 2px 7px; font-size: .72rem; color: var(--ink2); }
.tcard .fact .ms { font-size: 1.0em; color: var(--muted); margin-right: 2px; }
.tcard .foot { display: flex; justify-content: space-between; align-items: center; gap: 6px; flex-wrap: wrap;
               border-top: 1px solid var(--soft); padding-top: 8px; font-size: .74rem; color: var(--ink2); }
.tcard .foot-item { display: inline-flex; align-items: center; gap: 3px; white-space: nowrap; }
.tcard .foot-k { color: var(--muted); font-weight: 500; }
.tcard .foot-v { color: var(--ink); font-weight: 600; }

/* Glossary cards (untruncated, scannable) */
.glossary-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin: 6px 0 18px 0; }
.gcard { background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }
.gcard .ghead { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 6px; }
.gcard .gterm { font-weight: 700; font-size: .9rem; color: var(--ink); }
.gcard .gdesc { font-size: .83rem; color: var(--ink2); line-height: 1.45; }

/* Section headers, takeaways, charts as white panels */
.section { font-size: 1.02rem; font-weight: 700; color: var(--ink); margin: 16px 0 2px 0; }
.section-sub { color: var(--muted); font-size: .84rem; margin: 0 0 8px 0; line-height: 1.35; }
.takeaway { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 9px 13px; color: var(--ink2);
            font-size: .86rem; margin: 4px 0 14px 0; }
.takeaway .ms { color: #f59e0b; }
[data-testid="stPlotlyChart"] { background: #fff; border: 1px solid var(--line); border-radius: 14px;
                                 padding: 8px 10px 4px 10px; overflow: hidden; }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }

/* Multiselect chips: light grey tags instead of solid black, cleanly padded */
[data-testid="stMultiSelectTagsContainer"] [data-tag] { background: #f4f4f5 !important; color: var(--ink) !important;
                                                        border: 1px solid var(--line); font-size: .78rem; }
[data-testid="stMultiSelectTagsContainer"] [data-tag] button { color: var(--muted) !important; }
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
  max-height: 196px; overflow-y: auto;
}

/* Buttons: black primary */
.stDownloadButton button[kind="primary"], .stButton button[kind="primary"] { background: #18181b; border-color: #18181b; }

/* Sidebar: sleek collapsible workspace panel (auto-releases width when collapsed!) */
section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid var(--line); }
section[data-testid="stSidebar"][data-collapsed="true"] {
  width: 0 !important; min-width: 0 !important; max-width: 0 !important; border-right: none !important;
}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { height: 2rem; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 0; }
section[data-testid="stSidebar"] label p { font-weight: 500; font-size: .8rem; color: var(--ink2); }
section[data-testid="stSidebar"] [data-testid="stButtonGroup"] button { padding: 3px 9px !important; }
section[data-testid="stSidebar"] [data-testid="stButtonGroup"] p { font-size: .8rem; }
section[data-testid="stSidebar"] [data-testid="stExpander"] {
  background: #fafaf9; border: 1px solid var(--line); border-radius: 12px; margin-bottom: 8px;
  overflow: hidden; transition: border-color .15s ease, background .15s ease;
}
section[data-testid="stSidebar"] [data-testid="stExpander"]:hover { border-color: #d6d3d1; }
section[data-testid="stSidebar"] [data-testid="stExpander"] details summary {
  padding: 10px 12px !important; font-weight: 600 !important; font-size: .85rem !important; color: var(--ink) !important;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] details[open] {
  background: #ffffff;
}
section[data-testid="stSidebar"] [data-testid="stExpander"] details > div {
  padding: 2px 12px 12px 12px !important;
}
.sb-summary { display: flex; flex-wrap: wrap; gap: 5px; margin: 0 0 12px 0; }
.sb-chip { background: #f4f4f5; border: 1px solid var(--line); color: var(--ink2); border-radius: 7px;
           padding: 2px 8px; font-size: .72rem; font-weight: 600; white-space: nowrap; }

/* Top-right Live Market popover trigger button + dark Bento Heatmap */
.st-key-live_market_btn button[data-testid="stPopoverButton"] {
  background: #18181b !important; color: #ffffff !important; border: 1px solid #18181b !important;
  border-radius: 10px !important; font-weight: 600 !important; font-size: .84rem !important;
  padding: 6px 14px !important;
}
.st-key-live_market_btn button[data-testid="stPopoverButton"]:hover {
  background: #27272a !important; border-color: #27272a !important;
}
.st-key-live_market_btn button[data-testid="stPopoverButton"] p,
.st-key-live_market_btn button[data-testid="stPopoverButton"] span { color: #ffffff !important; }

div[data-testid="stPopoverBody"] {
  min-width: 400px; max-width: 460px; padding: 16px 18px !important;
  border-radius: 18px !important; border: 1px solid #27272a !important; background: #0f172a !important;
}
div[data-testid="stPopoverBody"] [data-testid="stButtonGroup"] button {
  background: #1e293b !important; color: #cbd5e1 !important; border-color: #334155 !important;
  font-size: .76rem !important; padding: 3px 10px !important;
}
div[data-testid="stPopoverBody"] [data-testid="stButtonGroup"] button[aria-pressed="true"],
div[data-testid="stPopoverBody"] [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {
  background: #38bdf8 !important; color: #0f172a !important; border-color: #38bdf8 !important; font-weight: 700 !important;
}
div[data-testid="stPopoverBody"] button[kind="secondary"] {
  background: #1e293b !important; color: #e2e8f0 !important; border: 1px solid #334155 !important;
  border-radius: 9px !important; font-size: .82rem !important; padding: 4px 8px !important;
}
.mh-head { display: flex; justify-content: space-between; align-items: center; margin: 2px 2px 10px 2px; }
.mh-title { color: #38bdf8; font-size: 1.02rem; font-weight: 700; letter-spacing: -0.2px; }
.mh-meta { display: inline-flex; align-items: center; gap: 6px; font-size: .72rem; color: #94a3b8; font-weight: 500; }
.mh-dot { width: 7px; height: 7px; border-radius: 50%; background: #22c55e; display: inline-block;
          box-shadow: 0 0 0 3px rgba(34, 197, 94, .25); }
.mh-dot.cached { background: #f59e0b; box-shadow: 0 0 0 3px rgba(245, 158, 11, .25); }
.mh-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); grid-auto-rows: 64px;
           gap: 6px; margin: 8px 2px 0 2px; }
.mh-tile { border-radius: 12px; padding: 8px 6px; display: flex; flex-direction: column;
           align-items: center; justify-content: center; text-align: center; color: #ffffff;
           transition: transform .15s ease, filter .15s ease; overflow: hidden;
           box-shadow: inset 0 1px 0 rgba(255,255,255,.16); }
.mh-tile:hover { transform: scale(1.02); filter: brightness(1.06); }
.mh-tile.lg { grid-column: span 2; grid-row: span 2; }
.mh-tile.hero { grid-column: span 3; grid-row: span 2; }
.mh-tile.md { grid-column: span 2; grid-row: span 1; }
.mh-tile.wide { grid-column: span 3; grid-row: span 1; }
.mh-sym { font-weight: 800; font-size: .88rem; letter-spacing: -0.2px; line-height: 1.15; white-space: nowrap; }
.mh-tile.lg .mh-sym, .mh-tile.hero .mh-sym { font-size: 1.06rem; }
.mh-px { font-size: .74rem; font-weight: 600; opacity: .92; margin-top: 2px; white-space: nowrap; }
.mh-tile.lg .mh-px, .mh-tile.hero .mh-px { font-size: .86rem; margin-top: 4px; }
.mh-chg { font-size: .74rem; font-weight: 700; margin-top: 2px; white-space: nowrap; }
.mh-tile.lg .mh-chg, .mh-tile.hero .mh-chg { font-size: .88rem; margin-top: 4px; }
.mh-foot { margin: 10px 2px 0 2px; font-size: .7rem; color: #94a3b8; display: flex; justify-content: space-between; }
.ws { display: flex; align-items: center; gap: 8px; padding: 8px; border: 1px solid var(--line); border-radius: 12px;
      margin-bottom: 12px; }
.ws-logo { width: 38px; height: 38px; border-radius: 10px; display: flex; align-items: center; justify-content: center;
           background: #18181b; color: #fff; flex: none; }
.ws-logo .ms { font-size: 1.35rem; }
.ws-logo.img { width: 44px; background: transparent; border-radius: 0; }
.ws-logo.img img { width: 44px; height: auto; display: block; }
.user .ph.img { background: transparent; }
.user .ph.img img { width: 34px; height: auto; display: block; }
.ws-name { font-weight: 700; font-size: .92rem; color: var(--ink); line-height: 1.2; }
.ws-tag { font-size: .66rem; font-weight: 700; background: #18181b; color: #fff; border-radius: 5px; padding: 1px 5px; margin-left: 4px; }
.ws-mail { font-size: .74rem; color: var(--muted); }
.sb-foot { color: var(--muted); font-size: .74rem; line-height: 1.85; margin: 14px 2px 10px 2px; }
.sb-foot .ms { font-size: 1.05em; margin-right: 5px; }
.user { display: flex; align-items: center; gap: 10px; border: 1px solid var(--line); border-radius: 12px; padding: 8px 10px; }
.user .ph { width: 34px; height: 34px; border-radius: 50%; background: linear-gradient(135deg, #257de0, #00a888);
            color: #fff; font-weight: 700; font-size: .8rem; display: flex; align-items: center; justify-content: center; flex: none; }
.user .n { font-weight: 600; font-size: .84rem; color: var(--ink); }
.user .e { font-size: .72rem; color: var(--muted); }

/* Tablet & Phones */
@media (max-width: 1024px) {
  .kpi-grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 768px) {
  .block-container, [data-testid="stMainBlockContainer"] {
    padding-top: 2.8rem !important; padding-left: 1rem !important; padding-right: 1rem !important; padding-bottom: 3.5rem !important;
  }
  .page-title { font-size: 1.35rem; }
  .kpi-grid, .kpi-grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .glossary-grid { grid-template-columns: 1fr; }
  .kpi { padding: 10px 12px; }
  .kpi .value { font-size: 1.2rem; }
  .topbar .avatars { display: none; }
  .banner a.btn { display: none; }
  .st-key-nav_wrap { bottom: 8px; border-radius: 18px; padding: 4px; }
  .st-key-nav_wrap [data-testid="stButtonGroup"] button p { font-size: .68rem !important; }
}
@media (max-width: 460px) {
  .kpi-grid, .kpi-grid-4 { grid-template-columns: 1fr; }
}
/* --- Motion: gentle entrance + hover lift (switched off for reduced-motion users) --- */
@keyframes pp-rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
.welcome .w, .kpi, .insights, .chips .chip, .gcard, .mh-tile { animation: pp-rise .5s cubic-bezier(.2,.7,.2,1) both; }
.welcome .w:nth-child(2) { animation-delay: .08s; } .welcome .w:nth-child(3) { animation-delay: .16s; }
.kpi:nth-child(2) { animation-delay: .06s; } .kpi:nth-child(3) { animation-delay: .12s; }
.kpi:nth-child(4) { animation-delay: .18s; } .kpi:nth-child(5) { animation-delay: .24s; } .kpi:nth-child(6) { animation-delay: .30s; }
.insights { animation-delay: .34s; }
.kpi, .welcome .w, .gcard { transition: transform .18s ease, box-shadow .18s ease; }
.kpi:hover, .welcome .w:hover, .gcard:hover { transform: translateY(-3px); box-shadow: 0 8px 22px rgba(17,24,39,.08); }
.pp-still * { animation: none !important; }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
"""

# Status-pill tones: (background, text, border)
TONES = {
    "green": ("#f0fdf4", "#15803d", "#bbf7d0"), "red": ("#fef2f2", "#dc2626", "#fecaca"),
    "blue": ("#eff6ff", "#1d4ed8", "#bfdbfe"), "purple": ("#faf5ff", "#7e22ce", "#e9d5ff"),
    "pink": ("#fdf2f8", "#be185d", "#fbcfe8"), "teal": ("#f0fdfa", "#0f766e", "#99f6e4"),
    "orange": ("#fff7ed", "#c2410c", "#fed7aa"), "amber": ("#fffbeb", "#b45309", "#fde68a"),
    "grey": ("#f4f4f5", "#52525b", "#e4e4e7"),
}
MARKET_TONE = {"KR": "teal", "US": "orange"}
SECTOR_TONE = {"Tech": "purple", "Finance": "blue", "Energy": "amber"}


def pill(text, tone="grey", icon_name=None):
    bg, fg, bd = TONES[tone]
    ic = f'<span class="ms">{icon_name}</span>' if icon_name else ""
    return f'<span class="pill" style="background:{bg};color:{fg};border-color:{bd}">{ic}{text}</span>'


def sidebar_brand(period_sub="5-year backtest"):
    return (
        f'<div class="ws"><div class="ws-logo img"><img src="{LOGO_URI}" alt="Python Panthers logo"></div>'
        '<div><div class="ws-name">Panthers Portfolio<span class="ws-tag">v2</span></div>'
        f'<div class="ws-mail">Korea vs US · {period_sub}</div></div></div>'
    )


SIDEBAR_USER = (
    f'<div class="user"><div class="ph img"><img src="{LOGO_URI}" alt=""></div><div><div class="n">Team 6 · Python Panthers</div>'
    '<div class="e">Programming for Data Analysis</div></div></div>'
)


# --- HTML building blocks ------------------------------------------------------
def icon(name):
    return f'<span class="ms">{name}</span>'


def topbar(crumbs, people):
    """Breadcrumb on the left, team avatars on the right."""
    crumb = " / ".join(crumbs[:-1] + [f"<b>{crumbs[-1]}</b>"])
    colors = ["#257de0", "#00a888", "#f47230", "#8b5cf6"]
    av = "".join(f'<span class="av" style="background:{colors[i % 4]}" title="{n}">{n[0]}</span>'
                 for i, n in enumerate(people))
    return (f'<div class="topbar"><div class="crumb">{crumb}</div>'
            f'<div class="avatars">{av}<span class="av-label">Team 6</span></div></div>')


def hero(title, subtitle, chips):
    chip_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    return (f'<div class="page-title">{title}</div><div class="page-sub">{subtitle}</div>'
            f'<div class="chips">{chip_html}</div>')


def welcome(question, answer_big, answer_sub, steps):
    """First-visit strip: the client's question, our answer, and how to use the app."""
    st_html = "".join(f"<li>{x}</li>" for x in steps)
    return (f'<div class="welcome"><div class="w"><div class="k">The client asks</div><div class="q">{question}</div></div>'
            f'<div class="w ans"><div class="k">Our answer (current settings)</div><div class="big">{answer_big}</div>'
            f'<div class="sm">{answer_sub}</div></div>'
            f'<div class="w"><div class="k">How to use this dashboard</div><ol>{st_html}</ol></div></div>')


def banner(icon_name, html, link_text=None, href=None):
    btn = f'<a class="btn" href="{href}" target="_self">{link_text}</a>' if link_text else ""
    return (f'<div class="banner"><div class="tile">{icon(icon_name)}</div>'
            f'<div class="txt">{html}</div>{btn}</div>')


def badge(text, good, conv):
    """Small pill: good -> 'up' colour family, bad -> 'down' colour family, None -> grey."""
    if good is None:
        return pill(text, "grey")
    c = conv["up_text"] if good else conv["down_text"]
    return f'<span class="badge" style="background:{c}12;color:{c};border-color:{c}40">{text}</span>'


def kpi_card(label, value, sub_html="", accent=None, icon_name=None, tooltip=""):
    ic = f'<div class="ic">{icon(icon_name)}</div>' if icon_name else "<div></div>"
    style_attr = f' style="--kpi-accent:{accent}"' if accent else ""
    return (f'<div class="kpi"{style_attr} title="{tooltip}"><div class="top">{ic}<div class="cmp">{sub_html}</div></div>'
            f'<div class="value">{value}</div><div class="label">{label}</div></div>')


def glossary_cards(items):
    """Render glossary rows as clean, untruncated two-column cards."""
    cards = []
    for term, desc, better in items:
        cards.append(
            f'<div class="gcard"><div class="ghead"><span class="gterm">{term}</span>'
            f'{pill(better, "grey")}</div><div class="gdesc">{desc}</div></div>'
        )
    return f'<div class="glossary-grid">{"".join(cards)}</div>'


def _heat_color(chg, is_korean_conv=False):
    """Shade-scaled tile background matching Market heatmap intensity."""
    mag = abs(chg)
    up = chg >= 0
    if not is_korean_conv:
        # Global: green up, coral/crimson red down (matches the reference heatmap)
        if up:
            if mag >= 0.03:
                return "#166534"
            if mag >= 0.012:
                return "#228b22"
            return "#4ade80" if mag < 0.004 else "#2e9e5b"
        if mag >= 0.03:
            return "#991b1b"
        if mag >= 0.012:
            return "#dc2626"
        return "#ef5350"
    # Korean convention: red up, blue down
    if up:
        if mag >= 0.03:
            return "#991b1b"
        if mag >= 0.012:
            return "#dc2626"
        return "#ef5350"
    if mag >= 0.03:
        return "#1e3a8a"
    if mag >= 0.012:
        return "#1d4ed8"
    return "#3b82f6"


HEAT_SHORT = {
    "005930.KS": "Samsung",
    "000660.KS": "SK Hynix",
    "035420.KS": "Naver",
    "105560.KS": "KB Fin.",
    "AAPL": "AAPL",
    "NVDA": "NVDA",
    "MSFT": "MSFT",
    "JPM": "JPM",
    "XOM": "XOM",
    "^GSPC": "S&P 500",
    "^KS11": "KOSPI",
}


def market_heatmap_html(quotes, is_live, fetched_at, is_korean_conv=False):
    """Bento-grid live Market heatmap styled with rounded colour-scaled tiles."""
    dot_cls = "mh-dot" if is_live else "mh-dot cached"
    status = f"Live · {fetched_at}" if is_live else f"Latest close · {fetched_at}"

    # Sort by absolute daily move descending and assign gap-free bento tile spans
    ordered = sorted(quotes, key=lambda q: abs(q["change_pct"]), reverse=True)
    n = len(ordered)
    tiles = []
    for i, q in enumerate(ordered):
        if n == 2:
            size_cls = "hero"
        elif n == 4:
            size_cls = "wide"
        elif n == 5:
            size_cls = "hero" if i == 0 else "wide"
        elif n >= 9:
            # 3 large (2x2) + middle md (2x1) + wide (3x1) on last row if remainder == 2
            rem = (n - 3) % 3
            if i < 3:
                size_cls = "lg"
            elif rem == 2 and i >= n - 2:
                size_cls = "wide"
            else:
                size_cls = "md"
        else:
            size_cls = "md"
        bg = _heat_color(q["change_pct"], is_korean_conv=is_korean_conv)
        sym_lbl = HEAT_SHORT.get(q["ticker"], q["ticker"])
        chg = q["change_pct"]
        arrow = "↑" if chg >= 0 else "↓"
        if q["kind"] == "Index":
            px_str = f"{q['price']:,.1f}"
        elif q["currency"] == "KRW":
            px_str = f"₩{q['price']:,.0f}"
        else:
            px_str = f"${q['price']:,.2f}"
        tip = f"{q['name']} ({q['ticker']}): {px_str} ({chg:+.2%})"
        tiles.append(
            f'<div class="mh-tile {size_cls}" style="background:{bg}" title="{tip}">'
            f'<div class="mh-sym">{sym_lbl}</div>'
            f'<div class="mh-px">{px_str}</div>'
            f'<div class="mh-chg">{arrow} {abs(chg):.2%}</div>'
            f'</div>'
        )

    conv_note = "Red = up, blue = down" if is_korean_conv else "Green = up, red = down"
    return (
        f'<div class="mh-head"><span class="mh-title">Market heatmap</span>'
        f'<span class="mh-meta"><span class="{dot_cls}"></span>{status}</span></div>'
        f'<div class="mh-grid">{"".join(tiles)}</div>'
        f'<div class="mh-foot"><span>1-day move · Yahoo Finance</span><span>{conv_note}</span></div>'
    )


def colored(x, conv, fmt="{:+.1%}"):
    """Return text coloured by sign, with an arrow so colour is not the only signal."""
    arrow = "▲" if x >= 0 else "▼"
    c = conv["up_text"] if x >= 0 else conv["down_text"]
    return f'<span style="color:{c};font-weight:700;white-space:nowrap">{arrow} {fmt.format(x)}</span>'


# --- Plotly styling --------------------------------------------------------------
def style(fig, height=420, title=None, legend=True, margin=None):
    """One consistent chart look: white card, generous margins, automargin axes, clean top legend."""
    top_margin = 62 if (title and legend) else (48 if (title or legend) else 22)
    default_margin = dict(l=16, r=24, t=top_margin, b=24)
    if margin:
        default_margin.update(margin)
    fig.update_layout(
        template="plotly_white", height=height, autosize=True,
        title=dict(text=title, x=0, xanchor="left", font=dict(size=15, color=INK, family="Inter")) if title else None,
        font=dict(family="Inter, system-ui, sans-serif", size=12, color=INK_2),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=default_margin,
        hoverlabel=dict(bgcolor="#ffffff", font_size=12, font_family="Inter"),
        legend=dict(orientation="h", y=1.04, yanchor="bottom", x=0, xanchor="left", title=None,
                    font=dict(size=12)) if legend else None,
        showlegend=legend,
    )
    fig.update_xaxes(showgrid=False, linecolor="#d1d5db", ticks="outside", tickcolor="#d1d5db", automargin=True)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#d1d5db", automargin=True)
    return fig


def diverging(conv):
    """down colour -> grey -> up colour, for return heatmaps."""
    return [[0, conv["down"]], [0.5, "#f3f4f6"], [1, conv["up"]]]


def empty_fig(msg):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=15, color=INK_2))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style(fig, 200, legend=False)
