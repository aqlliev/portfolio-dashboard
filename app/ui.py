"""
ui.py - look and feel of the Panthers Portfolio Dashboard.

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

CURRENCY = {   # symbol, amount invested in the "money" KPI, label
    "USD": ("$", 10_000, "US dollar ($)"),
    "KRW": ("₩", 10_000_000, "Korean won (₩)"),
    "Local": ("", 100, "Local currency (no FX)"),
}


# --- Number formatting -----------------------------------------------------
def pct(x, digits=1, sign=False):
    return f"{x:+.{digits}%}" if sign else f"{x:.{digits}%}"


def money(x, sym, compact=True):
    """₩33,460,000 -> ₩33.5M. Compact keeps KPI cards from being cut off."""
    if not compact:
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
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,1,0');

/* Typography: Inter everywhere (also set in .streamlit/config.toml so widgets use it) */
html, body, .stMarkdown, .stText, button, input, textarea { font-family: 'Inter', system-ui, sans-serif; }
h1, h2, h3, h4 { font-family: 'Inter', system-ui, sans-serif; letter-spacing: -0.3px; }
.block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1400px; }
.ms { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; line-height: 1;
      display: inline-block; vertical-align: middle; font-size: 1.15em; }

/* Hero banner */
.hero { background: linear-gradient(120deg, #0f4a96 0%, #1b64be 45%, #257de0 100%); color: #fff;
        border-radius: 18px; padding: 26px 30px; margin-bottom: 18px; box-shadow: 0 8px 24px rgba(23,87,172,.25); }
.hero h1 { color: #fff; font-size: 2.0rem; font-weight: 800; margin: 0 0 6px 0; padding: 0; letter-spacing: -0.5px; }
.hero p { color: #e0ecff; font-size: 1.02rem; margin: 0; }
.chips { margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px; }
.chip { background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.28); color: #fff;
        border-radius: 999px; padding: 4px 12px; font-size: .82rem; font-weight: 500; }

/* KPI cards */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(148px, 1fr)); gap: 12px; margin-bottom: 8px; }
.kpi { background: #fff; border-radius: 14px; padding: 14px 16px; border: 1px solid #e5e7eb;
       box-shadow: 0 1px 3px rgba(17,24,39,.06); border-top: 4px solid var(--accent, #257de0); }
.kpi .label { color: #4b5563; font-size: .80rem; font-weight: 600; text-transform: uppercase; letter-spacing: .3px; }
.kpi .value { color: #111827; font-size: 1.5rem; font-weight: 800; margin: 4px 0 2px 0; white-space: nowrap; }
.kpi .sub { font-size: .80rem; color: #4b5563; }
.badge { display: inline-block; border-radius: 6px; padding: 1px 7px; font-weight: 700; font-size: .78rem; }

/* Insight box */
.insights { background: #fffbeb; border: 1px solid #fde68a; border-left: 6px solid #f2a600;
            border-radius: 14px; padding: 14px 20px; margin: 10px 0 16px 0; }
.insights h4 { margin: 0 0 6px 0; color: #92400e; font-size: 1.0rem; }
.insights ul { margin: 0; padding-left: 1.1rem; }
.insights li { margin: 3px 0; color: #111827; font-size: .95rem; }

/* Stock cards */
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; }
.card { background: #fff; border: 1px solid #e5e7eb; border-radius: 14px; padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(17,24,39,.06); border-left: 6px solid var(--mk, #257de0); }
.card .top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.card .name { font-weight: 800; font-size: 1.08rem; color: #111827; }
.card .tick { color: #6b7280; font-size: .8rem; }
.card .ret { font-weight: 800; font-size: 1.45rem; white-space: nowrap; }
.card .desc { color: #4b5563; font-size: .86rem; margin: 6px 0 10px 0; min-height: 2.4em; }
.card .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-bottom: 8px; }
.card .stat { background: #f3f4f6; border-radius: 8px; padding: 5px 7px; }
.card .stat b { display: block; font-size: .95rem; color: #111827; }
.card .stat span { font-size: .70rem; color: #4b5563; text-transform: uppercase; }
.card .story { font-size: .84rem; color: #374151; margin: 2px 0; }
.tag { display: inline-block; border-radius: 999px; padding: 1px 9px; font-size: .72rem; font-weight: 600;
       background: #eef2ff; color: #3730a3; margin-left: 4px; }

/* Section headers and tabs */
.section { font-size: 1.15rem; font-weight: 800; color: #111827; margin: 18px 0 2px 0; }
.section-sub { color: #4b5563; font-size: .9rem; margin: 0 0 6px 0; }
.takeaway { background: #eff6ff; border-radius: 10px; padding: 8px 14px; color: #1e3a8a; font-size: .9rem; margin: 2px 0 14px 0; }
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { background: #fff; border-radius: 10px 10px 0 0; padding: 8px 16px !important; font-weight: 600; }
.stTabs [aria-selected="true"] { background: #257de0 !important; color: #fff !important; }
.stTabs [aria-selected="true"] p { color: #fff !important; }
/* Sidebar: app-style settings screen (brand header, grouped cards, footer) */
section[data-testid="stSidebar"] { background: #f1f4f9; border-right: 1px solid #e5e7eb; }
@media (min-width: 769px) { section[data-testid="stSidebar"] { width: 360px !important; min-width: 360px !important; } }
.vs { white-space: nowrap; }
section[data-testid="stSidebar"] [data-testid="stButtonGroup"] button { padding: 4px 10px !important; }
section[data-testid="stSidebar"] [data-testid="stButtonGroup"] p { font-size: .84rem; }

/* Phones: smaller hero and cards so everything fits one thumb-scroll */
@media (max-width: 640px) {
  .block-container { padding-top: 3.2rem; }
  .hero { padding: 18px 18px; border-radius: 14px; }
  .hero h1 { font-size: 1.4rem; }
  .hero p { font-size: .9rem; }
  .chip { font-size: .74rem; padding: 3px 9px; }
  .kpi { padding: 10px 12px; }
  .kpi .value { font-size: 1.25rem; }
  .kpi .label { font-size: .7rem; }
  .cards { grid-template-columns: 1fr; }
}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { height: 2.2rem; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 0; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"],
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"][class*="border"] {
    background: #ffffff; border: 1px solid #e5e7eb !important; border-radius: 16px; box-shadow: 0 1px 3px rgba(17,24,39,.05); }
section[data-testid="stSidebar"] label p { font-weight: 600; font-size: .84rem; color: #374151; }
.sb-brand { display: flex; align-items: center; gap: 12px; margin: 0 0 14px 0; }
.sb-logo { width: 44px; height: 44px; border-radius: 13px; display: flex; align-items: center; justify-content: center;
           background: linear-gradient(135deg, #0f4a96, #257de0 60%, #00a888); color: #fff; font-size: 1.5rem;
           box-shadow: 0 4px 12px rgba(37,125,224,.35); }
.sb-name { font-weight: 800; font-size: 1.08rem; color: #111827; line-height: 1.15; }
.sb-tag { font-size: .78rem; color: #6b7280; }
.sb-group { display: flex; align-items: center; gap: 9px; font-weight: 700; font-size: .92rem; color: #111827;
            margin: -2px 0 6px 0; }
.sb-tile { width: 30px; height: 30px; border-radius: 9px; display: inline-flex; align-items: center; justify-content: center; }
.sb-foot { color: #6b7280; font-size: .76rem; line-height: 1.9; margin: 6px 4px 0 4px; }
.sb-foot .ms { font-size: 1.05em; color: #9ca3af; margin-right: 4px; }
.sb-team { margin-top: 8px; padding-top: 8px; border-top: 1px solid #e5e7eb; font-weight: 600; color: #4b5563; }
</style>
"""


SIDEBAR_BRAND = (
    '<div class="sb-brand"><div class="sb-logo"><span class="ms">monitoring</span></div>'
    '<div><div class="sb-name">Panthers Portfolio</div><div class="sb-tag">Korea vs US · 5-year backtest</div></div></div>'
)


# --- HTML building blocks ------------------------------------------------------
def icon(name):
    return f'<span class="ms">{name}</span>'


def hero(title, subtitle, chips):
    chip_html = "".join(f'<span class="chip">{c}</span>' for c in chips)
    return f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p><div class="chips">{chip_html}</div></div>'


def badge(text, good, conv):
    """Coloured badge: good -> 'up' colour family, bad -> 'down' colour family, None -> grey."""
    if good is None:
        return f'<span class="badge" style="background:#f3f4f6;color:#4b5563">{text}</span>'
    c = conv["up_text"] if good else conv["down_text"]
    return f'<span class="badge" style="background:{c}1a;color:{c}">{text}</span>'


def kpi_card(label, value, sub_html="", accent=BLUE, icon_name=None, tooltip=""):
    ic = icon(icon_name) + " " if icon_name else ""
    return (f'<div class="kpi" style="--accent:{accent}" title="{tooltip}"><div class="label">{ic}{label}</div>'
            f'<div class="value">{value}</div><div class="sub">{sub_html}</div></div>')


def colored(x, conv, fmt="{:+.1%}"):
    """Return text coloured by sign, with an arrow so colour is not the only signal."""
    arrow = "▲" if x >= 0 else "▼"
    c = conv["up_text"] if x >= 0 else conv["down_text"]
    return f'<span style="color:{c};font-weight:800">{arrow} {fmt.format(x)}</span>'


# --- Plotly styling --------------------------------------------------------------
def style(fig, height=420, title=None, legend=True):
    """One consistent chart look: white card, light grid, readable fonts, unified hover."""
    fig.update_layout(
        template="plotly_white", height=height,
        title=dict(text=title, font=dict(size=16, color=INK, family="Inter")) if title else None,
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=INK_2),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=dict(l=10, r=10, t=60 if title else 20, b=10),
        hoverlabel=dict(bgcolor="#ffffff", font_size=13, font_family="Inter"),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None) if legend else None,
        showlegend=legend,
    )
    fig.update_xaxes(showgrid=False, linecolor="#d1d5db", ticks="outside", tickcolor="#d1d5db")
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#d1d5db")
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
