"""
Panthers Portfolio Dashboard (Team 6, Python Panthers)
"Korea vs US tech, Nov 2021 to Nov 2026: what would a 5-year portfolio have done?"

Run from the project folder:   streamlit run app/streamlit_app.py
All maths comes from analysis.py, so the app and the notebook always agree.
All look-and-feel (colours, cards, chart style) lives in app/ui.py.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so we can import analysis.py
sys.path.insert(0, str(Path(__file__).resolve().parent))       # so we can import ui.py
import analysis as A
import ui

st.set_page_config(page_title="Panthers Portfolio Dashboard",
                   page_icon=ui.ICON_PATH if os.path.exists(ui.ICON_PATH) else "📈",
                   layout="wide", initial_sidebar_state=290)
st.markdown(ui.CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data (cached so it loads only once)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    raw = A.get_prices()                     # reads data/prices.csv (downloads if missing)
    prices, log, outliers = A.clean(raw)
    return prices, log, outliers, A.load_fx()


@st.cache_data
def prices_in(currency):
    """All prices expressed in one currency (KRW, USD or local)."""
    raw_prices, _, _, fx_series = load_data()
    return A.convert_prices(raw_prices, fx_series, currency)


@st.cache_resource
def _live_store():
    """One shared store for live quotes, refreshed in a background thread."""
    import threading
    return {"data": None, "at": 0.0, "busy": False, "thread": None, "lock": threading.Lock()}


def _refresh_live(store, raw_prices):
    import time
    try:
        store["data"] = A.fetch_live_quotes(fallback_prices=raw_prices, timeout=4)
        store["at"] = time.time()
    finally:
        store["busy"] = False


def live_market_quotes(force=False):
    """Latest market quotes for the Live Market popover.

    Speed fix: the popover's code runs on every click anywhere in the app, so quotes must never
    block a click. Stale quotes (over 60 s) are refreshed in a background thread while the last
    quotes are shown; the app only waits on the very first load or when Refresh is pressed.
    """
    import threading
    import time
    store = _live_store()
    raw_prices = load_data()[0]
    if force or store["data"] is None or time.time() - store["at"] > 60:
        with store["lock"]:
            if not store["busy"]:
                store["busy"] = True
                store["thread"] = threading.Thread(target=_refresh_live, args=(store, raw_prices), daemon=True)
                store["thread"].start()
    if (store["data"] is None or force) and store["thread"] is not None:
        store["thread"].join(6)
    return store["data"] or ([], False, "--:--")


prices, clean_log, outliers, fx = load_data()
ALL_STOCKS = [t for t in A.STOCKS if t in prices.columns]
MARKET = {t: A.STOCKS[t][2] for t in ALL_STOCKS}
SECTOR = {t: A.STOCKS[t][1] for t in ALL_STOCKS}

PERIOD_YEARS = {"1Y": 1, "2Y": 2, "3Y": 3, "5Y": 5}
PERIOD_HERO = {
    "1Y": "Your portfolio, one year on",
    "2Y": "Your portfolio, two years on",
    "3Y": "Your portfolio, three years on",
    "5Y": "Your portfolio, five years on",
}
PERIOD_SUB = {
    "1Y": "1-year backtest",
    "2Y": "2-year backtest",
    "3Y": "3-year backtest",
    "5Y": "5-year backtest",
    "Custom": "Custom backtest",
}
TAB_LABELS = {   # keys stay short (used in code); labels are the plain questions a first-time visitor has
    "Overview": ":material/space_dashboard: The answer",
    "Stocks": ":material/view_kanban: Which stocks won?",
    "Risk": ":material/shield: How bumpy was it?",
    "Diversify": ":material/hub: Why mix markets?",
    "Beta": ":material/speed: How market-sensitive?",
    "FAQ": ":material/quiz: Key numbers & FAQ",
    "Calc": ":material/calculate: Investment calculator",
    "Data": ":material/table_view: Data & glossary",
}
DOCK = {   # the 5 essential views, shown as an app-style bottom dock
    "Overview": ":material/home: Home",
    "Stocks": ":material/view_kanban: Stocks",
    "Risk": ":material/shield: Risk",
    "Calc": ":material/calculate: Calculator",
    "FAQ": ":material/quiz: FAQ",
}
MORE = {   # deeper views, opened from the side panel
    "Diversify": ":material/hub: Why mix markets?",
    "Beta": ":material/speed: How market-sensitive?",
    "Data": ":material/table_view: Data & glossary",
}
st.session_state.setdefault("view", "Overview")
st.session_state.setdefault("dock", "Overview")


def _pick_dock():
    v = st.session_state.get("dock")
    if v:
        st.session_state.view, st.session_state.more = v, None
    else:   # tapping the active button again keeps the current view selected
        st.session_state.dock = st.session_state.view if st.session_state.view in DOCK else None


def _pick_more():
    v = st.session_state.get("more")
    if v:
        st.session_state.view, st.session_state.dock = v, None
    elif st.session_state.view in MORE:
        st.session_state.more = st.session_state.view


def label(t):
    """'🇰🇷 Samsung Electronics (005930.KS)' style label for menus."""
    flag = ui.MARKET_FLAG.get(MARKET.get(t), "")
    return f"{flag} {A.name(t)} ({t})".strip()


def short(t):
    """'🇰🇷 Samsung Electronics' style label for chart axes (no ticker, saves space)."""
    return f"{ui.MARKET_FLAG.get(MARKET.get(t), '')} {A.name(t)}".strip()


COMPACT_NAMES = {
    "005930.KS": "Samsung",
    "000660.KS": "SK Hynix",
    "035420.KS": "Naver",
    "105560.KS": "KB Fin.",
    "AAPL": "Apple",
    "NVDA": "Nvidia",
    "MSFT": "Microsoft",
    "JPM": "JPMorgan",
    "XOM": "Exxon",
}


def compact_name(t):
    """Short company name for dense scatter / heatmap / bar axes (full name stays in hover)."""
    return COMPACT_NAMES.get(t, A.name(t))


def _slim(trace):
    """Speed fix: send less data to the browser. Dates go as short 'YYYY-MM-DD' strings and numbers
    are rounded (4 decimals for returns, 2 for money). Charts look and hover exactly the same."""
    for ax in ("x", "y", "z"):
        v = getattr(trace, ax, None)
        if v is None or isinstance(v, str):
            continue
        arr = np.asarray(v)
        if arr.size < 50:
            continue
        if np.issubdtype(arr.dtype, np.datetime64):
            trace[ax] = np.datetime_as_string(arr, unit="D")
        elif np.issubdtype(arr.dtype, np.number):
            big = np.nanmax(np.abs(arr)) >= 100 if np.isfinite(arr).any() else False
            trace[ax] = np.round(arr.astype(float), 2 if big else 4)
        elif arr.dtype == object and len(arr) and hasattr(arr[0], "strftime"):
            trace[ax] = [d.strftime("%Y-%m-%d") for d in arr]


def show_chart(fig):
    """Render every Plotly chart consistently without the overlapping modebar."""
    for tr in fig.data:
        _slim(tr)
    for fr in fig.frames or []:
        for tr in fr.data:
            _slim(tr)
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)


PRESETS = {
    "All 9 stocks": ALL_STOCKS,
    "🇰🇷 Korea only": [t for t in ALL_STOCKS if MARKET[t] == "KR"],
    "🇺🇸 USA only": [t for t in ALL_STOCKS if MARKET[t] == "US"],
    "Tech only (KR + US)": [t for t in ALL_STOCKS if SECTOR[t] == "Tech"],
    "Finance + Energy": [t for t in ALL_STOCKS if SECTOR[t] != "Tech"],
}


def apply_preset():
    if st.session_state.preset:                    # None when the pill is tapped again (deselected)
        st.session_state.picks = PRESETS[st.session_state.preset]


# ---------------------------------------------------------------------------
# Sidebar: the two sections a first-time visitor needs start open; the rest are one click away
# ---------------------------------------------------------------------------
with st.sidebar:
    brand_slot = st.empty()
    summary_slot = st.empty()
    with st.container(key="more_views"):
        st.markdown('<div class="sb-label">More views</div>', unsafe_allow_html=True)
        st.pills("More views", list(MORE), key="more", format_func=MORE.get, selection_mode="single",
                 on_change=_pick_more, label_visibility="collapsed")

    # --- Section 1: Portfolio
    with st.expander(":material/pie_chart: 1. Pick your stocks", expanded=True):
        st.pills("Quick pick", list(PRESETS), key="preset", default="All 9 stocks",
                 selection_mode="single", on_change=apply_preset,
                 help="Fills the stock list in one tap. You can still edit it below.")
        if "picks" not in st.session_state:
            st.session_state.picks = ALL_STOCKS
        picks = st.multiselect("Stocks", ALL_STOCKS, key="picks", format_func=label,
                               placeholder="Add a stock...",
                               help="Pick at least 2 stocks. 🇰🇷 = Korea (.KS), 🇺🇸 = United States.")

    # --- Section 2: Compare & period
    with st.expander(":material/calendar_month: Compare with & time period", expanded=False):
        bench = st.segmented_control("Benchmark", list(A.BENCHMARKS), key="bench", default="^GSPC",
                                     format_func=lambda t: {"^GSPC": "🇺🇸 S&P 500", "^KS11": "🇰🇷 KOSPI"}[t],
                                     help="The market index the portfolio is compared with.") or "^GSPC"
        first, last = prices.index[0].date(), prices.index[-1].date()
        period = st.segmented_control("Period", ["1Y", "2Y", "3Y", "5Y", "Custom"], default="5Y",
                                      key="period") or "5Y"
        if period == "Custom":
            dates = st.slider("Date range", key="dates", min_value=first, max_value=last, value=(first, last),
                              format="YYYY-MM-DD")
        else:
            years = PERIOD_YEARS[period]
            start = max(first, (pd.Timestamp(last) - pd.DateOffset(years=years)).date())
            dates = (start, last)

    # --- Section 3: Strategy
    with st.expander(":material/balance: 2. Split the money", expanded=True):
        rule = st.segmented_control(
            "Weighting rule", ["Equal weight", "Inverse volatility", "Custom (sliders)"], key="rule",
            default="Equal weight",
            format_func=lambda o: {"Equal weight": ":material/drag_handle: Equal",
                                   "Inverse volatility": ":material/shield: Calm",
                                   "Custom (sliders)": ":material/tune: Custom"}[o],
            help="Equal: same amount in each stock. Calm (inverse volatility): calmer stocks get "
                 "more money. Custom: set the weights yourself.") or "Equal weight"
        custom = {}
        if rule == "Custom (sliders)":
            st.caption("Drag the sliders. Weights are automatically rescaled to add up to 100%.")
            for t in picks:
                custom[t] = st.slider(label(t), 0, 100, 50, step=5, key=f"w_{t}")

    # --- Section 4: Display
    with st.expander(":material/palette: Display", expanded=False):
        currency = st.segmented_control(
            "Currency", list(ui.CURRENCY), key="currency", default="USD",
            format_func=lambda c: {"USD": "$ USD", "KRW": "₩ KRW", "Local": "Local"}[c],
            help="USD: Korean stocks are converted with the daily USD/KRW rate, so you see what a "
                 "dollar investor really earned (stock move + currency move). Local: each stock in its own "
                 "currency, without FX effects.") or "USD"
        conv_name = st.segmented_control(
            "Gain / loss colours", list(ui.CONVENTIONS), key="conv", default=list(ui.CONVENTIONS)[0],
            format_func=lambda c: {"Global (green = up)": "🟢 Global", "Korean (red = up)": "🔴 Korean"}[c],
            help="Global markets show gains in green. Korean markets show gains in red and losses in blue.") \
            or list(ui.CONVENTIONS)[0]
        advanced = st.toggle("Show advanced measures", value=False, key="advanced",
                             help="Adds Sortino, Calmar and 1-day VaR to the scorecard and the risk page.")
        fair_beta = st.toggle("Fair beta (home index)", value=True, key="fair_beta",
                              help="On: Korean stocks vs KOSPI, US stocks vs S&P 500. The two markets trade at "
                                   "different hours, so this is the fair comparison. Off: every stock vs the "
                                   "selected benchmark.")

    # Render dynamic brand subtitle + compact active-settings chips right below brand
    brand_sub = PERIOD_SUB.get(period, f"{dates[0]:%b %Y}–{dates[1]:%b %Y}")
    if period == "Custom":
        brand_sub = f"{dates[0]:%b %Y}–{dates[1]:%b %Y}"
    brand_slot.markdown(ui.sidebar_brand(brand_sub), unsafe_allow_html=True)

    short_rule = {"Equal weight": "Equal", "Inverse volatility": "Calm", "Custom (sliders)": "Custom"}[rule]
    cur_chip = {"USD": "$ USD", "KRW": "₩ KRW", "Local": "Local"}[currency]
    summary_slot.markdown(
        f'<div class="sb-summary">'
        f'<span class="sb-chip">{len(picks)} stocks</span>'
        f'<span class="sb-chip">{period}</span>'
        f'<span class="sb-chip">{short_rule}</span>'
        f'<span class="sb-chip">{cur_chip}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )

    beta_mode = "Home index" if fair_beta else "Selected benchmark"
    conv = ui.CONVENTIONS[conv_name]
    sym, invested, cur_label = ui.CURRENCY[currency]
    if fx is None and currency != "Local":
        st.warning("FX file missing, showing local currency.")
        currency, sym, invested, cur_label = "Local", *ui.CURRENCY["Local"]

    st.markdown(f"""<div class="sb-foot">
      <div>{ui.icon('info')} Risk-free rate {A.RISK_FREE:.0%} · {A.TRADING_DAYS} trading days/yr</div>
      <div>{ui.icon('sync_alt')} Daily rebalancing · no fees or taxes</div>
      <div>{ui.icon('database')} Data: Yahoo Finance (adjusted close)</div>
    </div>""" + ui.SIDEBAR_USER, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Guard rails for edge cases (the app should never crash)
# ---------------------------------------------------------------------------
if len(picks) < 2:
    st.markdown(ui.hero("Panthers Portfolio Dashboard", "Korea vs US tech, Nov 2021 to Nov 2026", []), unsafe_allow_html=True)
    st.warning("Please pick at least **2 stocks** in the sidebar to build a portfolio.")
    st.stop()

px_cur = prices_in(currency)
window = px_cur.loc[str(dates[0]):str(dates[1])]
if len(window) < 70:
    st.warning("The date range is too short. Please choose at least about 3 months (70 trading days).")
    st.stop()

r = A.daily_returns(window)                    # daily returns in the chosen currency
r_local = A.daily_returns(prices.loc[str(dates[0]):str(dates[1])])   # local currency, used for beta
rs = r[picks]

if rule == "Equal weight":
    weights = A.equal_weights(picks)
elif rule == "Inverse volatility":
    weights = A.inverse_vol_weights(rs)
else:
    if sum(custom.values()) == 0:
        st.info("All sliders are at 0, so we use equal weights instead.")
    weights = A.normalise(custom, picks)

port = A.portfolio_returns(rs, weights)
bench_r = r[bench]
bench_name = A.BENCHMARKS[bench]
g_port, g_bench = A.growth_of(port), A.growth_of(bench_r)
kp, kb = A.kpis(port), A.kpis(bench_r)
end_value, bench_value = invested * g_port.iloc[-1], invested * g_bench.iloc[-1]
card = A.scorecard(rs)
card["name"] = card.index.map(A.name)
card["market"] = card.index.map(MARKET)
card["sector"] = card.index.map(SECTOR)
kr = [t for t in picks if MARKET[t] == "KR"]
us = [t for t in picks if MARKET[t] == "US"]
start_d, end_d = r.index[0].date(), r.index[-1].date()
total_p, total_b = g_port.iloc[-1] - 1, g_bench.iloc[-1] - 1

# ---------------------------------------------------------------------------
# Key insights: plain-English findings computed from the data
# ---------------------------------------------------------------------------
best, worst = card["total return"].idxmax(), card["total return"].idxmin()
contrib = A.contributions(rs, weights)
top_c = contrib.idxmax()
avg_vol = (card["volatility"] * weights).sum()
ep = A.drawdown_episode(g_port)

headline = (f"<b>{'Beat' if total_p >= total_b else 'Trailed'} the {bench_name}:</b> "
            f"{ui.money(invested, sym)} grew to <b>{ui.money(end_value, sym)}</b> vs {ui.money(bench_value, sym)} "
            f"for the index ({ui.colored(total_p, conv, '{:+.0%}')} vs {ui.colored(total_b, conv, '{:+.0%}')}).")

if (contrib > 0).any():
    pos_share = contrib[top_c] / contrib[contrib > 0].sum()
    art = ui.article_for_pct(weights[top_c], digits=1)
    driver_line = (f"<b>Biggest driver:</b> {A.name(top_c)} added <b>{contrib[top_c]:+.1%}</b> "
                   f"(about <b>{pos_share:.0%}</b> of positive gains) with {art} {weights[top_c]:.1%} weight.")
else:
    art = ui.article_for_pct(weights[top_c], digits=1)
    driver_line = (f"<b>Best cushion:</b> every stock declined in this window; {A.name(top_c)} held up best "
                   f"({contrib[top_c]:+.1%} contribution with {art} {weights[top_c]:.1%} weight).")

ins = [
    headline,
    f"<b>Best stock:</b> {label(best)} {ui.colored(card.loc[best, 'total return'], conv, '{:+.0%}')} · "
    f"<b>Weakest:</b> {label(worst)} {ui.colored(card.loc[worst, 'total return'], conv, '{:+.0%}')}.",
    driver_line,
    f"<b>Diversification works:</b> the stocks swing {avg_vol:.0%} a year on average (weighted), "
    f"but the mix swings only <b>{kp['Volatility']:.0%}</b>, because they don't all fall on the same days.",
    f"<b>Worst stretch:</b> {ep['depth']:.0%} from {ep['peak']:%b %Y} to {ep['trough']:%b %Y}; "
    + (f"fully recovered by {ep['recovery']:%b %Y}." if ep["recovery"] is not None else "not yet fully recovered."),
]
if kr and us:
    kr_g = A.growth_of(A.portfolio_returns(rs[kr], A.equal_weights(kr))).iloc[-1] - 1
    us_g = A.growth_of(A.portfolio_returns(rs[us], A.equal_weights(us))).iloc[-1] - 1
    win = "🇰🇷 Korea" if kr_g >= us_g else "🇺🇸 USA"
    ins.insert(2, f"<b>Korea vs USA:</b> {win} came out ahead. Korea basket "
                  f"{ui.colored(kr_g, conv, '{:+.0%}')}, US basket {ui.colored(us_g, conv, '{:+.0%}')} "
                  f"(equal weights, in {cur_label}).")

# Export table (CSV uses clean machine-friendly names; Data tab formats nicely for display)
out = pd.DataFrame({"portfolio_return": port, "benchmark_return": bench_r,
                    f"portfolio_value_of_{invested}": invested * g_port}).join(rs.add_suffix("_return"))
out.index = out.index.date
out.index.name = "date"


# ---------------------------------------------------------------------------
# Helpers for sections, takeaways and KPI comparisons
# ---------------------------------------------------------------------------
def section(title, sub=""):
    st.markdown(f'<div class="section">{title}</div>' + (f'<div class="section-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def takeaway(text):
    st.markdown(f'<div class="takeaway">{ui.icon("lightbulb")} <b>Takeaway:</b> {text}</div>', unsafe_allow_html=True)


def vs(diff, good_if_higher=True, fmt="{:+.1f} pts", text=None):
    good = (diff >= 0) if good_if_higher else (diff <= 0)
    return ui.badge(text or fmt.format(diff), good, conv) + f'<br><span class="vs">vs {bench_name}</span>'


money_fmt = f"{sym}%{{y:,.0f}}"

# ---------------------------------------------------------------------------
# Top bar, page header, and non-overlapping top view switcher
# ---------------------------------------------------------------------------
current_tab = {**DOCK, **MORE}.get(st.session_state.view, "Home").split(": ", 1)[-1]

tb_left, tb_right = st.columns([5, 1.5], vertical_alignment="center")
with tb_left:
    st.markdown(ui.topbar(["Dashboard", "Korea vs US", current_tab],
                          ["Qodiriy Aqlliev", "Diyorbek Davlatov", "Saidakhror Saidkamolov"]),
                unsafe_allow_html=True)
with tb_right:
    with st.container(key="live_market_btn"):
        with st.popover("Live Market", icon=":material/monitoring:", width="stretch"):
            quotes, is_live, fetched_at = live_market_quotes(force=st.session_state.pop("mh_force", False))
            mh_c1, mh_c2 = st.columns([4.4, 0.9], vertical_alignment="center")
            with mh_c1:
                mh_filter = st.segmented_control(
                    "Filter", ["All", "🇺🇸 US", "🇰🇷 KR", "Indices"], default="All",
                    key="mh_filter", label_visibility="collapsed",
                ) or "All"
            with mh_c2:
                if st.button("", icon=":material/refresh:", help="Refresh live quotes",
                             key="mh_refresh", width="stretch"):
                    st.session_state["mh_force"] = True
                    st.rerun()

            if mh_filter == "🇺🇸 US":
                shown_quotes = [q for q in quotes if q["market"] == "US" and q["kind"] == "Stock"]
            elif mh_filter == "🇰🇷 KR":
                shown_quotes = [q for q in quotes if q["market"] == "KR" and q["kind"] == "Stock"]
            elif mh_filter == "Indices":
                shown_quotes = [q for q in quotes if q["kind"] == "Index"]
            else:
                shown_quotes = quotes

            st.markdown(
                ui.market_heatmap_html(
                    shown_quotes, is_live, fetched_at,
                    is_korean_conv=conv_name.startswith("Korean"),
                ),
                unsafe_allow_html=True,
            )

hero_title = PERIOD_HERO.get(period, f"Your portfolio, {start_d:%b %Y} to {end_d:%b %Y}")
st.markdown(ui.hero(
    hero_title,
    "Korean vs US stocks, real daily prices. Change stocks, weights, dates and currency in the side menu; "
    "every number updates.",
    [f"{ui.icon('calendar_month')} {start_d:%d %b %Y} → {end_d:%d %b %Y}",
     f"{ui.icon('pie_chart')} {len(picks)} stocks · {rule}",
     f"{ui.icon('payments')} {cur_label}",
     f"{ui.icon('flag')} vs {bench_name}"]), unsafe_allow_html=True)

with st.container(key="nav_wrap"):
    st.segmented_control("Dashboard view", list(DOCK), key="dock", format_func=DOCK.get,
                         on_change=_pick_dock, label_visibility="collapsed")
active_tab = st.session_state.view
if active_tab in MORE:
    st.markdown(f'<div class="more-crumb">{ui.icon("menu_open")} {MORE[active_tab].split(": ", 1)[1]} '
                f'<span>· opened from the side panel</span></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# View 1: Overview (lazy-rendered)
# ---------------------------------------------------------------------------
if active_tab == "Overview":
    def welcome_html(v):
        return ui.welcome(
        f"“If I had put {ui.money(invested, sym)} into a mix of Korean and US stocks in {start_d:%B %Y}, "
        "what would I have today, and how bumpy was the ride?”",
        f"{ui.money(invested, sym)} → {ui.money(v, sym)}",
        f"The {bench_name} turned the same {ui.money(invested, sym)} into {ui.money(bench_value, sym)}. "
        f"Worst fall along the way: {abs(kp['Max drawdown']):.0%}.",
        ["Pick stocks in the side menu, or tap <b>Korea only</b> / <b>USA only</b>.",
         "Choose how to split the money: <b>Equal</b>, <b>Calm</b> (more in steadier stocks) or <b>Custom</b>.",
         "Use the dock at the bottom: Stocks, Risk, Calculator and FAQ. Deeper views are in the side panel.",
         "Hover any card or chart for exact numbers."])

    welcome_ph = st.empty()

    money_diff = end_value - bench_value
    def money_card(v):
        return ui.kpi_card(f"{ui.money(invested, sym)} invested became", ui.money(v, sym),
                    vs(money_diff, text=("+" if money_diff >= 0 else "−") + ui.money(abs(money_diff), sym)),
                    accent=ui.BLUE, icon_name="savings",
                    tooltip=f"Exact: {ui.money(end_value, sym, compact=False)}. Benchmark: "
                            f"{ui.money(bench_value, sym, compact=False)}")

    cards = [
        money_card(end_value),
        ui.kpi_card("Total return", ui.pct(total_p, sign=True), vs((total_p - total_b) * 100, fmt="{:+.0f} pts"),
                    accent=ui.BLUE, icon_name="trending_up", tooltip="Gain over the whole period"),
        ui.kpi_card("Annual return (CAGR)", ui.pct(kp["Annual return"]),
                    vs((kp["Annual return"] - kb["Annual return"]) * 100), accent=ui.BLUE, icon_name="show_chart",
                    tooltip="Average yearly growth rate, compounded"),
        ui.kpi_card("Yearly swing (volatility)", ui.pct(kp["Volatility"]),
                    vs((kp["Volatility"] - kb["Volatility"]) * 100, good_if_higher=False),
                    accent=ui.AMBER, icon_name="waves", tooltip="How much the value swings in a year. Lower = calmer"),
        ui.kpi_card("Sharpe ratio", f"{kp['Sharpe']:.2f}", vs(kp["Sharpe"] - kb["Sharpe"], fmt="{:+.2f}"),
                    accent=ui.KOREA, icon_name="balance", tooltip="Sharpe: extra return above a 3% safe rate, per unit of swing. Above 1 is good"),
        ui.kpi_card("Worst fall (max drawdown)", ui.pct(kp["Max drawdown"]),
                    vs((kp["Max drawdown"] - kb["Max drawdown"]) * 100), accent=ui.AMBER, icon_name="trending_down",
                    tooltip="Max drawdown: the biggest drop from a high point to the next low")
    ]
    kpi_ph = st.empty()

    def paint(v, still=False):
        # still=True switches off the entrance animation so the cards don't re-animate on every count frame
        wrap = ' class="pp-still"' if still else ""
        welcome_ph.markdown(f"<div{wrap}>{welcome_html(v)}</div>", unsafe_allow_html=True)
        kpi_ph.markdown(f'<div{wrap}><div class="kpi-grid">{"".join([money_card(v)] + cards[1:])}</div></div>',
                        unsafe_allow_html=True)

    # Motion: on the first visit the headline number counts up from the amount invested
    # to the final value (about 0.8 s, ease-out). Later reruns show the final number at once.
    if not st.session_state.get("counted_up"):
        st.session_state["counted_up"] = True
        import time
        steps = 28
        for k in range(steps):
            ease = 1 - (1 - k / steps) ** 3
            paint(invested + (end_value - invested) * ease, still=True)
            time.sleep(0.028)
        paint(end_value, still=True)
    else:
        paint(end_value)
    st.caption(f"{len(r)} trading days. Badges compare the portfolio with the {bench_name}: "
               f"{conv_name.split('(')[1].split(' =')[0]} means better (for volatility, lower is better). Hover a card for details.")

    st.markdown('<div class="insights" id="key-insights"><h4>' + ui.icon("lightbulb") + ' Key insights</h4><ul>'
                + "".join(f"<li>{i}</li>" for i in ins[1:]) + "</ul></div>", unsafe_allow_html=True)

    section(f"What {ui.money(invested, sym)} invested on {start_d:%d %b %Y} would be worth",
            "Hover the chart to read the value on any day. Drag to zoom, double-click to reset.")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=g_bench.index, y=invested * g_bench, name=bench_name,
                             line=dict(color=ui.GREY, width=2, dash="dot"), hovertemplate=money_fmt))
    fig.add_trace(go.Scatter(x=g_port.index, y=invested * g_port, name="Your portfolio",
                             line=dict(color=ui.BLUE, width=3), fill="tonexty", fillcolor="rgba(37,125,224,0.08)",
                             hovertemplate=money_fmt))
    fig.add_hline(y=invested, line_dash="dot", line_color="#9ca3af",
                  annotation_text="amount invested", annotation_position="bottom right")
    for g, color in ((g_port, ui.BLUE), (g_bench, ui.GREY)):
        fig.add_annotation(x=g.index[-1], y=invested * g.iloc[-1], text=f"<b>{ui.money(invested * g.iloc[-1], sym)}</b>",
                           showarrow=False, xanchor="left", xshift=8, font=dict(color=color, size=13))
    fig.update_layout(hovermode="x unified", yaxis_title=f"Value ({cur_label})")
    ui.style(fig, 440, margin=dict(r=84, t=54))
    fig.update_layout(legend=dict(x=1, xanchor="right", y=1.06, yanchor="bottom"))
    fig.update_xaxes(rangeselector=dict(
        x=0, y=1.06, yanchor="bottom",
        buttons=[dict(count=6, label="6M", step="month", stepmode="backward"),
                 dict(count=1, label="1Y", step="year", stepmode="backward"),
                 dict(step="all", label="All")],
    ))
    # Motion: a Play button redraws the race from day one (one frame every ~2 weeks of trading).
    # Frames use one point per two trading weeks (light to send); the last frame restores the full daily lines.
    wk_p, wk_b = (invested * g_port).iloc[::10], (invested * g_bench).iloc[::10]
    n = len(wk_p)
    cuts = list(range(4, n, 4))
    y_all = pd.concat([invested * g_port, invested * g_bench])
    fig.frames = [go.Frame(data=[go.Scatter(x=wk_b.index[:c], y=wk_b.iloc[:c]),
                                 go.Scatter(x=wk_p.index[:c], y=wk_p.iloc[:c])],
                           traces=[0, 1], name=str(c)) for c in cuts] + [
                  go.Frame(data=[go.Scatter(x=g_bench.index, y=invested * g_bench),
                                 go.Scatter(x=g_port.index, y=invested * g_port)], traces=[0, 1], name="end")]
    fig.update_xaxes(range=[g_port.index[0], g_port.index[-1]])
    fig.update_yaxes(range=[y_all.min() * 0.92, y_all.max() * 1.06])
    fig.update_layout(updatemenus=[dict(
        type="buttons", showactive=False, x=1, xanchor="right", y=-0.12, yanchor="top", direction="left",
        pad=dict(t=0, r=0), bgcolor="#ffffff", bordercolor="#d1d5db", font=dict(size=12, color=ui.INK),
        buttons=[dict(label="▶ Play the 5 years", method="animate",
                      args=[None, dict(frame=dict(duration=100, redraw=False), transition=dict(duration=0),
                                       fromcurrent=False, mode="immediate")])])])
    fig.update_layout(margin=dict(b=64))
    show_chart(fig)
    takeaway(f"your portfolio ended at <b>{ui.money(end_value, sym)}</b>, "
             f"{'above' if end_value >= bench_value else 'below'} the {bench_name} at {ui.money(bench_value, sym)}.")

    left, right = st.columns([2, 3], gap="medium")
    with left:
        section("Where the money goes", "Portfolio weights by market")
        wdf = pd.DataFrame({"stock": [short(t) for t in weights.index], "weight": weights.values,
                            "market": [ui.MARKET_NAME[MARKET[t]] for t in weights.index]}).sort_values("weight")
        fig = px.bar(wdf, x="weight", y="stock", orientation="h", color="market", text="weight",
                     color_discrete_map={"Korea": ui.KOREA, "USA": ui.USA})
        fig.update_traces(texttemplate="%{x:.1%}", textposition="outside", cliponaxis=False,
                          hovertemplate="%{y}: %{x:.1%}<extra></extra>")
        fig.update_xaxes(tickformat=".0%", title=None, range=[0, wdf["weight"].max() * 1.42])
        fig.update_yaxes(title=None)
        show_chart(ui.style(fig, 390, margin=dict(r=32)))
    with right:
        section("🇰🇷 Korea vs 🇺🇸 USA", f"Equal-weight baskets in {cur_label}")
        if kr and us:
            kr_val = invested * A.growth_of(A.portfolio_returns(rs[kr], A.equal_weights(kr)))
            us_val = invested * A.growth_of(A.portfolio_returns(rs[us], A.equal_weights(us)))
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=kr_val.index, y=kr_val, name="Korea basket",
                                     line=dict(color=ui.KOREA, width=2.5), hovertemplate=money_fmt))
            fig.add_trace(go.Scatter(x=us_val.index, y=us_val, name="US basket",
                                     line=dict(color=ui.USA, width=2.5), hovertemplate=money_fmt))
            for series, color in ((kr_val, ui.KOREA), (us_val, ui.USA)):
                fig.add_annotation(x=series.index[-1], y=series.iloc[-1],
                                   text=f"<b>{ui.money(series.iloc[-1], sym)}</b>",
                                   showarrow=False, xanchor="left", xshift=8, font=dict(color=color, size=12))
            fig.update_layout(hovermode="x unified", yaxis_title=f"Value ({cur_label})", xaxis_title=None)
            show_chart(ui.style(fig, 390, margin=dict(r=80)))
        else:
            show_chart(ui.empty_fig("Pick at least one Korean and one US stock to compare the markets."))
    big_w = weights.idxmax()
    slice_txt = (f"about {weights.mean():.0%} of the money in each stock." if weights.max() - weights.min() < 1e-9
                 else f"biggest slice: {A.name(big_w)} at {weights[big_w]:.0%} of the money.")
    if kr and us:
        takeaway(f"{slice_txt} "
                 f"{'🇰🇷 Korea' if kr_val.iloc[-1] >= us_val.iloc[-1] else '🇺🇸 USA'} came out ahead: "
                 f"Korea basket {ui.money(kr_val.iloc[-1], sym)}, US basket {ui.money(us_val.iloc[-1], sym)}.")
    else:
        takeaway(slice_txt)
    if kr and us and currency != "Local":
        moved = "Korean stocks also gained (or lost) from the won's move against the dollar" if currency == "USD" \
            else "US stocks also gained (or lost) from the dollar's move against the won"
        st.caption(f"Currency matters: in {currency}, {moved}. Switch the currency in the sidebar to see the difference.")


# ---------------------------------------------------------------------------
# View 2: Stocks (lazy-rendered)
# ---------------------------------------------------------------------------
elif active_tab == "Stocks":
    section("Stock board", "Every stock as a card. Group by market, sector or benchmark result, and sort inside each column.")
    c1, c2 = st.columns([1.08, 1.25], gap="small")
    with c1:
        group_by = st.segmented_control(
            "Group by", ["Market", "Sector", "vs Index"], default="Market", key="group_by",
            format_func=lambda o: {"Market": ":material/public: Market", "Sector": ":material/category: Sector",
                                   "vs Index": ":material/flag: vs Index"}[o],
        ) or "Market"
    with c2:
        sort_by = st.segmented_control(
            "Sort by", ["Return", "Sharpe", "Volatility", "Drawdown"], default="Return", key="sort_by",
        ) or "Return"
    sort_col = {"Return": "total return", "Sharpe": "sharpe", "Volatility": "volatility",
                "Drawdown": "max drawdown"}[sort_by]

    yr = A.yearly_returns(rs)
    days_in_year = rs.groupby(rs.index.year).size()

    def year_label(y):
        return f"{y}" + ("*" if days_in_year[y] < 200 else "")

    if group_by == "Market":
        groups = [(ui.pill("🇰🇷 Korea", "teal"), [t for t in picks if MARKET[t] == "KR"]),
                  (ui.pill("🇺🇸 USA", "orange"), [t for t in picks if MARKET[t] == "US"])]
    elif group_by == "Sector":
        groups = [(ui.pill(sec, ui.SECTOR_TONE[sec], ic), [t for t in picks if SECTOR[t] == sec])
                  for sec, ic in (("Tech", "memory"), ("Finance", "account_balance"), ("Energy", "local_gas_station"))]
    else:
        beat = card["total return"] >= total_b
        groups = [(ui.pill(f"Beat {bench_name}", "green", "check_circle"), [t for t in picks if beat[t]]),
                  (ui.pill(f"Lagged {bench_name}", "red", "error"), [t for t in picks if not beat[t]])]
    groups = [(h, sorted(ts, key=lambda t: card.loc[t, sort_col], reverse=sort_col != "volatility"))
              for h, ts in groups if ts]

    def stock_card(t):
        row, mk = card.loc[t], MARKET[t]
        e = A.drawdown_episode(A.growth_of(rs[t]))
        yb, yw = yr[t].idxmax(), yr[t].idxmin()
        ret = row["total return"]
        up_tone, down_tone = ("green", "red") if conv_name.startswith("Global") else ("red", "blue")
        ret_pill = ui.pill(f"{'▲' if ret >= 0 else '▼'} {ret:+.0%}", up_tone if ret >= 0 else down_tone)
        rec = f"back by {e['recovery']:%b %Y}" if e["recovery"] is not None else "not recovered yet"
        return f"""<div class="tcard">
  <div class="row1"><span class="tick">{ui.icon('link')}{t}</span>{ret_pill}</div>
  <div class="name">{ui.MARKET_FLAG[mk]} {row['name']}</div>
  <div class="sub">{row['sector']} · {ui.MARKET_NAME[mk]} · weight {weights[t]:.1%}</div>
  <div class="desc">{A.STOCK_INFO.get(t, '')}</div>
  <div class="facts">
    <span class="fact">{ui.icon('emoji_events')}Best {year_label(yb)}: {yr.loc[yb, t]:+.0%}</span>
    <span class="fact">{ui.icon('thunderstorm')}Worst {year_label(yw)}: {yr.loc[yw, t]:+.0%}</span>
    <span class="fact">{ui.icon('south')}Fall {e['depth']:.0%}, {rec}</span>
  </div>
  <div class="foot">
    <span class="foot-item" title="Compound annual growth rate"><span class="foot-k">CAGR</span><span class="foot-v">{row['annual return']:.1%}</span></span>
    <span class="foot-item" title="Annualised volatility"><span class="foot-k">Vol</span><span class="foot-v">{row['volatility']:.0%}</span></span>
    <span class="foot-item" title="Sharpe ratio (risk-free 3%)"><span class="foot-k">Sharpe</span><span class="foot-v">{row['sharpe']:.2f}</span></span>
  </div>
</div>"""

    cols = st.columns(len(groups))
    for col, (head, ts) in zip(cols, groups):
        with col:
            st.markdown(f'<div class="col"><div class="col-head"><span>{head}<span class="count">{len(ts)}</span></span>'
                        f'</div>{"".join(stock_card(t) for t in ts)}</div>', unsafe_allow_html=True)
    st.caption("\\* partial year (fewer than 200 trading days in the selected period). "
               f"All figures in {cur_label}. Company descriptions are general background; all numbers are computed from the price data.")

    section("Scorecard", "Every measure side by side. Click a column header to sort; hover a header for what it means. "
            "Turn on 'Show advanced measures' in the side menu for Sortino, Calmar and VaR.")
    sc = pd.concat([A.scorecard(pd.DataFrame({"Your portfolio": port, bench_name: bench_r})),
                    card.drop(columns=["name", "market", "sector"])])
    sc.index = ["⭐ Your portfolio", f"📊 {bench_name}"] + [label(t) for t in card.index]
    growth_cols = pd.concat([pd.DataFrame({"p": g_port, "b": g_bench}), A.growth_of(rs)], axis=1)
    step = max(1, len(growth_cols) // 60)
    sc["trend"] = [list(growth_cols.iloc[::step, i].round(3)) for i in range(growth_cols.shape[1])]
    sc = sc[["trend"] + [c for c in sc.columns if c != "trend"]]
    if not advanced:                                   # keep the first view jargon-free
        sc = sc.drop(columns=["sortino", "calmar", "VaR 95% (1 day)"])
    sign_cols = [c for c in ["total return", "annual return", "sharpe", "sortino", "calmar"] if c in sc.columns]

    def sign_color(v):
        if not isinstance(v, (int, float)) or pd.isna(v):
            return ""
        return f"color: {conv['up_text'] if v >= 0 else conv['down_text']}; font-weight: 600"

    styled = (sc.style
              .format({c: "{:+.1%}" for c in ["total return", "annual return", "best day", "worst day"]}
                      | {c: "{:.1%}" for c in ["volatility", "max drawdown", "VaR 95% (1 day)", "positive months"] if c in sc.columns}
                      | {c: "{:.2f}" for c in ["sharpe", "sortino", "calmar"] if c in sc.columns})
              .map(sign_color, subset=sign_cols)
              .background_gradient(subset=["volatility"], cmap="Oranges", high=0.9)
              .background_gradient(subset=["max drawdown"], cmap="Oranges_r", low=0.9))
    st.dataframe(styled, width="stretch", height=38 * (len(sc) + 1), column_config={
        "trend": st.column_config.LineChartColumn("Growth", width="small"),
        "total return": st.column_config.Column("Total", help="Gain over the whole period"),
        "annual return": st.column_config.Column("CAGR", help="Compound annual growth rate"),
        "volatility": st.column_config.Column("Vol", help="Yearly swing. Darker = riskier"),
        "sharpe": st.column_config.Column("Sharpe", help="Return per unit of risk (risk-free 3%)"),
        "sortino": st.column_config.Column("Sortino", help="Return per unit of downside deviation"),
        "max drawdown": st.column_config.Column("Max DD", help="Worst peak-to-low fall. Darker = deeper"),
        "calmar": st.column_config.Column("Calmar", help="Annual return / |max drawdown|"),
        "VaR 95% (1 day)": st.column_config.Column("VaR 95%", help="On 95% of days the loss was smaller than this"),
        "best day": st.column_config.Column("Best day"),
        "worst day": st.column_config.Column("Worst day"),
        "positive months": st.column_config.Column("Up mos", help="Share of months with a gain"),
    })

    show = sorted(picks, key=lambda t: card.loc[t, sort_col], reverse=sort_col != "volatility")
    section("Returns by calendar year", "Which years made or lost money for each stock")
    yr_show = yr[show].rename(columns=A.name).T
    yr_show.columns = [year_label(y) for y in yr_show.columns]
    lim = float(np.nanmax(np.abs(yr_show.values))) if yr_show.size else 1
    fig = px.imshow(yr_show * 100, text_auto=".0f", aspect="auto", zmin=-lim * 100, zmax=lim * 100,
                    color_continuous_scale=ui.diverging(conv), labels=dict(color="Return %", x="", y=""))
    fig.update_traces(hovertemplate="%{y}, %{x}: %{z:+.1f}%<extra></extra>", texttemplate="%{z:+.0f}%")
    fig.update_xaxes(type="category")
    show_chart(ui.style(fig, 80 + 42 * len(show), legend=False))
    if yr_show.size:
        cell = yr_show.stack()
        hi_k, lo_k = cell.idxmax(), cell.idxmin()
        takeaway(f"best single year: {hi_k[0]} in {hi_k[1]} ({cell.max():+.0%}); worst: {lo_k[0]} in {lo_k[1]} "
                 f"({cell.min():+.0%}). Even the winners had bad years.")

    section("Growth of each stock", f"Value of {ui.money(invested, sym)} in each stock (blue dotted line = your portfolio)")
    ncol = 3
    nrow = int(np.ceil(len(show) / ncol))
    fig = make_subplots(rows=nrow, cols=ncol, subplot_titles=[
        f"{ui.MARKET_FLAG[MARKET[t]]} {A.name(t)}  {card.loc[t, 'total return']:+.0%}" for t in show],
        vertical_spacing=0.14 if nrow > 1 else 0.2, horizontal_spacing=0.07)
    for i, t in enumerate(show):
        rr_, cc_ = i // ncol + 1, i % ncol + 1
        # small multiples: every 3rd trading day is plenty for a mini chart and is 3x lighter to load
        fig.add_trace(go.Scatter(x=g_port.index[::3], y=invested * g_port.iloc[::3], line=dict(color=ui.BLUE, width=1.2, dash="dot"),
                                 name="Portfolio", showlegend=False, hovertemplate=money_fmt), rr_, cc_)
        g_t = A.growth_of(rs[t])
        fig.add_trace(go.Scatter(x=g_t.index[::3], y=invested * g_t.iloc[::3], name=A.name(t), showlegend=False,
                                 line=dict(color=ui.MARKET_COLOR[MARKET[t]], width=2.2), hovertemplate=money_fmt),
                      rr_, cc_)
    fig.update_annotations(font=dict(size=12, color=ui.INK))
    show_chart(ui.style(fig, 240 * nrow + 40, legend=False, margin=dict(t=36)))
    n_beat = int((card.loc[show, "total return"] > total_p).sum())
    takeaway(f"only {n_beat} of {len(show)} stocks beat the portfolio on their own ({total_p:+.0%}); "
             "the mix rode the winners without needing to pick them.")

    section("Who drove the result?", "Compounded return contribution by stock (Carino-linked; sums exactly to total portfolio return)")
    cdf = pd.DataFrame({"stock": [short(t) for t in contrib.index], "contribution": contrib.values * 100})
    cdf = cdf.sort_values("contribution")
    lo_c, hi_c = float(cdf["contribution"].min()), float(cdf["contribution"].max())
    pad_l = max(8.0, abs(lo_c) * 0.35) if lo_c < 0 else 0.0
    pad_r = max(10.0, abs(hi_c) * 0.28) if hi_c > 0 else 4.0
    fig = px.bar(cdf, x="contribution", y="stock", orientation="h", text="contribution",
                 color=np.where(cdf["contribution"] >= 0, "added", "subtracted"),
                 color_discrete_map={"added": conv["up"], "subtracted": conv["down"]})
    fig.update_traces(texttemplate="%{x:+.1f}%", textposition="outside", cliponaxis=False,
                      hovertemplate="%{y}: %{x:+.1f}% contribution<extra></extra>")
    fig.add_vline(x=0, line_color="#9ca3af", line_width=1)
    fig.update_xaxes(title="Contribution to total portfolio return (%)",
                     range=[min(0.0, lo_c) - pad_l, max(0.0, hi_c) + pad_r])
    fig.update_yaxes(title=None)
    show_chart(ui.style(fig, 80 + 38 * len(cdf), legend=False, margin=dict(r=32)))
    takeaway(f"{A.name(top_c)} contributed {contrib[top_c]:+.1%} out of the portfolio's {total_p:+.1%} total return.")

    with st.expander(":material/ssid_chart: Moving averages for one stock (50- and 200-day)"):
        ma_t = st.selectbox("Stock", picks, format_func=label, key="ma")
        ma = A.moving_averages(window[ma_t])
        section(f"{A.name(ma_t)}: price with 50- and 200-day moving averages",
                "When the 50-day line is above the 200-day line, the medium-term trend is up.")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=ma.index, y=ma["price"], name="Price", line=dict(color=ui.MARKET_COLOR[MARKET[ma_t]], width=2)))
        fig.add_trace(go.Scatter(x=ma.index, y=ma["MA50"], name="50-day average", line=dict(color=ui.BLUE, width=1.5)))
        fig.add_trace(go.Scatter(x=ma.index, y=ma["MA200"], name="200-day average", line=dict(color=ui.INK, width=1.5, dash="dash")))
        fig.update_layout(hovermode="x unified", yaxis_title=f"Price ({cur_label})")
        show_chart(ui.style(fig, 400))


# ---------------------------------------------------------------------------
# View 3: Risk (lazy-rendered)
# ---------------------------------------------------------------------------
elif active_tab == "Risk":
    section("How bad did it get?", "Your portfolio vs the benchmark on the risk numbers clients ask about most")
    ds = A.scorecard(pd.DataFrame({"Your portfolio": port, bench_name: bench_r}))
    P, B = ds.loc["Your portfolio"], ds.loc[bench_name]
    st.markdown('<div class="kpi-grid-4">' + "".join([
        ui.kpi_card("Worst single day", ui.pct(P["worst day"]), vs((P["worst day"] - B["worst day"]) * 100),
                    accent=ui.AMBER, icon_name="bolt", tooltip="Largest one-day loss"),
        *([ui.kpi_card("VaR 95% (1 day)", ui.pct(P["VaR 95% (1 day)"]),
                       vs((P["VaR 95% (1 day)"] - B["VaR 95% (1 day)"]) * 100), accent=ui.AMBER, icon_name="warning",
                       tooltip="On 95% of days the loss was smaller than this"),
           ui.kpi_card("Sortino ratio", f"{P['sortino']:.2f}", vs(P["sortino"] - B["sortino"], fmt="{:+.2f}"),
                       accent=ui.BLUE, icon_name="balance", tooltip="Return per unit of downside deviation")] if advanced else
          [ui.kpi_card("Worst fall", ui.pct(P["max drawdown"]), vs((P["max drawdown"] - B["max drawdown"]) * 100),
                       accent=ui.AMBER, icon_name="trending_down",
                       tooltip="Biggest drop from a high point to the next low (max drawdown)"),
           ui.kpi_card("Typical yearly swing", ui.pct(P["volatility"]),
                       vs((P["volatility"] - B["volatility"]) * 100, good_if_higher=False), accent=ui.AMBER,
                       icon_name="waves", tooltip="Annual volatility. Lower = calmer")]),
        ui.kpi_card("Months with a gain", ui.pct(P["positive months"], 0),
                    vs((P["positive months"] - B["positive months"]) * 100, fmt="{:+.0f} pts"),
                    accent=ui.BLUE, icon_name="calendar_month", tooltip="Share of calendar months that ended up"),
    ]) + "</div>", unsafe_allow_html=True)

    a, b = st.columns(2, gap="medium")
    with a:
        section("Risk vs return", "Up and left is best: higher return, lower swing")
        rr = card[["name", "volatility", "annual return", "market"]].copy()
        rr["group"] = rr["market"].map(ui.MARKET_NAME)
        rr["short_name"] = rr.index.map(compact_name)
        pts = rr[["volatility", "annual return"]].values * 100
        px_, py_ = kp["Volatility"] * 100, kp["Annual return"] * 100
        bx_, by_ = kb["Volatility"] * 100, kb["Annual return"] * 100
        xs_all = np.append(rr["volatility"].values, [kp["Volatility"], kb["Volatility"]]) * 100
        ys_all = np.append(rr["annual return"].values, [kp["Annual return"], kb["Annual return"]]) * 100
        x_span = max(14.0, float(xs_all.max() - xs_all.min()))
        y_span = max(14.0, float(ys_all.max() - ys_all.min()))
        x_min, x_max = float(xs_all.min() - x_span * 0.34), float(xs_all.max() + x_span * 0.34)
        y_min, y_max = float(ys_all.min() - y_span * 0.18), float(ys_all.max() + y_span * 0.28)

        taken = [(x, y, 1.5) for x, y in pts] + [(px_, py_, 1.8), (bx_, by_, 1.8),
                                                (px_, py_ + y_span * 0.09, 6.2), (bx_, by_ - y_span * 0.09, 4.8)]

        def gap(box_a, box_b):
            return max(abs(box_a[0] - box_b[0]) - (box_a[2] + box_b[2]), abs(box_a[1] - box_b[1]) - y_span * 0.09)

        pos = []
        for (x, y), nm in zip(pts, rr["short_name"]):
            hw = 0.44 * len(nm)
            dy = y_span * 0.09
            candidates = {"top center": (x, y + dy, hw), "bottom center": (x, y - dy, hw)}
            if x + 2 * hw + 3.0 < x_max:
                candidates["middle right"] = (x + hw + 1.5, y, hw)
            if x - 2 * hw - 3.0 > x_min:
                candidates["middle left"] = (x - hw - 1.5, y, hw)
            others = [q for q in taken if (q[0], q[1]) != (x, y)]
            best_pos = max(candidates, key=lambda k: min(gap(candidates[k], q) for q in others))
            pos.append(best_pos)
            taken.append(candidates[best_pos])
        rr["pos"] = pos

        fig = go.Figure()
        for grp, color in (("Korea", ui.KOREA), ("USA", ui.USA)):
            d = rr[rr["group"] == grp]
            fig.add_trace(go.Scatter(x=d["volatility"] * 100, y=d["annual return"] * 100, mode="markers+text",
                                     text=d["short_name"], customdata=d["name"], textposition=list(d["pos"]), name=grp,
                                     marker=dict(size=12, color=color, line=dict(color="#fff", width=2)),
                                     textfont=dict(size=11),
                                     hovertemplate="%{customdata}<br>volatility %{x:.1f}%<br>return %{y:.1f}%<extra></extra>"))
        for nm, k, color, symb in (("Your portfolio", kp, ui.BLUE, "diamond"), (bench_name, kb, ui.GREY, "square")):
            fig.add_trace(go.Scatter(x=[k["Volatility"] * 100], y=[k["Annual return"] * 100], mode="markers+text",
                                     text=[f"<b>{nm}</b>"],
                                     textposition="top center" if nm == "Your portfolio" else "bottom center",
                                     name=nm,
                                     marker=dict(size=16, color=color, symbol=symb, line=dict(color="#fff", width=2)),
                                     textfont=dict(size=11),
                                     hovertemplate=nm + "<br>volatility %{x:.1f}%<br>return %{y:.1f}%<extra></extra>"))
        fig.update_xaxes(title="Annual volatility (%)", range=[x_min, x_max])
        fig.update_yaxes(title="Annual return (%)", range=[y_min, y_max])
        show_chart(ui.style(fig, 440, margin=dict(r=24)))
        n_calmer = int((rr["volatility"] > kp["Volatility"]).sum())
        takeaway(f"the portfolio swings less than {n_calmer} of {len(rr)} stocks, yet grows {kp['Annual return']:.0%} a year.")
    with b:
        section("Worst falls (drawdown)", "How far below its previous high the value was on each day")
        dd_p, dd_b = A.drawdown_series(g_port) * 100, A.drawdown_series(g_bench) * 100
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=dd_p.index, y=dd_p, fill="tozeroy", name="Your portfolio",
                                 line=dict(color=conv["down"], width=1.6), fillcolor=conv["down"] + "2b",
                                 hovertemplate="%{y:.1f}%"))
        fig.add_trace(go.Scatter(x=dd_b.index, y=dd_b, name=bench_name, line=dict(color=ui.GREY, width=1.4),
                                 hovertemplate="%{y:.1f}%"))
        fig.add_annotation(x=ep["trough"], y=ep["depth"] * 100, text=f"<b>worst: {ep['depth']:.0%}</b>",
                           showarrow=True, arrowhead=2, ay=28, font=dict(color=conv["down_text"], size=12))
        fig.update_layout(hovermode="x unified")
        fig.update_yaxes(title="Drawdown (%)", range=[min(dd_p.min(), dd_b.min()) * 1.18, 3])
        show_chart(ui.style(fig, 440))
        takeaway(f"worst fall {ep['depth']:.0%} ({ep['peak']:%b %Y} to {ep['trough']:%b %Y}), vs "
                 f"{kb['Max drawdown']:.0%} for the {bench_name}; "
                 + (f"back to the old high by {ep['recovery']:%b %Y}." if ep["recovery"] is not None else "not yet recovered."))

    section("Risk over time", "60-day rolling volatility (annualised). Spikes mark stressful markets.")
    roll = pd.DataFrame({"Your portfolio": A.rolling_vol(port), bench_name: A.rolling_vol(bench_r)}).dropna() * 100
    if len(roll):
        fig = px.line(roll, color_discrete_map={"Your portfolio": ui.BLUE, bench_name: ui.GREY})
        fig.update_traces(hovertemplate="%{y:.1f}%")
        fig.update_layout(hovermode="x unified", xaxis_title=None, yaxis_title="Volatility (% per year)")
        show_chart(ui.style(fig, 360))
        takeaway(f"your portfolio's risk peaked at {roll['Your portfolio'].max():.0f}% around "
                 f"{roll['Your portfolio'].idxmax():%d %b %Y}.")


# ---------------------------------------------------------------------------
# View 4: Diversify (lazy-rendered)
# ---------------------------------------------------------------------------
elif active_tab == "Diversify":
    corr = rs.corr()
    off = corr.where(~np.eye(len(picks), dtype=bool)).stack()

    def avg_corr(x, y):
        if not x or not y:
            return np.nan
        c = corr.loc[x, y]
        if x == y:
            c = c.where(~np.eye(len(x), dtype=bool))
        return c.stack().mean()

    fmt_c = lambda v: f"{v:.2f}" if pd.notna(v) else "–"
    st.markdown('<div class="kpi-grid-4">' + "".join([
        ui.kpi_card("Average correlation", fmt_c(off.mean()), ui.pill("all pairs", "grey"), icon_name="hub",
                    accent=ui.BLUE, tooltip="1 = always move together, 0 = unrelated"),
        ui.kpi_card("Within Korea 🇰🇷", fmt_c(avg_corr(kr, kr) if len(kr) > 1 else np.nan), ui.pill("KR ↔ KR", "teal"),
                    accent=ui.KOREA, icon_name="link"),
        ui.kpi_card("Within USA 🇺🇸", fmt_c(avg_corr(us, us) if len(us) > 1 else np.nan), ui.pill("US ↔ US", "orange"),
                    accent=ui.USA, icon_name="link"),
        ui.kpi_card("Korea ↔ USA", fmt_c(avg_corr(kr, us) if kr and us else np.nan), ui.pill("cross-market", "purple"),
                    accent="#7e22ce", icon_name="link_off", tooltip="Lower = better protection from mixing the two markets"),
    ]) + "</div>", unsafe_allow_html=True)

    a, b = st.columns([1.95, 1], gap="medium")
    with a:
        section("Do they move together?", "Correlation of daily returns: 1 = always together, 0 = no link. Red = together, blue = apart")
        cm = corr.rename(index=compact_name, columns=compact_name)
        fig = px.imshow(cm, zmin=-1, zmax=1, text_auto=".2f", aspect="auto",
                        color_continuous_scale=[[0, ui.BLUE], [0.5, "#f3f4f6"], [1, "#dc3c3d"]])
        fig.update_traces(textfont=dict(size=11),
                          hovertemplate="%{y}<br>%{x}<br>correlation %{z:.2f}<extra></extra>")
        fig.update_xaxes(dtick=1, tickangle=-30, side="bottom")
        fig.update_yaxes(dtick=1)
        show_chart(ui.style(fig, 500, legend=False, margin=dict(l=16, r=16, t=24, b=36)))
        if len(off):
            hp = off.idxmax()
            takeaway(f"the closest pair is {A.name(hp[0])} and {A.name(hp[1])} ({off.max():.2f}): two Korean chip makers. Most Korea–US pairs sit near 0.")
    with b:
        section("Why mixing helps", "Single-stock risk vs portfolio risk")
        dv = pd.DataFrame({
            "what": ["Weighted avg<br>stock", "Your<br>portfolio", bench_name],
            "vol": [avg_vol * 100, kp["Volatility"] * 100, kb["Volatility"] * 100],
        })
        fig = px.bar(dv, x="what", y="vol", text="vol", color="what",
                     color_discrete_map={"Weighted avg<br>stock": ui.AMBER,
                                         "Your<br>portfolio": ui.BLUE, bench_name: ui.GREY})
        fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside", cliponaxis=False,
                          hovertemplate="%{x}: %{y:.1f}%<extra></extra>")
        fig.update_yaxes(title="Annual volatility (%)", range=[0, dv["vol"].max() * 1.24])
        fig.update_xaxes(title=None)
        show_chart(ui.style(fig, 500, legend=False, margin=dict(b=40)))
    takeaway(f"mixing these stocks cut yearly swings from {avg_vol:.0%} (weighted average stock) to {kp['Volatility']:.0%}. "
             "Korean and US stocks show low same-day correlation, partly because the markets are open at different hours.")


# ---------------------------------------------------------------------------
# View 5: Beta (lazy-rendered)
# ---------------------------------------------------------------------------
elif active_tab == "Beta":
    use_home = beta_mode.startswith("Home")
    bt = A.beta_table(r_local[picks + list(A.BENCHMARKS)], None if use_home else bench)
    bt["stock"] = bt.index.map(compact_name)
    bt = bt.sort_values("beta", ascending=False)

    # Control bar above the paired charts so both chart cards align at the top
    ctrl_l, ctrl_r = st.columns([2, 3], vertical_alignment="bottom")
    with ctrl_l:
        ex = st.selectbox("Inspect regression for stock", bt.index, format_func=label, key="beta_ex")
    ex_bench = A.home_benchmark(ex) if use_home else bench
    bval, alpha, r2 = A.beta(r_local[ex], r_local[ex_bench])
    with ctrl_r:
        st.caption(f"Mode: **{beta_mode}** · {A.name(ex)} vs **{A.name(ex_bench)}**: "
                   f"beta **{bval:.2f}**, R² **{r2:.2f}** (local currency returns).")

    a, b = st.columns(2, gap="medium")
    with a:
        section("Beta of each stock", "How much a stock moves when its market moves 1%. Orange > 1 (amplifies), blue ≤ 1 (dampens)")
        fig = px.bar(bt, x="stock", y="beta", text="beta",
                     color=np.where(bt["beta"] > 1, "Amplifies (> 1)", "Dampens (≤ 1)"),
                     hover_data={"benchmark": True, "R2": ":.2f"},
                     color_discrete_map={"Amplifies (> 1)": ui.USA, "Dampens (≤ 1)": ui.BLUE},
                     labels={"beta": "Beta", "stock": "", "color": ""})
        fig.update_traces(texttemplate="%{y:.2f}", textposition="outside", textangle=0,
                          textfont=dict(size=10), cliponaxis=False)
        fig.add_hline(y=1, line_dash="dash", line_color="#9ca3af", layer="below",
                      annotation_text="market = 1", annotation_position="top right",
                      annotation_font=dict(size=11, color=ui.INK_2))
        y_lo = min(-0.25, float(bt["beta"].min()) - 0.35)
        y_hi = max(1.35, float(bt["beta"].max()) * 1.24)
        fig.update_yaxes(range=[y_lo, y_hi], title="Beta")
        fig.update_xaxes(tickangle=-30)
        show_chart(ui.style(fig, 450, margin=dict(r=28, b=36)))
        takeaway(f"{A.name(bt.index[0])} is the most market-sensitive (beta {bt['beta'].iloc[0]:.2f}); "
                 f"{A.name(bt.index[-1])} the calmest ({bt['beta'].iloc[-1]:.2f}).")
    with b:
        section(f"{A.name(ex)} vs {A.name(ex_bench)}", f"beta = {bval:.2f}, R² = {r2:.2f} (each dot = one day)")
        sc_ = pd.DataFrame({"x": r_local[ex_bench] * 100, "y": r_local[ex] * 100})
        x_lo, x_hi = float(sc_["x"].min()), float(sc_["x"].max())
        y_lo_s, y_hi_s = float(sc_["y"].min()), float(sc_["y"].max())
        x_pad = max(1.2, (x_hi - x_lo) * 0.14)
        y_pad = max(1.5, (y_hi_s - y_lo_s) * 0.10)
        xs = np.linspace(x_lo, x_hi, 60)

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=sc_["x"], y=sc_["y"], mode="markers", name="Daily returns", opacity=0.35,
                                 marker=dict(color=ui.MARKET_COLOR[MARKET[ex]], size=6),
                                 hovertemplate="index %{x:.2f}%<br>stock %{y:.2f}%<extra></extra>"))
        fig.add_trace(go.Scatter(x=xs, y=alpha * 100 + bval * xs, name="Regression",
                                 line=dict(color=ui.BLUE_DARK, width=3)))
        fig.add_trace(go.Scatter(x=xs, y=xs, name="Beta = 1", line=dict(color=ui.GREY, dash="dash")))
        fig.update_xaxes(title=f"{A.name(ex_bench)} daily return (%)", range=[x_lo - x_pad, x_hi + x_pad])
        fig.update_yaxes(title=f"{A.name(ex)} daily return (%)", range=[y_lo_s - y_pad, y_hi_s + y_pad])
        show_chart(ui.style(fig, 450, margin=dict(l=20, r=32, b=36)))

    st.info(f"**What beta means:** {A.name(ex)} has a beta of **{bval:.2f}**. When the {A.name(ex_bench)} moved 1%, "
            f"this stock tended to move about **{bval:.1f}%** in the same direction. Above 1 means the stock amplifies "
            "market swings, below 1 means it dampens them. Beta is the slope of a linear regression of daily returns, "
            "measured in local currency so currency moves don't blur it.", icon=":material/school:")

    cross_kr = (not use_home) and any(t.endswith(".KS") for t in picks) and bench == "^GSPC"
    cross_us = (not use_home) and any(not t.endswith(".KS") for t in picks) and bench == "^KS11"
    if cross_kr or cross_us:
        pair_txt = "Korean stocks against the S&P 500" if cross_kr else "US stocks against the KOSPI"
        st.warning(f"Comparing {pair_txt} on the same calendar date produces artificially low betas because Seoul closes "
                   "before New York opens—not because those stocks are low risk. Turn on **Fair beta (home index)** for a fair comparison.")


# ---------------------------------------------------------------------------
# View 6: Key numbers & FAQ, computed by Python rules for the current mix (no AI)
# ---------------------------------------------------------------------------
elif active_tab == "FAQ":
    section("Key numbers", f"Recalculated for your {len(picks)} stocks, {rule.lower()}, "
                           f"{start_d:%b %Y} to {end_d:%b %Y}, in {cur_label}")
    nums = A.key_numbers(port, bench_r, rs, weights, invested=invested, sym=sym)
    for row in range(0, len(nums), 3):
        cols = st.columns(3)
        for col, (lab, val, note) in zip(cols, nums[row:row + 3]):
            with col.container(border=True):
                st.metric(lab, val)
                st.caption(note)

    section("Frequently asked questions", "Answers written automatically from the numbers above, "
                                          "so they change when you change the portfolio")
    for i, (q, a) in enumerate(A.faq(port, bench_r, bench_name, rs, weights, invested=invested, sym=sym)):
        with st.expander(q, expanded=(i == 0)):
            st.write(a)
    st.caption("Rule-based answers from historical data (Python if/else templates, no AI). Not investment advice.")


# ---------------------------------------------------------------------------
# View 7: Investment calculator (monthly top-ups on real history + a simple projection)
# ---------------------------------------------------------------------------
elif active_tab == "Calc":
    step = {"$": (1_000, 100), "₩": (1_000_000, 100_000)}.get(sym, (100, 10))
    c1, c2 = st.columns(2)
    start_amt = c1.number_input(f"Starting amount ({cur_label})", min_value=0, value=step[0], step=step[1], key="calc_start")
    month_amt = c2.number_input(f"Added every month ({cur_label})", min_value=0, value=step[1], step=step[1], key="calc_month")
    if start_amt == 0 and month_amt == 0:
        st.info("Enter a starting amount or a monthly amount to see the result.")
        st.stop()

    # Part 1: what this plan really did with our stocks
    section("Looking back: what this plan really earned",
            f"Real prices of your {len(picks)}-stock portfolio, {start_d:%d %b %Y} to {end_d:%d %b %Y}")
    plan, plan_b = A.monthly_plan(port, start_amt, month_amt), A.monthly_plan(bench_r, start_amt, month_amt)
    put_in, now_v, now_b = plan["put_in"].iloc[-1], plan["value"].iloc[-1], plan_b["value"].iloc[-1]
    gain = now_v - put_in
    n_top = int(round((put_in - start_amt) / month_amt)) if month_amt else 0
    M = lambda x: ("−" if x < 0 else "") + ui.money(abs(x), sym, compact=False)
    takeaway(f"You put in <b>{M(put_in)}</b> in total ({M(start_amt)} on {plan.index[0]:%d %b %Y}"
             + (f" + {M(month_amt)} a month for {n_top} months" if n_top else "") + "). "
             f"Today it is worth <b>{M(now_v)}</b>, so you {'gained' if gain >= 0 else 'lost'} "
             f"<b>{M(abs(gain))}</b> ({gain / put_in:+.0%}). The same plan in the {bench_name} would be worth {M(now_b)}.")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total money put in", M(put_in))
    k2.metric("Worth today", M(now_v))
    k3.metric("Gain", M(gain), f"{gain / put_in:+.0%}")
    k4.metric(f"Same plan in {bench_name}", M(now_b), f"{now_b / put_in - 1:+.0%}")

    yr = A.plan_by_year(plan, plan_b)
    labels = [str(y) if y != plan.index[-1].year else f"{y} (to {plan.index[-1]:%b})" for y in yr.index]
    st.markdown("**At the end of each year**")
    fig = go.Figure()
    fig.add_bar(x=labels, y=yr["put_in"], name="Money put in so far", marker_color="#cbd5e1",
                text=[M(v) for v in yr["put_in"]], textposition="outside")
    fig.add_bar(x=labels, y=yr["value"], name="Your portfolio worth", marker_color=ui.BLUE,
                text=[M(v) for v in yr["value"]], textposition="outside")
    fig.add_bar(x=labels, y=yr["bench_value"], name=f"{bench_name} worth", marker_color="#94a3b8",
                text=[M(v) for v in yr["bench_value"]], textposition="outside")
    fig.update_layout(barmode="group", height=380, margin=dict(l=10, r=10, t=40, b=10), uniformtext_minsize=8,
                      legend=dict(orientation="h", y=1.14), yaxis=dict(tickprefix=sym, tickformat=",.0f"),
                      xaxis=dict(type="category"),
                      )
    st.plotly_chart(fig, width="stretch", config=ui.PLOTLY_CONFIG)
    st.dataframe(pd.DataFrame({"Year": labels, "Put in so far": [M(v) for v in yr["put_in"]],
                               "Worth": [M(v) for v in yr["value"]], "Gain": [M(v) for v in yr["gain"]],
                               f"{bench_name} worth": [M(v) for v in yr["bench_value"]]}),
                 hide_index=True, width="stretch")

    # Part 2: a simple look ahead at a fixed yearly rate
    section("Looking ahead: if you keep going",
            "Maths only: the same growth every year, with no crashes, fees or taxes")
    r_port, r_bench = A.annual_return(port), A.annual_return(bench_r)
    c3, c4 = st.columns(2)
    years = c3.slider("Years ahead", 1, 30, 10, key="calc_years")
    choice = c4.segmented_control("Yearly growth rate", [f"{bench_name} history", "Our portfolio history", "My own"],
                                  default=f"{bench_name} history", key="calc_rate")
    if choice == "Our portfolio history":
        rate = r_port
    elif choice == "My own":
        rate = st.slider("My yearly rate (%)", -10.0, 30.0, 7.0, 0.5, key="calc_own") / 100
    else:
        rate = r_bench
    proj = A.projection(start_amt, month_amt, years, rate)
    p_in, p_end = proj["put_in"].iloc[-1], proj["value"].iloc[-1]
    takeaway(f"Start with {M(start_amt)}, add {M(month_amt)} a month for {years} years at {rate:.1%} a year: "
             f"you put in <b>{M(p_in)}</b> and end with about <b>{M(p_end)}</b>, "
             f"so <b>{M(p_end - p_in)}</b> comes from growth.")
    k5, k6, k7 = st.columns(3)
    k5.metric(f"Money put in over {years} years", M(p_in))
    k6.metric("Projected value", M(p_end))
    k7.metric("From growth", M(p_end - p_in), f"at {rate:.1%} a year")
    every = 1 if years <= 12 else (2 if years <= 20 else 5)
    pts = proj.iloc[::12 * every]
    if pts.index[-1] != proj.index[-1]:
        pts = pd.concat([pts, proj.iloc[[-1]]])
    xl = [f"Year {m // 12}" for m in pts.index]
    st.markdown("**Grey = your own money, blue = what growth added** (label on top = total)")
    fig2 = go.Figure()
    fig2.add_bar(x=xl, y=pts["put_in"], name="Money put in", marker_color="#cbd5e1")
    fig2.add_bar(x=xl, y=pts["value"] - pts["put_in"], name="Growth on top", marker_color=ui.BLUE,
                 text=[M(v) for v in pts["value"]], textposition="outside")
    fig2.update_layout(barmode="stack", height=360, margin=dict(l=10, r=10, t=30, b=10),
                       legend=dict(orientation="h", y=1.12), yaxis=dict(tickprefix=sym, tickformat=",.0f"),
                       xaxis=dict(type="category"))
    st.plotly_chart(fig2, width="stretch", config=ui.PLOTLY_CONFIG)
    if choice == "Our portfolio history" and rate > r_bench:
        st.warning(f"{rate:.1%} a year came from an unusual AI and chip boom. Repeating it for {years} years is unlikely; "
                   f"the {bench_name}'s {r_bench:.1%} is a safer guess.")
    st.caption("Looking back uses real prices. Looking ahead is only a calculation, not a forecast and not investment advice.")


# ---------------------------------------------------------------------------
# View 8: Data & glossary (lazy-rendered)
# ---------------------------------------------------------------------------
elif active_tab == "Data":
    section("Download the numbers", "Latest 10 trading days previewed below. Download the full filtered series as CSV.")
    st.download_button(":material/download: Download portfolio data (CSV)", out.to_csv().encode("utf-8"),
                       file_name=f"panthers_portfolio_{currency}.csv", mime="text/csv", type="primary")

    preview = out.tail(10).reset_index()
    val_col = f"portfolio_value_of_{invested}"
    ret_cols = [c for c in preview.columns if c.endswith("_return")]
    for c in ret_cols:
        preview[c] = preview[c] * 100
    col_cfg = {
        "date": st.column_config.DateColumn("Date", format="YYYY-MM-DD"),
        "portfolio_return": st.column_config.NumberColumn("Portfolio", format="%+.2f%%"),
        "benchmark_return": st.column_config.NumberColumn(bench_name, format="%+.2f%%"),
        val_col: st.column_config.NumberColumn(
            f"Portfolio value ({sym or 'index'})",
            format=f"{sym}%,.0f" if sym else "%.1f",
        ),
    }
    for t in picks:
        col_cfg[f"{t}_return"] = st.column_config.NumberColumn(A.name(t), format="%+.2f%%")
    st.dataframe(preview, hide_index=True, width="stretch", column_config=col_cfg)

    section("Glossary", "What every measure on this dashboard means, in plain English")
    st.markdown(ui.glossary_cards([
        ("Total return", "How much the investment grew from the first day to the last day of the chosen period.", "Higher"),
        ("Annual return (CAGR)", "The steady compounded yearly growth rate that gives the exact same ending result.", "Higher"),
        ("Volatility", "How much the value typically swings in a year (daily standard deviation × √252).", "Lower"),
        ("Sharpe ratio", f"(Annual return − {A.RISK_FREE:.0%} risk-free) ÷ volatility. Reward per unit of total risk.", "Higher (> 1 good)"),
        ("Sortino ratio", "Like Sharpe, but only downside swings below 0% count as risk (textbook downside deviation).", "Higher"),
        ("Max drawdown", "The worst peak-to-trough fall before a new high is reached—the 'how bad could it feel' metric.", "Closer to 0"),
        ("Calmar ratio", "Annual return divided by the size of the worst drawdown.", "Higher"),
        ("VaR 95% (1 day)", "Historical 1-day Value at Risk: on 95% of trading days, the daily loss was smaller than this.", "Closer to 0"),
        ("Beta", "How strongly a stock reacts to its market index (1.0 = moves in step with the market; local currency).", "Client-dependent"),
        ("Correlation", "From −1 to +1: whether two stocks move together (+1), independently (0), or opposite (−1).", "Lower = safer mix"),
    ]), unsafe_allow_html=True)

    with st.expander(":material/cleaning_services: Data cleaning log"):
        st.dataframe(clean_log, hide_index=True, width="stretch", column_config={
            "step": st.column_config.TextColumn("Cleaning step", width="medium"),
            "reason": st.column_config.TextColumn("Why", width="large"),
            "rows before": st.column_config.NumberColumn("Before", format="%d", width="small"),
            "rows after": st.column_config.NumberColumn("After", format="%d", width="small"),
        })
        st.caption("Flagged daily moves > 25% (kept after verification):")
        if len(outliers):
            out_disp = outliers.copy()
            out_disp["daily return"] = out_disp["daily return"] * 100
            out_disp["home index move"] = out_disp["home index move"] * 100
            out_disp["stock"] = out_disp["ticker"].map(A.name)
            st.dataframe(
                out_disp[["date", "stock", "ticker", "daily return", "home index move", "decision"]],
                hide_index=True, width="stretch",
                column_config={
                    "date": st.column_config.DateColumn("Date", format="YYYY-MM-DD", width="small"),
                    "stock": st.column_config.TextColumn("Stock", width="small"),
                    "ticker": st.column_config.TextColumn("Ticker", width="small"),
                    "daily return": st.column_config.NumberColumn("Return", format="%+.1f%%", width="small"),
                    "home index move": st.column_config.NumberColumn("Index", format="%+.1f%%", width="small"),
                    "decision": st.column_config.TextColumn("Decision", width="large"),
                },
            )
        else:
            st.caption("No daily moves exceeded 25%.")
    st.caption("Data: Yahoo Finance via yfinance (adjusted close; USD/KRW from ticker KRW=X). "
               "Educational analysis of historical data, not investment advice.")


# ---------------------------------------------------------------------------
# Optional AI feature: plain-language risk summary written by Claude.
# Only shown when ANTHROPIC_API_KEY is set (env var or Streamlit secrets).
# ---------------------------------------------------------------------------
def api_key():
    try:
        return os.environ.get("ANTHROPIC_API_KEY") or st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:                                  # no secrets file -> no key
        return None


def ai_summary(facts):
    import anthropic                                  # imported here so the app runs without the package
    client = anthropic.Anthropic(api_key=api_key())
    response = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        output_config={"effort": "low"},              # short, simple task
        betas=["server-side-fallback-2026-07-01"],    # if the model declines, the API retries on a fallback model
        fallbacks="default",
        system=("You are a junior analyst at an investment advisory firm. Explain portfolio risk to a client "
                "in plain English, in 4-6 short sentences. Use only the numbers given. End by saying this is "
                "educational analysis, not investment advice."),
        messages=[{"role": "user", "content": facts}],
    )
    if response.stop_reason == "refusal":
        return "The AI model declined to write a summary for this request."
    return "".join(block.text for block in response.content if block.type == "text")


if api_key():
    st.divider()
    section(f"{ui.icon('smart_toy')} AI risk summary")
    if st.button("Write a plain-language summary of this portfolio", icon=":material/auto_awesome:"):
        bt_ai = A.beta_table(r_local[picks + list(A.BENCHMARKS)], None if fair_beta else bench).sort_values("beta", ascending=False)
        facts = (f"Currency: {cur_label}. Stocks and weights: {', '.join(f'{A.name(t)} {w:.1%}' for t, w in weights.items())}. "
                 f"Period {start_d} to {end_d}. "
                 f"{ui.money(invested, sym, False)} became {ui.money(end_value, sym, False)} "
                 f"(benchmark {bench_name}: {ui.money(bench_value, sym, False)}). "
                 f"Annual return {kp['Annual return']:.1%} vs {kb['Annual return']:.1%}; "
                 f"volatility {kp['Volatility']:.1%} vs {kb['Volatility']:.1%}; "
                 f"Sharpe {kp['Sharpe']:.2f} vs {kb['Sharpe']:.2f}; max drawdown {kp['Max drawdown']:.1%}. "
                 f"Highest beta: {A.name(bt_ai.index[0])} ({bt_ai['beta'].iloc[0]:.2f}); "
                 f"lowest: {A.name(bt_ai.index[-1])} ({bt_ai['beta'].iloc[-1]:.2f}).")
        with st.spinner("Asking Claude..."):
            try:
                st.write(ai_summary(facts))
            except Exception as e:                     # network or key problems should not crash the app
                st.error(f"AI summary unavailable: {e}")
        st.caption("Generated by an AI model from the numbers above. Check it before relying on it.")
