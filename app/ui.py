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
# Style: clean SaaS workspace. Warm light-grey canvas, white panels with hairline borders,
# black primary buttons, small coloured status pills, compact Inter typography.
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..24,400..500,0..1,0');

:root { --ink:#18181b; --ink2:#52525b; --muted:#71717a; --line:#e7e5e4; --soft:#f4f4f5; --canvas:#f5f5f4; }
html, body, .stMarkdown, .stText, button, input, textarea { font-family: 'Inter', system-ui, sans-serif; }
h1, h2, h3, h4 { font-family: 'Inter', system-ui, sans-serif; letter-spacing: -0.3px; }
.block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1360px; }
.ms { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; line-height: 1;
      display: inline-block; vertical-align: middle; font-size: 1.15em; font-variation-settings: 'FILL' 0, 'wght' 400; }

/* Top bar: breadcrumb + team */
.topbar { display: flex; justify-content: space-between; align-items: center; padding: 2px 0 14px 0;
          border-bottom: 1px solid var(--line); margin-bottom: 18px; }
.crumb { font-size: .84rem; color: var(--muted); }
.crumb b { color: var(--ink); font-weight: 600; }
.avatars { display: flex; align-items: center; }
.av { width: 30px; height: 30px; border-radius: 50%; border: 2px solid #fff; margin-left: -8px; display: inline-flex;
      align-items: center; justify-content: center; font-size: .72rem; font-weight: 700; color: #fff; }
.av-label { font-size: .78rem; color: var(--muted); margin-left: 8px; }

/* Page header */
.page-title { font-size: 1.75rem; font-weight: 800; color: var(--ink); margin: 0 0 4px 0; letter-spacing: -0.6px; }
.page-sub { color: var(--muted); font-size: .92rem; margin: 0 0 14px 0; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 16px 0; }
.chip { background: #fff; border: 1px solid var(--line); color: var(--ink2); border-radius: 8px;
        padding: 3px 10px; font-size: .78rem; font-weight: 500; }
.chip .ms { font-size: 1.05em; color: var(--muted); margin-right: 3px; }

/* Announcement banner */
.banner { display: flex; align-items: center; gap: 12px; background: #efefed; border: 1px solid var(--line);
          border-radius: 14px; padding: 9px 10px 9px 10px; margin-bottom: 16px; }
.banner .tile { width: 34px; height: 34px; border-radius: 9px; flex: none; display: flex; align-items: center;
                justify-content: center; color: #fff; background: linear-gradient(135deg, #f97316, #ec4899 55%, #8b5cf6); }
.banner .txt { flex: 1; font-size: .88rem; color: var(--ink2); }
.banner .txt b { color: var(--ink); }
.banner a.btn { background: #fff; border: 1px solid var(--line); border-radius: 9px; padding: 6px 12px; font-size: .8rem;
                font-weight: 600; color: var(--ink) !important; text-decoration: none; white-space: nowrap; }

/* Stat cards */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(138px, 1fr)); gap: 10px; margin-bottom: 8px; }
.kpi { background: #fff; border-radius: 14px; padding: 14px 16px 12px 16px; border: 1px solid var(--line); }
.kpi .top { display: flex; justify-content: space-between; align-items: flex-start; gap: 6px; margin-bottom: 14px; }
.kpi .ic { width: 34px; height: 34px; border-radius: 9px; border: 1px solid var(--line); display: flex;
           align-items: center; justify-content: center; color: var(--ink); flex: none; }
.kpi .ic .ms { font-size: 1.25rem; }
.kpi .cmp { font-size: .72rem; color: var(--muted); text-align: right; line-height: 1.5; }
.kpi .value { color: var(--ink); font-size: 1.45rem; font-weight: 700; letter-spacing: -0.5px; white-space: nowrap; }
.kpi .label { color: var(--muted); font-size: .8rem; margin-top: 1px; }
.badge { display: inline-block; border-radius: 6px; padding: 1px 6px; font-weight: 600; font-size: .72rem; border: 1px solid; }
.vs { white-space: nowrap; }

/* Pills (status tags) */
.pill { display: inline-flex; align-items: center; gap: 3px; border-radius: 6px; padding: 1px 7px; font-size: .72rem;
        font-weight: 600; border: 1px solid; white-space: nowrap; }
.pill .ms { font-size: 1.0em; }

/* Insights card */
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
.tcard .foot { display: flex; justify-content: space-between; align-items: center; border-top: 1px solid var(--soft);
               padding-top: 8px; font-size: .74rem; color: var(--ink2); }
.tcard .foot span .ms { font-size: 1.05em; color: var(--muted); margin-right: 2px; }

/* Section headers, takeaways, charts as white panels */
.section { font-size: 1.02rem; font-weight: 700; color: var(--ink); margin: 18px 0 2px 0; }
.section-sub { color: var(--muted); font-size: .84rem; margin: 0 0 8px 0; }
.takeaway { background: #fff; border: 1px solid var(--line); border-radius: 10px; padding: 8px 12px; color: var(--ink2);
            font-size: .86rem; margin: 2px 0 14px 0; }
.takeaway .ms { color: #f59e0b; }
[data-testid="stPlotlyChart"] { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 6px 8px; }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }

/* Tabs as a floating glass dock at the bottom of the screen (like a mobile app tab bar).
   Auto-hides while scrolling down, comes back on scroll up or when scrolling stops (see DOCK_JS). */
.block-container { padding-bottom: 8rem !important; }
.stElementContainer:has(> [data-testid="stHtml"]) { display: none; }   /* the script holder takes no space */
.stTabs [role="tablist"] {
  position: fixed !important; left: 50%; bottom: 18px; z-index: 999990;
  transform: translateX(-50%); width: auto; max-width: calc(100vw - 20px);
  display: flex; gap: 2px; padding: 6px; overflow: visible; border: none;
  background: linear-gradient(180deg, rgba(255,255,255,.72), rgba(255,255,255,.48));
  backdrop-filter: blur(24px) saturate(190%); -webkit-backdrop-filter: blur(24px) saturate(190%);
  border-radius: 28px; outline: 1px solid rgba(255,255,255,.75);
  box-shadow: 0 18px 40px rgba(15,23,42,.18), 0 3px 8px rgba(15,23,42,.08),
              inset 0 1px 0 rgba(255,255,255,.95), inset 0 -1px 1px rgba(255,255,255,.35);
  transition: transform .6s cubic-bezier(.22,1.25,.36,1), opacity .35s ease;
}
body.dock-hidden .stTabs [role="tablist"] {
  transform: translate(-50%, calc(100% + 44px)) scale(.92); opacity: 0; pointer-events: none;
}
.stTabs [data-testid="stTab"] {
  position: relative; min-width: 68px; height: auto; padding: 7px 10px 6px 10px !important; border: none !important;
  border-radius: 22px; background: transparent !important; box-shadow: none !important;
  transition: transform .25s cubic-bezier(.3,1.4,.5,1);
}
.stTabs [data-testid="stTab"]:hover { transform: translateY(-2px); }
.stTabs [data-testid="stTab"]:active { transform: scale(.9); }
.stTabs [data-testid="stTab"]::after, .stTabs [data-testid="stTab"]::before { display: none !important; }
.stTabs [data-testid="stTab"] [data-testid="stMarkdownContainer"] { position: relative; z-index: 1; }
.stTabs [data-testid="stTab"] p {
  display: flex; flex-direction: column; align-items: center; gap: 3px; margin: 0;
  font-size: .68rem !important; font-weight: 600; color: #52525b; line-height: 1.1; white-space: nowrap;
}
.stTabs [data-testid="stTab"] p span[role="img"] {
  display: block !important; font-size: 1.45rem; line-height: 1; vertical-align: middle !important; color: #3f3f46;
  transition: transform .35s cubic-bezier(.3,1.5,.5,1), color .25s;
}
.stTabs [data-testid="stTab"][aria-selected="true"] p { color: #18181b; }
.stTabs [data-testid="stTab"][aria-selected="true"] p span[role="img"] { color: #257de0; transform: scale(1.12); }
/* The moving "liquid" bubble behind the active tab: React Aria animates it between tabs */
.stTabs .react-aria-SelectionIndicator {
  display: block !important; position: absolute !important; inset: 0 !important; height: auto !important;
  border-radius: 22px; z-index: 0;
  background: linear-gradient(180deg, rgba(255,255,255,.98), rgba(255,255,255,.82)) !important;
  box-shadow: 0 6px 16px rgba(37,125,224,.18), 0 1px 3px rgba(15,23,42,.10), inset 0 1px 0 #fff,
              inset 0 0 0 1px rgba(37,125,224,.10);
  transition: translate .5s cubic-bezier(.3,1.35,.45,1), width .5s cubic-bezier(.3,1.35,.45,1) !important;
}
@media (min-width: 769px) {
  .stTabs [role="tablist"] { left: calc(50% + var(--sbw, 0px) / 2); max-width: calc(100vw - var(--sbw, 0px) - 24px); }
}
@media (max-width: 640px) {
  .stTabs [role="tablist"] { width: calc(100vw - 20px); bottom: 12px; justify-content: space-between; }
  .stTabs [data-testid="stTab"] { min-width: 0; flex: 1; padding: 7px 2px 6px 2px !important; }
  .stTabs [data-testid="stTab"] p { font-size: .62rem !important; }
}
@media (prefers-reduced-motion: reduce) {
  .stTabs [role="tablist"], .stTabs [data-testid="stTab"], .stTabs .react-aria-SelectionIndicator { transition: none !important; }
}

/* Multiselect chips: light grey tags instead of solid black */
[data-testid="stMultiSelectTagsContainer"] [data-tag] { background: #f4f4f5 !important; color: var(--ink) !important;
                                                        border: 1px solid var(--line); }
[data-testid="stMultiSelectTagsContainer"] [data-tag] button { color: var(--muted) !important; }

/* Buttons: black primary like the reference */
.stDownloadButton button[kind="primary"], .stButton button[kind="primary"] { background: #18181b; border-color: #18181b; }

/* Sidebar: workspace panel */
section[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid var(--line); }
@media (min-width: 769px) { section[data-testid="stSidebar"] { width: 330px !important; min-width: 330px !important; } }
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { height: 2rem; }
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top: 0; }
section[data-testid="stSidebar"] label p { font-weight: 500; font-size: .8rem; color: var(--ink2); }
section[data-testid="stSidebar"] [data-testid="stButtonGroup"] button { padding: 3px 10px !important; }
section[data-testid="stSidebar"] [data-testid="stButtonGroup"] p { font-size: .82rem; }
.ws { display: flex; align-items: center; gap: 10px; padding: 8px; border: 1px solid var(--line); border-radius: 12px;
      margin-bottom: 14px; }
.ws-logo { width: 38px; height: 38px; border-radius: 10px; display: flex; align-items: center; justify-content: center;
           background: #18181b; color: #fff; flex: none; }
.ws-logo .ms { font-size: 1.35rem; }
.ws-name { font-weight: 700; font-size: .92rem; color: var(--ink); line-height: 1.2; }
.ws-tag { font-size: .66rem; font-weight: 700; background: #18181b; color: #fff; border-radius: 5px; padding: 1px 5px; margin-left: 4px; }
.ws-mail { font-size: .74rem; color: var(--muted); }
.sb-sec { display: flex; align-items: center; justify-content: space-between; font-size: .76rem; font-weight: 600;
          color: var(--muted); margin: 10px 2px 2px 2px; }
.sb-sec .l { display: flex; align-items: center; gap: 7px; color: var(--ink); font-size: .86rem; }
.sb-sec .l .ms { font-size: 1.2rem; }
.sb-foot { color: var(--muted); font-size: .74rem; line-height: 1.9; margin: 14px 2px 10px 2px; }
.sb-foot .ms { font-size: 1.05em; margin-right: 5px; }
.user { display: flex; align-items: center; gap: 10px; border: 1px solid var(--line); border-radius: 12px; padding: 8px 10px; }
.user .ph { width: 34px; height: 34px; border-radius: 50%; background: linear-gradient(135deg, #257de0, #00a888);
            color: #fff; font-weight: 700; font-size: .8rem; display: flex; align-items: center; justify-content: center; }
.user .n { font-weight: 600; font-size: .84rem; color: var(--ink); }
.user .e { font-size: .72rem; color: var(--muted); }

/* Phones */
@media (max-width: 640px) {
  .block-container { padding-top: 3.2rem; }
  .page-title { font-size: 1.35rem; }
  .kpi { padding: 10px 12px; }
  .kpi .value { font-size: 1.2rem; }
  .topbar .avatars { display: none; }
  .banner a.btn { display: none; }
}
</style>
"""

# Dock behaviour: hide while scrolling down, show on scroll up / when scrolling stops,
# and bring the content into view when a tab is tapped. Runs once per page.
DOCK_JS = """
<script>
(function () {
  if (window.__panthersDock) return;
  window.__panthersDock = true;
  const body = document.body;
  let last = 0, idle = null, quietUntil = 0;
  function show() { body.classList.remove('dock-hidden'); }
  // keep the dock centred over the main area: track how much of the screen the sidebar covers
  setInterval(function () {
    const sb = document.querySelector('section[data-testid="stSidebar"]');
    const w = sb ? Math.max(0, Math.round(sb.getBoundingClientRect().right)) : 0;
    body.style.setProperty('--sbw', w + 'px');
  }, 300);
  document.addEventListener('scroll', function (e) {
    const el = (e.target === document) ? document.scrollingElement : e.target;
    if (!el || !(el.getAttribute ? (el.getAttribute('data-testid') === 'stMain' || el === document.scrollingElement) : false)) return;
    const y = el.scrollTop, d = y - last;
    last = y;
    if (Date.now() < quietUntil) return;
    if (d > 4 && y > 80) body.classList.add('dock-hidden');
    else if (d < -4) show();
    clearTimeout(idle);
    idle = setTimeout(show, 900);
  }, true);
  document.addEventListener('click', function (e) {
    const tab = e.target.closest && e.target.closest('[data-testid="stTab"]');
    if (!tab) return;
    const tabs = tab.closest('.stTabs');
    quietUntil = Date.now() + 900;
    show();
    setTimeout(function () { tabs.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 60);
  }, true);
})();
</script>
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


SIDEBAR_BRAND = (
    '<div class="ws"><div class="ws-logo"><span class="ms">monitoring</span></div>'
    '<div><div class="ws-name">Panthers Portfolio<span class="ws-tag">v2</span></div>'
    '<div class="ws-mail">Korea vs US · 5-year backtest</div></div></div>'
)

SIDEBAR_USER = (
    '<div class="user"><div class="ph">P6</div><div><div class="n">Team 6 · Python Panthers</div>'
    '<div class="e">Programming for Business Analytics</div></div></div>'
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
    return (f'<div class="kpi" title="{tooltip}"><div class="top">{ic}<div class="cmp">{sub_html}</div></div>'
            f'<div class="value">{value}</div><div class="label">{label}</div></div>')


def colored(x, conv, fmt="{:+.1%}"):
    """Return text coloured by sign, with an arrow so colour is not the only signal."""
    arrow = "▲" if x >= 0 else "▼"
    c = conv["up_text"] if x >= 0 else conv["down_text"]
    return f'<span style="color:{c};font-weight:700">{arrow} {fmt.format(x)}</span>'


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
