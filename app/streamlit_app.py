"""
Panthers Portfolio Dashboard (Team 6, Python Panthers)
"Korea vs US tech since COVID: what would a 5-year portfolio have done?"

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

st.set_page_config(page_title="Panthers Portfolio Dashboard", page_icon="📈", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)
st.html(ui.DOCK_JS, unsafe_allow_javascript=True)       # bottom tab dock: auto-hide on scroll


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
    return A.convert_prices(prices, fx, currency)


prices, clean_log, outliers, fx = load_data()
ALL_STOCKS = [t for t in A.STOCKS if t in prices.columns]
MARKET = {t: A.STOCKS[t][2] for t in ALL_STOCKS}
SECTOR = {t: A.STOCKS[t][1] for t in ALL_STOCKS}


def label(t):
    """'🇰🇷 Samsung Electronics (005930.KS)' style label for menus."""
    flag = ui.MARKET_FLAG.get(MARKET.get(t), "")
    return f"{flag} {A.name(t)} ({t})".strip()


def short(t):
    """'🇰🇷 Samsung Electronics' style label for chart axes (no ticker, saves space)."""
    return f"{ui.MARKET_FLAG.get(MARKET.get(t), '')} {A.name(t)}".strip()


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
# Sidebar: the user's controls, grouped into app-style cards
# ---------------------------------------------------------------------------
def group(icon_name, title, color=None):
    """Section title in the sidebar: line icon + name, like a navigation group."""
    st.markdown(f'<div class="sb-sec"><span class="l">{ui.icon(icon_name)}{title}</span>'
                f'{ui.icon("expand_more")}</div>', unsafe_allow_html=True)


with st.sidebar:
    st.markdown(ui.SIDEBAR_BRAND, unsafe_allow_html=True)

    # --- Card 1: what's in the portfolio
    with st.container():
        group("pie_chart", "Portfolio", ui.BLUE)
        st.pills("Quick pick", list(PRESETS), key="preset", selection_mode="single", on_change=apply_preset,
                 help="Fills the stock list in one tap. You can still edit it below.")
        if "picks" not in st.session_state:
            st.session_state.picks = ALL_STOCKS
        picks = st.multiselect("Stocks", ALL_STOCKS, key="picks", format_func=label,
                               placeholder="Add a stock...",
                               help="Pick at least 2 stocks. 🇰🇷 = Korea (.KS), 🇺🇸 = United States.")

    # --- Card 2: benchmark and period
    with st.container():
        group("calendar_month", "Compare & period", ui.KOREA)
        bench = st.segmented_control("Benchmark", list(A.BENCHMARKS), key="bench", default="^GSPC",
                                     format_func=lambda t: {"^GSPC": "🇺🇸 S&P 500", "^KS11": "🇰🇷 KOSPI"}[t],
                                     help="The market index the portfolio is compared with.") or "^GSPC"
        first, last = prices.index[0].date(), prices.index[-1].date()
        period = st.segmented_control("Period", ["1Y", "2Y", "3Y", "5Y", "Custom"], default="5Y", key="period")
        if period == "Custom":
            dates = st.slider("Date range", key="dates", min_value=first, max_value=last, value=(first, last),
                              format="YYYY-MM-DD")
        else:
            years = int((period or "5Y")[0])
            start = max(first, (pd.Timestamp(last) - pd.DateOffset(years=years)).date())
            dates = (start, last)

    # --- Card 3: how the money is split
    with st.container():
        group("balance", "Strategy", ui.AMBER)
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
            st.caption("Drag the sliders. Weights are rescaled to add up to 100%.")
            for t in picks:
                custom[t] = st.slider(label(t), 0, 100, 50, step=5, key=f"w_{t}")

    # --- Card 4: how numbers are shown
    with st.container():
        group("palette", "Display", ui.USA)
        currency = st.segmented_control(
            "Currency", list(ui.CURRENCY), key="currency", default="USD",
            format_func=lambda c: {"USD": "$ USD", "KRW": "₩ KRW", "Local": "Local"}[c],
            help="USD: Korean stocks are converted with the daily USD/KRW rate, so you see what a "
                 "dollar investor really earned (stock move + currency move). Local: each stock in its own "
                 "currency, as in our report.") or "USD"
        conv_name = st.segmented_control(
            "Gain / loss colours", list(ui.CONVENTIONS), key="conv", default=list(ui.CONVENTIONS)[0],
            format_func=lambda c: {"Global (green = up)": "🟢 Global", "Korean (red = up)": "🔴 Korean"}[c],
            help="Global markets show gains in green. Korean markets show gains in red and losses in blue.") \
            or list(ui.CONVENTIONS)[0]
        fair_beta = st.toggle("Fair beta (home index)", value=True, key="fair_beta",
                              help="On: Korean stocks vs KOSPI, US stocks vs S&P 500. The two markets trade at "
                                   "different hours, so this is the fair comparison. Off: every stock vs the "
                                   "selected benchmark.")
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
    st.markdown(ui.hero("Panthers Portfolio Dashboard", "Korea vs US tech since COVID", []), unsafe_allow_html=True)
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
share = contrib[top_c] / contrib[contrib > 0].sum() if (contrib > 0).any() else np.nan
avg_vol = (card["volatility"] * weights).sum()
ep = A.drawdown_episode(g_port)

headline = (f"<b>{'Beat' if total_p >= total_b else 'Trailed'} the {bench_name}:</b> "
            f"{ui.money(invested, sym)} grew to <b>{ui.money(end_value, sym)}</b> vs {ui.money(bench_value, sym)} "
            f"for the index ({ui.colored(total_p, conv, '{:+.0%}')} vs {ui.colored(total_b, conv, '{:+.0%}')}).")
ins = [
    headline,
    f"<b>Best stock:</b> {label(best)} {ui.colored(card.loc[best, 'total return'], conv, '{:+.0%}')} · "
    f"<b>Weakest:</b> {label(worst)} {ui.colored(card.loc[worst, 'total return'], conv, '{:+.0%}')}.",
    f"<b>Biggest driver:</b> {A.name(top_c)} produced about <b>{share:.0%}</b> of the portfolio's gains "
    f"with a {weights[top_c]:.0%} weight.",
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

# Export table (offered in the top bar and in the Data tab)
out = pd.DataFrame({"portfolio_return": port, "benchmark_return": bench_r,
                    f"portfolio_value_of_{invested}": invested * g_port}).join(rs.add_suffix("_return"))
out.index = out.index.date
out.index.name = "date"


# ---------------------------------------------------------------------------
# Top bar, page header, insight banner, stat cards
# ---------------------------------------------------------------------------
tb_left, tb_right = st.columns([5, 1.4], vertical_alignment="center")
with tb_left:
    st.markdown(ui.topbar(["Dashboard", "Korea vs US", "Overview"],
                          ["Qodiriy Aqlliev", "Diyorbek Davlatov", "Saidakhror Saidkamolov"]),
                unsafe_allow_html=True)
with tb_right:
    st.download_button("Export", out.to_csv().encode("utf-8"), file_name=f"panthers_portfolio_{currency}.csv",
                       mime="text/csv", type="primary", icon=":material/download:", width="stretch",
                       key="export_top")

st.markdown(ui.hero(
    "Your portfolio, five years on",
    "Korea vs US tech since COVID: how would this mix of stocks have performed? "
    "Change stocks, weights, dates and currency in the side menu; every number updates.",
    [f"{ui.icon('calendar_month')} {start_d:%d %b %Y} → {end_d:%d %b %Y}",
     f"{ui.icon('pie_chart')} {len(picks)} stocks · {rule}",
     f"{ui.icon('payments')} {cur_label}",
     f"{ui.icon('flag')} vs {bench_name}"]), unsafe_allow_html=True)

st.markdown(ui.banner("auto_awesome", headline, "All insights", "#key-insights"), unsafe_allow_html=True)


def vs(diff, good_if_higher=True, fmt="{:+.1f} pts", text=None):
    good = (diff >= 0) if good_if_higher else (diff <= 0)
    return ui.badge(text or fmt.format(diff), good, conv) + f'<br><span class="vs">vs {bench_name}</span>'


money_diff = end_value - bench_value
cards = [
    ui.kpi_card(f"{ui.money(invested, sym)} invested became", ui.money(end_value, sym),
                vs(money_diff, text=("+" if money_diff >= 0 else "−") + ui.money(abs(money_diff), sym)),
                icon_name="savings",
                tooltip=f"Exact: {ui.money(end_value, sym, compact=False)}. Benchmark: "
                        f"{ui.money(bench_value, sym, compact=False)}"),
    ui.kpi_card("Total return", ui.pct(total_p, sign=True), vs((total_p - total_b) * 100, fmt="{:+.0f} pts"),
                icon_name="trending_up", tooltip="Gain over the whole period"),
    ui.kpi_card("Annual return (CAGR)", ui.pct(kp["Annual return"]),
                vs((kp["Annual return"] - kb["Annual return"]) * 100), icon_name="show_chart",
                tooltip="Average yearly growth rate, compounded"),
    ui.kpi_card("Volatility", ui.pct(kp["Volatility"]),
                vs((kp["Volatility"] - kb["Volatility"]) * 100, good_if_higher=False),
                icon_name="waves", tooltip="How much the value swings in a year. Lower = calmer"),
    ui.kpi_card("Sharpe ratio", f"{kp['Sharpe']:.2f}", vs(kp["Sharpe"] - kb["Sharpe"], fmt="{:+.2f}"),
                icon_name="balance", tooltip="Return earned per unit of risk. Above 1 is good"),
    ui.kpi_card("Max drawdown", ui.pct(kp["Max drawdown"]),
                vs((kp["Max drawdown"] - kb["Max drawdown"]) * 100), icon_name="trending_down",
                tooltip="Worst fall from a peak to a low"),
]
st.markdown(f'<div class="kpi-grid">{"".join(cards)}</div>', unsafe_allow_html=True)
st.caption(f"{len(r)} trading days. Badges compare the portfolio with the {bench_name}: "
           f"{conv_name.split('(')[1].split(' =')[0]} means better (for volatility, lower is better). Hover a card for details.")

st.markdown('<div class="insights" id="key-insights"><h4>' + ui.icon("lightbulb") + ' Key insights</h4><ul>'
            + "".join(f"<li>{i}</li>" for i in ins[1:]) + "</ul></div>", unsafe_allow_html=True)


def section(title, sub=""):
    st.markdown(f'<div class="section">{title}</div>' + (f'<div class="section-sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def takeaway(text):
    st.markdown(f'<div class="takeaway">{ui.icon("lightbulb")} <b>Takeaway:</b> {text}</div>', unsafe_allow_html=True)


money_fmt = f"{sym}%{{y:,.0f}}"


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tabs = st.tabs([":material/space_dashboard: Overview", ":material/view_kanban: Stocks", ":material/shield: Risk",
                ":material/hub: Diversify", ":material/speed: Beta", ":material/table_view: Data"])

# --- Tab 1: Overview -------------------------------------------------------------
with tabs[0]:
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
    for g, name, color in ((g_port, "Your portfolio", ui.BLUE), (g_bench, bench_name, ui.GREY)):
        fig.add_annotation(x=g.index[-1], y=invested * g.iloc[-1], text=f"<b>{ui.money(invested * g.iloc[-1], sym)}</b>",
                           showarrow=False, xanchor="left", xshift=6, font=dict(color=color, size=13))
    fig.update_layout(hovermode="x unified", yaxis_title=f"Value ({cur_label})")
    ui.style(fig, 460)
    fig.update_layout(legend=dict(x=1, xanchor="right"), margin=dict(r=70))
    fig.update_xaxes(rangeselector=dict(x=0, y=1.02, yanchor="bottom", buttons=[dict(count=6, label="6M", step="month", stepmode="backward"),
                                                 dict(count=1, label="1Y", step="year", stepmode="backward"),
                                                 dict(step="all", label="All")]))
    st.plotly_chart(fig, width="stretch")
    takeaway(f"your portfolio ended at <b>{ui.money(end_value, sym)}</b>, "
             f"{'above' if end_value >= bench_value else 'below'} the {bench_name} at {ui.money(bench_value, sym)}.")

    left, right = st.columns([2, 3])
    with left:
        section("Where the money goes", "Portfolio weights, coloured by market")
        wdf = pd.DataFrame({"stock": [short(t) for t in weights.index], "weight": weights.values,
                            "market": [ui.MARKET_NAME[MARKET[t]] for t in weights.index]}).sort_values("weight")
        fig = px.bar(wdf, x="weight", y="stock", orientation="h", color="market", text="weight",
                     color_discrete_map={"Korea": ui.KOREA, "USA": ui.USA})
        fig.update_traces(texttemplate="%{x:.0%}", textposition="outside", hovertemplate="%{y}: %{x:.1%}")
        fig.update_xaxes(tickformat=".0%", title=None, range=[0, wdf["weight"].max() * 1.35])
        fig.update_yaxes(title=None)
        st.plotly_chart(ui.style(fig, 380), width="stretch")
    with right:
        section("🇰🇷 Korea vs 🇺🇸 USA", f"Equal-weight baskets of your chosen stocks, in {cur_label}")
        if kr and us:
            split = pd.DataFrame({"Korea basket": invested * A.growth_of(A.portfolio_returns(rs[kr], A.equal_weights(kr))),
                                  "US basket": invested * A.growth_of(A.portfolio_returns(rs[us], A.equal_weights(us)))})
            fig = px.line(split, color_discrete_map={"Korea basket": ui.KOREA, "US basket": ui.USA})
            fig.update_traces(line_width=2.5, hovertemplate=money_fmt)
            fig.update_layout(hovermode="x unified", yaxis_title=f"Value ({cur_label})", xaxis_title=None)
            st.plotly_chart(ui.style(fig, 380), width="stretch")
        else:
            st.plotly_chart(ui.empty_fig("Pick at least one Korean and one US stock to compare the markets."),
                            width="stretch")
    if kr and us and currency != "Local":
        moved = "Korean stocks also gained (or lost) from the won's move against the dollar" if currency == "USD" \
            else "US stocks also gained (or lost) from the dollar's move against the won"
        st.caption(f"Currency matters: in {currency}, {moved}. Switch the currency in the sidebar to see the difference.")

# --- Tab 2: Stocks --------------------------------------------------------------
with tabs[1]:
    section("Stock board", "Every stock as a card. Group them by market, sector or result, and sort inside each column.")
    c1, c2 = st.columns([1, 1])
    with c1:
        group_by = st.segmented_control("Group by", ["Market", "Sector", "vs benchmark"], default="Market",
                                        key="group_by", format_func=lambda o: {
                                            "Market": ":material/public: Market", "Sector": ":material/category: Sector",
                                            "vs benchmark": ":material/flag: vs benchmark"}[o]) or "Market"
    with c2:
        sort_by = st.segmented_control("Sort by", ["Total return", "Sharpe", "Volatility", "Max drawdown"],
                                       default="Total return", key="sort_by")
    sort_col = {"Total return": "total return", "Sharpe": "sharpe", "Volatility": "volatility",
                "Max drawdown": "max drawdown"}[sort_by or "Total return"]

    yr = A.yearly_returns(rs)
    days_in_year = rs.groupby(rs.index.year).size()

    def year_label(y):
        return f"{y}" + ("*" if days_in_year[y] < 200 else "")

    # Board columns: each group gets a column with a coloured header pill and a count
    if group_by == "Market":
        groups = [(ui.pill("🇰🇷 Korea", "teal"), [t for t in picks if MARKET[t] == "KR"]),
                  (ui.pill("🇺🇸 USA", "orange"), [t for t in picks if MARKET[t] == "US"])]
    elif group_by == "Sector":
        groups = [(ui.pill(sec, ui.SECTOR_TONE[sec], ic), [t for t in picks if SECTOR[t] == sec])
                  for sec, ic in (("Tech", "memory"), ("Finance", "account_balance"), ("Energy", "local_gas_station"))]
    else:
        beat = card["total return"] >= total_b
        groups = [(ui.pill(f"Beat the {bench_name}", "green", "check_circle"), [t for t in picks if beat[t]]),
                  (ui.pill(f"Lagged the {bench_name}", "red", "error"), [t for t in picks if not beat[t]])]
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
  <div class="sub">{row['sector']} · {ui.MARKET_NAME[mk]} · weight {weights[t]:.0%}</div>
  <div class="desc">{A.STOCK_INFO.get(t, '')}</div>
  <div class="facts">
    <span class="fact">{ui.icon('emoji_events')}Best {year_label(yb)}: {yr.loc[yb, t]:+.0%}</span>
    <span class="fact">{ui.icon('thunderstorm')}Worst {year_label(yw)}: {yr.loc[yw, t]:+.0%}</span>
    <span class="fact">{ui.icon('south')}Fall {e['depth']:.0%}, {rec}</span>
  </div>
  <div class="foot">
    <span title="Average yearly growth">{ui.icon('show_chart')}{row['annual return']:.1%}/yr</span>
    <span title="Volatility">{ui.icon('waves')}{row['volatility']:.0%}</span>
    <span title="Sharpe ratio">{ui.icon('balance')}{row['sharpe']:.2f}</span>
  </div>
</div>"""

    cols = st.columns(len(groups))
    for col, (head, ts) in zip(cols, groups):
        with col:
            st.markdown(f'<div class="col"><div class="col-head"><span>{head}<span class="count">{len(ts)}</span></span>'
                        f'</div>{"".join(stock_card(t) for t in ts)}</div>', unsafe_allow_html=True)
    st.caption("\\* partial year (fewer than 200 trading days in the selected period). "
               f"All figures in {cur_label}. Company descriptions are general background; all numbers are computed from the price data.")

    section("Scorecard", "Every common measure side by side. Click a column header to sort.")
    sc = pd.concat([A.scorecard(pd.DataFrame({"Your portfolio": port, bench_name: bench_r})), card.drop(
        columns=["name", "market", "sector"])])
    sc.index = ["⭐ Your portfolio", f"📊 {bench_name}"] + [label(t) for t in card.index]
    growth_cols = pd.concat([pd.DataFrame({"p": g_port, "b": g_bench}), A.growth_of(rs)], axis=1)
    step = max(1, len(growth_cols) // 60)
    sc["trend"] = [list(growth_cols.iloc[::step, i].round(3)) for i in range(growth_cols.shape[1])]
    sc = sc[["trend"] + [c for c in sc.columns if c != "trend"]]      # sparkline first
    sign_cols = ["total return", "annual return", "sharpe", "sortino", "calmar"]

    def sign_color(v):
        if not isinstance(v, (int, float)) or pd.isna(v):
            return ""
        return f"color: {conv['up_text'] if v >= 0 else conv['down_text']}; font-weight: 600"

    styled = (sc.style
              .format({c: "{:+.1%}" for c in ["total return", "annual return", "best day", "worst day"]}
                      | {c: "{:.1%}" for c in ["volatility", "max drawdown", "VaR 95% (1 day)", "positive months"]}
                      | {c: "{:.2f}" for c in ["sharpe", "sortino", "calmar"]})
              .map(sign_color, subset=sign_cols)
              .background_gradient(subset=["volatility"], cmap="Oranges", high=0.9)
              .background_gradient(subset=["max drawdown"], cmap="Oranges_r", low=0.9))
    st.dataframe(styled, width="stretch", height=38 * (len(sc) + 1), column_config={
        "trend": st.column_config.LineChartColumn("Growth", width="small"),
        "total return": st.column_config.Column("Total return", help="Gain over the whole period"),
        "annual return": st.column_config.Column("CAGR", help="Compound annual growth rate"),
        "volatility": st.column_config.Column("Volatility", help="Yearly swing. Darker = riskier"),
        "sharpe": st.column_config.Column("Sharpe", help="Return per unit of risk (risk-free 3%)"),
        "sortino": st.column_config.Column("Sortino", help="Like Sharpe, but only downside swings count as risk"),
        "max drawdown": st.column_config.Column("Max drawdown", help="Worst peak-to-low fall. Darker = deeper"),
        "calmar": st.column_config.Column("Calmar", help="Annual return / |max drawdown|"),
        "VaR 95% (1 day)": st.column_config.Column("VaR 95%", help="On 95% of days the loss was smaller than this"),
        "best day": st.column_config.Column("Best day"),
        "worst day": st.column_config.Column("Worst day"),
        "positive months": st.column_config.Column("Up months", help="Share of months with a gain"),
    })

    show = sorted(picks, key=lambda t: card.loc[t, sort_col], reverse=sort_col != "volatility")
    section("Returns by calendar year", "Which years made or lost money for each stock")
    yr_show = yr[show].rename(columns=A.name).T
    yr_show.columns = [year_label(y) for y in yr_show.columns]
    lim = float(np.nanmax(np.abs(yr_show.values))) if yr_show.size else 1
    fig = px.imshow(yr_show * 100, text_auto=".0f", aspect="auto", zmin=-lim * 100, zmax=lim * 100,
                    color_continuous_scale=ui.diverging(conv), labels=dict(color="Return %", x="", y=""))
    fig.update_traces(hovertemplate="%{y}, %{x}: %{z:+.1f}%<extra></extra>", texttemplate="%{z:+.0f}%")
    st.plotly_chart(ui.style(fig, 60 + 42 * len(show), legend=False), width="stretch")

    section("Growth of each stock", f"Value of {ui.money(invested, sym)} in each stock (blue dotted line = your portfolio)")
    ncol = 3
    nrow = int(np.ceil(len(show) / ncol))
    fig = make_subplots(rows=nrow, cols=ncol, subplot_titles=[
        f"{ui.MARKET_FLAG[MARKET[t]]} {A.name(t)}  {card.loc[t, 'total return']:+.0%}" for t in show],
        vertical_spacing=0.12 if nrow > 1 else 0.2, horizontal_spacing=0.06)
    for i, t in enumerate(show):
        rr_, cc_ = i // ncol + 1, i % ncol + 1
        fig.add_trace(go.Scatter(x=g_port.index, y=invested * g_port, line=dict(color=ui.BLUE, width=1.2, dash="dot"),
                                 name="Portfolio", showlegend=False, hovertemplate=money_fmt), rr_, cc_)
        fig.add_trace(go.Scatter(x=rs.index, y=invested * A.growth_of(rs[t]), name=A.name(t), showlegend=False,
                                 line=dict(color=ui.MARKET_COLOR[MARKET[t]], width=2.2), hovertemplate=money_fmt),
                      rr_, cc_)
    fig.update_annotations(font=dict(size=13, color=ui.INK))
    st.plotly_chart(ui.style(fig, 230 * nrow + 40, legend=False), width="stretch")

    section("Who drove the result?", "Approximate share of the portfolio's daily gains, by stock")
    cdf = pd.DataFrame({"stock": [label(t) for t in contrib.index], "contribution": contrib.values * 100})
    cdf = cdf.sort_values("contribution")
    fig = px.bar(cdf, x="contribution", y="stock", orientation="h", text="contribution",
                 color=np.where(cdf["contribution"] >= 0, "added", "subtracted"),
                 color_discrete_map={"added": conv["up"], "subtracted": conv["down"]})
    fig.update_traces(texttemplate="%{x:+.1f} pts", textposition="outside",
                      hovertemplate="%{y}: %{x:+.1f} percentage points<extra></extra>")
    fig.update_xaxes(title="Contribution (percentage points of summed daily returns)")
    fig.update_yaxes(title=None)
    st.plotly_chart(ui.style(fig, 60 + 36 * len(cdf), legend=False), width="stretch")
    takeaway(f"{A.name(top_c)} contributed the most. Weight × performance decides who drives a portfolio.")

    with st.expander(":material/ssid_chart: Moving averages for one stock (50- and 200-day)"):
        ma_t = st.selectbox("Stock", picks, format_func=label, key="ma")
        ma = A.moving_averages(window[ma_t])
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=ma.index, y=ma["price"], name="Price", line=dict(color=ui.MARKET_COLOR[MARKET[ma_t]], width=2)))
        fig.add_trace(go.Scatter(x=ma.index, y=ma["MA50"], name="50-day average", line=dict(color=ui.BLUE, width=1.5)))
        fig.add_trace(go.Scatter(x=ma.index, y=ma["MA200"], name="200-day average", line=dict(color=ui.INK, width=1.5, dash="dash")))
        fig.update_layout(hovermode="x unified", yaxis_title=f"Price ({cur_label})")
        st.plotly_chart(ui.style(fig, 400, f"{A.name(ma_t)}: price with 50- and 200-day moving averages"), width="stretch")
        st.caption("When the 50-day line is above the 200-day line, the medium-term trend is up.")

# --- Tab 3: Risk ----------------------------------------------------------------
with tabs[2]:
    a, b = st.columns(2)
    with a:
        section("Risk vs return", "Up and to the left is best: more return for less swing")
        rr = card[["name", "volatility", "annual return", "market"]].copy()
        rr["group"] = rr["market"].map(ui.MARKET_NAME)
        # pick, for each name, the label position (above/below/left/right) with the most free space
        # around it, given the dots and the labels already placed. Boxes are (centre x, centre y, half-width).
        pts = rr[["volatility", "annual return"]].values * 100
        px_, py_ = kp["Volatility"] * 100, kp["Annual return"] * 100
        bx_, by_ = kb["Volatility"] * 100, kb["Annual return"] * 100
        taken = [(x, y, 0.8) for x, y in pts] + [(px_, py_, 1), (bx_, by_, 1),
                                                (px_, py_ + 3, 5.5), (bx_, by_ - 3, 3.5)]

        def gap(a, b):
            """Free space between two boxes (negative = overlap)."""
            return max(abs(a[0] - b[0]) - (a[2] + b[2]), abs(a[1] - b[1]) - 2.5)

        pos = []
        for (x, y), nm in zip(pts, rr["name"]):
            hw = 0.42 * len(nm)                    # rough half-width of the text in axis units
            options = {"top center": (x, y + 3, hw), "bottom center": (x, y - 3, hw),
                       "middle right": (x + hw + 1.2, y, hw), "middle left": (x - hw - 1.2, y, hw)}
            others = [q for q in taken if (q[0], q[1]) != (x, y)]
            best_pos = max(options, key=lambda k: min(gap(options[k], q) for q in others))
            pos.append(best_pos)
            taken.append(options[best_pos])
        rr["pos"] = pos
        fig = go.Figure()
        for grp, color in (("Korea", ui.KOREA), ("USA", ui.USA)):
            d = rr[rr["group"] == grp]
            fig.add_trace(go.Scatter(x=d["volatility"] * 100, y=d["annual return"] * 100, mode="markers+text",
                                     text=d["name"], textposition=list(d["pos"]), name=grp,
                                     marker=dict(size=13, color=color, line=dict(color="#fff", width=2)),
                                     hovertemplate="%{text}<br>volatility %{x:.1f}%<br>return %{y:.1f}%<extra></extra>"))
        for nm, k, color, symb in (("Your portfolio", kp, ui.BLUE, "diamond"), (bench_name, kb, ui.GREY, "square")):
            fig.add_trace(go.Scatter(x=[k["Volatility"] * 100], y=[k["Annual return"] * 100], mode="markers+text",
                                     text=[f"<b>{nm}</b>"], textposition="top center" if nm == "Your portfolio" else "bottom center", name=nm,
                                     marker=dict(size=18, color=color, symbol=symb, line=dict(color="#fff", width=2)),
                                     hovertemplate=nm + "<br>volatility %{x:.1f}%<br>return %{y:.1f}%<extra></extra>"))
        xs_all = np.append(rr["volatility"].values, [kp["Volatility"], kb["Volatility"]]) * 100
        fig.update_xaxes(title="Annual volatility (%)", range=[xs_all.min() - 13, xs_all.max() + 10])
        fig.update_yaxes(title="Annual return (%)")
        st.plotly_chart(ui.style(fig, 450), width="stretch")
    with b:
        section("Drawdown", "How far below its previous high the investment was on each day")
        dd_p, dd_b = A.drawdown_series(g_port) * 100, A.drawdown_series(g_bench) * 100
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=dd_p.index, y=dd_p, fill="tozeroy", name="Your portfolio",
                                 line=dict(color=conv["down"], width=1.5), fillcolor=conv["down"] + "33",
                                 hovertemplate="%{y:.1f}%"))
        fig.add_trace(go.Scatter(x=dd_b.index, y=dd_b, name=bench_name, line=dict(color=ui.GREY, width=1.2),
                                 hovertemplate="%{y:.1f}%"))
        fig.add_annotation(x=ep["trough"], y=ep["depth"] * 100, text=f"worst: {ep['depth']:.0%}", showarrow=True,
                           arrowhead=2, ay=30, font=dict(color=conv["down_text"]))
        fig.update_layout(hovermode="x unified")
        fig.update_yaxes(title="Drawdown (%)")
        st.plotly_chart(ui.style(fig, 450), width="stretch")

    section("Risk over time", "60-day rolling volatility (annualised). Spikes mark stressful markets.")
    roll = pd.DataFrame({"Your portfolio": A.rolling_vol(port), bench_name: A.rolling_vol(bench_r)}).dropna() * 100
    if len(roll):
        fig = px.line(roll, color_discrete_map={"Your portfolio": ui.BLUE, bench_name: ui.GREY})
        fig.update_traces(hovertemplate="%{y:.1f}%")
        fig.update_layout(hovermode="x unified", xaxis_title=None, yaxis_title="Volatility (% per year)")
        st.plotly_chart(ui.style(fig, 360), width="stretch")
        takeaway(f"your portfolio's risk peaked at {roll['Your portfolio'].max():.0f}% around "
                 f"{roll['Your portfolio'].idxmax():%d %b %Y}.")

    section("Downside numbers", "Portfolio vs benchmark on the measures clients ask about most")
    ds = A.scorecard(pd.DataFrame({"Your portfolio": port, bench_name: bench_r}))
    P, B = ds.loc["Your portfolio"], ds.loc[bench_name]
    st.markdown('<div class="kpi-grid">' + "".join([
        ui.kpi_card("Worst single day", ui.pct(P["worst day"]), vs((P["worst day"] - B["worst day"]) * 100),
                    accent=ui.AMBER, icon_name="bolt", tooltip="Largest one-day loss"),
        ui.kpi_card("VaR 95% (1 day)", ui.pct(P["VaR 95% (1 day)"]),
                    vs((P["VaR 95% (1 day)"] - B["VaR 95% (1 day)"]) * 100), accent=ui.AMBER, icon_name="warning",
                    tooltip="On 95% of days the loss was smaller than this"),
        ui.kpi_card("Sortino ratio", f"{P['sortino']:.2f}", vs(P["sortino"] - B["sortino"], fmt="{:+.2f}"),
                    accent=ui.BLUE, icon_name="balance", tooltip="Return per unit of downside risk"),
        ui.kpi_card("Months with a gain", ui.pct(P["positive months"], 0),
                    vs((P["positive months"] - B["positive months"]) * 100, fmt="{:+.0f} pts"),
                    accent=ui.BLUE, icon_name="calendar_month", tooltip="Share of calendar months that ended up"),
    ]) + "</div>", unsafe_allow_html=True)

# --- Tab 4: Diversification ---------------------------------------------------------
with tabs[3]:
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
    st.markdown('<div class="kpi-grid">' + "".join([
        ui.kpi_card("Average correlation", fmt_c(off.mean()), ui.pill("all pairs", "grey"), icon_name="hub",
                    tooltip="1 = always move together, 0 = unrelated"),
        ui.kpi_card("Within Korea 🇰🇷", fmt_c(avg_corr(kr, kr) if len(kr) > 1 else np.nan), ui.pill("KR ↔ KR", "teal"),
                    icon_name="link"),
        ui.kpi_card("Within USA 🇺🇸", fmt_c(avg_corr(us, us) if len(us) > 1 else np.nan), ui.pill("US ↔ US", "orange"),
                    icon_name="link"),
        ui.kpi_card("Korea ↔ USA", fmt_c(avg_corr(kr, us) if kr and us else np.nan), ui.pill("cross-market", "purple"),
                    icon_name="link_off", tooltip="Lower = better protection from mixing the two markets"),
    ]) + "</div>", unsafe_allow_html=True)

    a, b = st.columns([3, 2])
    with a:
        section("Correlation of daily returns", "Red = move together (less protection), blue = move apart")
        cm = corr.rename(index=short, columns=short)
        fig = px.imshow(cm, zmin=-1, zmax=1, text_auto=".2f", aspect="auto",
                        color_continuous_scale=[[0, ui.BLUE], [0.5, "#f3f4f6"], [1, "#dc3c3d"]])
        fig.update_traces(hovertemplate="%{y}<br>%{x}<br>correlation %{z:.2f}<extra></extra>")
        st.plotly_chart(ui.style(fig, 520, legend=False), width="stretch")
    with b:
        section("The free lunch", "Risk of the stocks alone vs risk of the mix")
        dv = pd.DataFrame({"what": ["Average stock (weighted)", "Your portfolio", bench_name],
                           "vol": [avg_vol * 100, kp["Volatility"] * 100, kb["Volatility"] * 100]})
        fig = px.bar(dv, x="what", y="vol", text="vol", color="what",
                     color_discrete_map={"Average stock (weighted)": ui.AMBER, "Your portfolio": ui.BLUE, bench_name: ui.GREY})
        fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside", hovertemplate="%{x}: %{y:.1f}%<extra></extra>")
        fig.update_yaxes(title="Annual volatility (%)", range=[0, dv["vol"].max() * 1.2])
        fig.update_xaxes(title=None)
        st.plotly_chart(ui.style(fig, 520, legend=False), width="stretch")
    takeaway(f"mixing these stocks cut yearly swings from {avg_vol:.0%} (average stock) to {kp['Volatility']:.0%}. "
             "Korean and US stocks show low same-day correlation, partly because the markets are open at different hours.")

# --- Tab 5: Beta ---------------------------------------------------------------------
with tabs[4]:
    use_home = beta_mode.startswith("Home")
    bt = A.beta_table(r_local[picks + list(A.BENCHMARKS)], None if use_home else bench)
    bt["stock"] = bt.index.map(short)
    bt = bt.sort_values("beta", ascending=False)
    a, b = st.columns(2)
    with a:
        section("Beta of each stock", "Orange = amplifies market moves (beta > 1), blue = dampens them")
        fig = px.bar(bt, x="stock", y="beta", text="beta",
                     color=np.where(bt["beta"] > 1, "moves more than market", "moves less than market"),
                     hover_data={"benchmark": True, "R2": ":.2f"},
                     color_discrete_map={"moves more than market": ui.USA, "moves less than market": ui.BLUE},
                     labels={"beta": "Beta", "stock": "", "color": ""})
        fig.update_traces(texttemplate="%{y:.2f}", textposition="outside")
        fig.add_hline(y=1, line_dash="dash", line_color=ui.INK, annotation_text="market = 1")
        st.plotly_chart(ui.style(fig, 450), width="stretch")
    with b:
        ex = st.selectbox("Example stock for the regression", bt.index, format_func=label)
        ex_bench = A.home_benchmark(ex) if use_home else bench
        bval, alpha, r2 = A.beta(r_local[ex], r_local[ex_bench])
        section(f"{A.name(ex)} vs {A.name(ex_bench)}", f"beta = {bval:.2f}, R² = {r2:.2f} (each dot = one day)")
        sc_ = pd.DataFrame({"x": r_local[ex_bench] * 100, "y": r_local[ex] * 100})
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=sc_["x"], y=sc_["y"], mode="markers", name="daily returns", opacity=0.35,
                                 marker=dict(color=ui.MARKET_COLOR[MARKET[ex]], size=6),
                                 hovertemplate="index %{x:.2f}%<br>stock %{y:.2f}%<extra></extra>"))
        xs = np.linspace(sc_["x"].min(), sc_["x"].max(), 50)
        fig.add_trace(go.Scatter(x=xs, y=alpha * 100 + bval * xs, name="regression line", line=dict(color=ui.BLUE_DARK, width=3)))
        fig.add_trace(go.Scatter(x=xs, y=xs, name="beta = 1", line=dict(color=ui.GREY, dash="dash")))
        fig.update_xaxes(title=f"{A.name(ex_bench)} daily return (%)")
        fig.update_yaxes(title=f"{A.name(ex)} daily return (%)")
        st.plotly_chart(ui.style(fig, 400), width="stretch")
    st.info(f"**What beta means:** {A.name(ex)} has a beta of **{bval:.2f}**. When the {A.name(ex_bench)} moved 1%, "
            f"this stock tended to move about **{bval:.1f}%** in the same direction. Above 1 means the stock amplifies "
            "market swings, below 1 means it dampens them. Beta is the slope of a linear regression of daily returns, "
            "measured in local currency so currency moves don't blur it.", icon=":material/school:")
    if not use_home and any(t.endswith(".KS") for t in picks) and bench == "^GSPC":
        st.warning("Korean stocks against the S&P 500 on the same date show very low betas. That's because Seoul closes "
                   "before New York opens, not because they're safe. Switch to 'Home index' for a fair comparison.")

# --- Tab 6: Data & glossary -----------------------------------------------------------
with tabs[5]:
    section("Download the numbers")
    st.download_button(":material/download: Download portfolio data (CSV)", out.to_csv().encode("utf-8"),
                       file_name=f"panthers_portfolio_{currency}.csv", mime="text/csv", type="primary")
    st.dataframe(out.tail(10), width="stretch")

    section("Glossary", "What every measure on this dashboard means, in plain English")
    st.dataframe(pd.DataFrame([
        ("Total return", "How much the investment grew over the whole period.", "Higher"),
        ("Annual return (CAGR)", "The steady yearly growth rate that would give the same end result.", "Higher"),
        ("Volatility", "How much the value swings in a typical year (standard deviation × √252).", "Lower"),
        ("Sharpe ratio", f"(Annual return − {A.RISK_FREE:.0%} risk-free) ÷ volatility. Return per unit of risk.", "Higher, >1 is good"),
        ("Sortino ratio", "Like Sharpe, but only downward swings count as risk.", "Higher"),
        ("Max drawdown", "The worst fall from a peak to the following low.", "Closer to 0"),
        ("Calmar ratio", "Annual return ÷ size of the max drawdown.", "Higher"),
        ("VaR 95% (1 day)", "On 95% of days, the loss was smaller than this.", "Closer to 0"),
        ("Beta", "How strongly a stock moves with its market index (1 = same as the market).", "Depends on the client"),
        ("Correlation", "Do two stocks move together (+1), independently (0) or opposite (−1)?", "Lower = better diversification"),
    ], columns=["Measure", "Meaning", "Better when"]), hide_index=True, width="stretch")

    with st.expander(":material/cleaning_services: Data cleaning log"):
        st.dataframe(clean_log, width="stretch")
        st.caption("Flagged daily moves > 25% (kept, see reason):")
        st.dataframe(outliers, width="stretch")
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
        facts = (f"Currency: {cur_label}. Stocks and weights: {', '.join(f'{A.name(t)} {w:.0%}' for t, w in weights.items())}. "
                 f"Period {start_d} to {end_d}. "
                 f"{ui.money(invested, sym, False)} became {ui.money(end_value, sym, False)} "
                 f"(benchmark {bench_name}: {ui.money(bench_value, sym, False)}). "
                 f"Annual return {kp['Annual return']:.1%} vs {kb['Annual return']:.1%}; "
                 f"volatility {kp['Volatility']:.1%} vs {kb['Volatility']:.1%}; "
                 f"Sharpe {kp['Sharpe']:.2f} vs {kb['Sharpe']:.2f}; max drawdown {kp['Max drawdown']:.1%}. "
                 f"Highest beta: {A.name(bt.index[0])} ({bt['beta'].iloc[0]:.2f}); "
                 f"lowest: {A.name(bt.index[-1])} ({bt['beta'].iloc[-1]:.2f}).")
        with st.spinner("Asking Claude..."):
            try:
                st.write(ai_summary(facts))
            except Exception as e:                     # network or key problems should not crash the app
                st.error(f"AI summary unavailable: {e}")
        st.caption("Generated by an AI model from the numbers above. Check it before relying on it.")
