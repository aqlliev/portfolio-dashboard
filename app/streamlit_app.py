"""
Panthers Portfolio Dashboard (Team 6, Python Panthers)
"Korea vs US tech since COVID: what would a 5-year portfolio have done?"

Run from the project folder:   streamlit run app/streamlit_app.py
All maths comes from analysis.py, so the app and the notebook always agree.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so we can import analysis.py
import analysis as A

st.set_page_config(page_title="Panthers Portfolio Dashboard", page_icon="📈", layout="wide")


# ---------------------------------------------------------------------------
# Data (cached so it loads only once)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    raw = A.get_prices()                     # reads data/prices.csv (downloads if missing)
    prices, log, outliers = A.clean(raw)
    return prices, log, outliers


prices, clean_log, outliers = load_data()
ALL_STOCKS = [t for t in A.STOCKS if t in prices.columns]


def label(t):
    """'Samsung Electronics (005930.KS)' style label for menus."""
    return f"{A.name(t)} ({t})"


# ---------------------------------------------------------------------------
# Sidebar: the user's controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Build your portfolio")

    picks = st.multiselect("1. Stocks", ALL_STOCKS, key="picks", default=ALL_STOCKS, format_func=label,
                           help="Pick at least 2 stocks. KR = Korea (.KS), US = United States.")

    bench = st.selectbox("2. Benchmark", list(A.BENCHMARKS), key="bench", format_func=lambda t: A.BENCHMARKS[t],
                         help="The market index the portfolio is compared with.")

    first, last = prices.index[0].date(), prices.index[-1].date()
    dates = st.slider("3. Date range", key="dates", min_value=first, max_value=last, value=(first, last),
                      format="YYYY-MM")

    rule = st.radio("4. Weighting rule", key="rule", options=["Equal weight", "Inverse volatility", "Custom (sliders)"],
                    help="Inverse volatility gives calmer stocks more money.")

    custom = {}
    if rule == "Custom (sliders)":
        st.caption("Drag the sliders. Weights are rescaled to add up to 100%.")
        for t in picks:
            custom[t] = st.slider(A.name(t), 0, 100, 50, step=5, key=f"w_{t}")

    beta_mode = st.radio("5. Beta measured against", key="beta_mode", options=
                         ["Home index (KR→KOSPI, US→S&P 500)", "Selected benchmark"],
                         help="Korean and US markets trade at different hours, so the home index is fairer.")

    st.divider()
    st.caption(f"Assumptions: risk-free rate {A.RISK_FREE:.0%}, {A.TRADING_DAYS} trading days/year, "
               "local-currency returns, daily rebalancing, no fees.")


# ---------------------------------------------------------------------------
# Guard rails for edge cases (the app should never crash)
# ---------------------------------------------------------------------------
st.title("📈 Panthers Portfolio Dashboard")
st.markdown("**Korea vs US tech since COVID: what would a 5-year portfolio have done?**  "
            "Pick stocks, weights and dates on the left, and everything below updates.")

if len(picks) < 2:
    st.warning("Please pick at least **2 stocks** in the sidebar to build a portfolio.")
    st.stop()

window = prices.loc[str(dates[0]):str(dates[1])]
if len(window) < 70:
    st.warning("The date range is too short. Please choose at least about 3 months (70 trading days).")
    st.stop()

r = A.daily_returns(window)                  # daily returns of everything in the window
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


# ---------------------------------------------------------------------------
# KPI cards: portfolio vs benchmark
# ---------------------------------------------------------------------------
kp, kb = A.kpis(port), A.kpis(bench_r)
end_value = 1000 * A.growth_of(port).iloc[-1]
bench_value = 1000 * A.growth_of(bench_r).iloc[-1]

c = st.columns(5)
c[0].metric("💵 $1,000 became", f"${end_value:,.0f}", f"{end_value - bench_value:+,.0f} vs {bench_name}")
c[1].metric("Annual return", f"{kp['Annual return']:.1%}",
            f"{(kp['Annual return'] - kb['Annual return']) * 100:+.1f} pts vs bench")
c[2].metric("Volatility", f"{kp['Volatility']:.1%}",
            f"{(kp['Volatility'] - kb['Volatility']) * 100:+.1f} pts vs bench", delta_color="inverse")
c[3].metric("Sharpe ratio", f"{kp['Sharpe']:.2f}", f"{kp['Sharpe'] - kb['Sharpe']:+.2f} vs bench")
c[4].metric("Max drawdown", f"{kp['Max drawdown']:.1%}",
            f"{(kp['Max drawdown'] - kb['Max drawdown']) * 100:+.1f} pts vs bench")
st.caption(f"Period: {r.index[0].date()} to {r.index[-1].date()} ({len(r)} trading days). "
           f"Benchmark: {bench_name}. Green = better than the benchmark (for volatility, lower is better).")


# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs(["💰 Performance", "⚠️ Risk", "🔗 Correlation", "β Beta", "🧾 Data"])

# --- Tab 1: the money chart -------------------------------------------------
with tab1:
    growth = pd.DataFrame({"Your portfolio": 1000 * A.growth_of(port),
                           bench_name: 1000 * A.growth_of(bench_r)})
    fig = px.line(growth, labels={"value": "Value of $1,000 ($)", "index": "Date", "variable": ""},
                  title="What $1,000 invested at the start would be worth")
    fig.add_hline(y=1000, line_dash="dot", line_color="grey")
    fig.update_layout(hovermode="x unified", height=430, legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig, width="stretch")
    st.caption(f"Takeaway: your portfolio ended at ${end_value:,.0f} versus ${bench_value:,.0f} for the {bench_name}.")

    left, right = st.columns([3, 2])
    with left:
        stock_growth = (1000 * A.growth_of(rs)).rename(columns=A.name)
        fig = px.line(stock_growth, log_y=True, title="Each stock: growth of $1,000 (log scale)",
                      labels={"value": "Value of $1,000 ($, log scale)", "index": "Date", "variable": "Stock"})
        fig.update_layout(height=400)
        st.plotly_chart(fig, width="stretch")
    with right:
        wdf = pd.DataFrame({"stock": [A.name(t) for t in weights.index], "weight": weights.values})
        fig = px.pie(wdf, names="stock", values="weight", title="Portfolio weights", hole=0.45)
        fig.update_layout(height=400)
        st.plotly_chart(fig, width="stretch")

    # Korea vs US split inside the chosen stocks
    kr = [t for t in picks if A.STOCKS[t][2] == "KR"]
    us = [t for t in picks if A.STOCKS[t][2] == "US"]
    if kr and us:
        split = pd.DataFrame({"Korea part": 1000 * A.growth_of(A.portfolio_returns(rs[kr], A.equal_weights(kr))),
                              "US part": 1000 * A.growth_of(A.portfolio_returns(rs[us], A.equal_weights(us)))})
        fig = px.line(split, title="Korea vs US: equal-weight baskets of your chosen stocks",
                      labels={"value": "Value of $1,000 ($)", "index": "Date", "variable": ""})
        fig.update_layout(height=380)
        st.plotly_chart(fig, width="stretch")
        win = split.iloc[-1].idxmax()
        st.caption(f"Takeaway: the {win} came out ahead, ${split.iloc[-1].max():,.0f} vs ${split.iloc[-1].min():,.0f}.")

    with st.expander("📉 Moving averages for one stock (50- and 200-day)"):
        ma_t = st.selectbox("Stock", picks, format_func=label, key="ma")
        ma = A.moving_averages(window[ma_t])
        fig = px.line(ma, labels={"value": "Price (local currency)", "index": "Date", "variable": ""},
                      title=f"{A.name(ma_t)}: price with 50- and 200-day moving averages")
        st.plotly_chart(fig, width="stretch")
        st.caption("When the 50-day line is above the 200-day line, the medium-term trend is up.")

# --- Tab 2: risk -----------------------------------------------------------
with tab2:
    summ = A.stock_summary(rs)
    a, b = st.columns(2)
    with a:
        rr = summ[["name", "volatility", "annual return"]].copy()
        rr.loc["PORT"] = ["Your portfolio", kp["Volatility"], kp["Annual return"]]
        rr.loc["BENCH"] = [bench_name, kb["Volatility"], kb["Annual return"]]
        rr["type"] = ["Stock"] * len(summ) + ["Portfolio", "Benchmark"]
        fig = px.scatter(rr, x=rr["volatility"] * 100, y=rr["annual return"] * 100, text="name", color="type",
                         title="Risk vs return (up and to the left is best)",
                         labels={"x": "Annual volatility (%)", "y": "Annual return (%)"})
        fig.update_traces(textposition="top center", marker_size=12)
        fig.update_layout(height=430)
        st.plotly_chart(fig, width="stretch")
    with b:
        dd = pd.DataFrame({"Your portfolio": A.drawdown_series(A.growth_of(port)) * 100,
                           bench_name: A.drawdown_series(A.growth_of(bench_r)) * 100})
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=dd.index, y=dd["Your portfolio"], fill="tozeroy", name="Your portfolio"))
        fig.add_trace(go.Scatter(x=dd.index, y=dd[bench_name], name=bench_name, line=dict(color="black", width=1)))
        fig.update_layout(title="Drawdown: % below the previous peak", height=430,
                          xaxis_title="Date", yaxis_title="Drawdown (%)")
        st.plotly_chart(fig, width="stretch")

    roll = pd.DataFrame({"Your portfolio": A.rolling_vol(port), bench_name: A.rolling_vol(bench_r)}).dropna() * 100
    if len(roll):
        fig = px.line(roll, title="60-day rolling volatility (annualised)",
                      labels={"value": "Volatility (% per year)", "index": "Date", "variable": ""})
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Takeaway: your portfolio's risk peaked at {roll['Your portfolio'].max():.0f}% "
                   f"around {roll['Your portfolio'].idxmax().date()}.")

    table = summ[["name", "market", "sector", "total return", "annual return", "volatility", "sharpe", "max drawdown"]]
    st.dataframe(table.style.format({"total return": "{:.1%}", "annual return": "{:.1%}", "volatility": "{:.1%}",
                                     "sharpe": "{:.2f}", "max drawdown": "{:.1%}"}), width="stretch")

# --- Tab 3: correlation ------------------------------------------------------
with tab3:
    corr = rs.corr().rename(index=A.name, columns=A.name)
    fig = px.imshow(corr, zmin=-1, zmax=1, color_continuous_scale="RdBu_r", text_auto=".2f",
                    title="Correlation of daily returns (1 = always move together, 0 = unrelated)")
    fig.update_layout(height=560)
    st.plotly_chart(fig, width="stretch")
    off_diag = rs.corr().where(~np.eye(len(picks), dtype=bool)).stack()
    st.caption(f"Average correlation between your stocks: {off_diag.mean():.2f}. "
               "Lower is better for diversification: when one stock falls, the others are less likely to fall with it. "
               "Korean and US stocks show low same-day correlation, partly because the markets are open at different hours.")

# --- Tab 4: beta -------------------------------------------------------------
with tab4:
    use_home = beta_mode.startswith("Home")
    bt = A.beta_table(r[picks + list(A.BENCHMARKS)], None if use_home else bench)
    bt["stock"] = bt.index.map(A.name)
    bt = bt.sort_values("beta", ascending=False)
    a, b = st.columns(2)
    with a:
        fig = px.bar(bt, x="stock", y="beta", color=np.where(bt["beta"] > 1, "moves more than market", "moves less"),
                     hover_data={"benchmark": True, "R2": ":.2f"},
                     color_discrete_map={"moves more than market": "#d62728", "moves less": "#1f77b4"},
                     title="Beta of each stock", labels={"beta": "Beta (no unit)", "stock": "", "color": ""})
        fig.add_hline(y=1, line_dash="dash", annotation_text="market = 1")
        fig.update_layout(height=430, legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig, width="stretch")
    with b:
        ex = st.selectbox("Example stock for the regression", bt.index, format_func=label)
        ex_bench = A.home_benchmark(ex) if use_home else bench
        bval, alpha, r2 = A.beta(r[ex], r[ex_bench])
        sc = pd.DataFrame({"x": r[ex_bench] * 100, "y": r[ex] * 100})
        fig = px.scatter(sc, x="x", y="y", opacity=0.35,
                         labels={"x": f"{A.name(ex_bench)} daily return (%)", "y": f"{A.name(ex)} daily return (%)"},
                         title=f"{A.name(ex)} vs {A.name(ex_bench)}: beta = {bval:.2f}, R² = {r2:.2f}")
        xs = np.linspace(sc["x"].min(), sc["x"].max(), 50)
        fig.add_trace(go.Scatter(x=xs, y=alpha * 100 + bval * xs, name="regression line", line=dict(color="red", width=3)))
        fig.add_trace(go.Scatter(x=xs, y=xs, name="beta = 1", line=dict(color="black", dash="dash")))
        fig.update_layout(height=430)
        st.plotly_chart(fig, width="stretch")
    st.info(f"**What beta means:** {A.name(ex)} has a beta of **{bval:.2f}**. When the {A.name(ex_bench)} moved 1%, "
            f"this stock tended to move about **{bval:.1f}%** in the same direction. Above 1 means the stock amplifies "
            "market swings, below 1 means it dampens them. Beta is the slope of a linear regression of daily returns.")
    if not use_home and any(t.endswith(".KS") for t in picks) and bench == "^GSPC":
        st.warning("Korean stocks against the S&P 500 on the same date show very low betas. That's because Seoul closes "
                   "before New York opens, not because they're safe. Switch to 'Home index' for a fair comparison.")

# --- Tab 5: data, download, cleaning log, AI summary ---------------------------
with tab5:
    out = pd.DataFrame({"portfolio_return": port, "benchmark_return": bench_r,
                        "portfolio_value_of_1000": 1000 * A.growth_of(port)})
    out = out.join(rs.add_suffix("_return"))
    st.download_button("⬇️ Download portfolio data (CSV)", out.to_csv().encode("utf-8"),
                       file_name="panthers_portfolio.csv", mime="text/csv")
    st.dataframe(out.tail(10), width="stretch")
    with st.expander("Data cleaning log"):
        st.dataframe(clean_log, width="stretch")
        st.caption("Flagged daily moves > 25% (kept, see reason):")
        st.dataframe(outliers, width="stretch")
    st.caption("Data: Yahoo Finance via yfinance (adjusted close). Educational analysis, not investment advice.")


# ---------------------------------------------------------------------------
# Optional AI feature: plain-language risk summary written by Claude.
# Only used when ANTHROPIC_API_KEY is set; the app works fine without it.
# ---------------------------------------------------------------------------
def ai_summary(facts):
    import anthropic                                  # imported here so the app runs without the package
    client = anthropic.Anthropic()                    # reads ANTHROPIC_API_KEY from the environment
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


st.divider()
st.subheader("🤖 AI risk summary (optional)")
if os.environ.get("ANTHROPIC_API_KEY"):
    if st.button("Write a plain-language summary of this portfolio"):
        facts = (f"Stocks and weights: {', '.join(f'{A.name(t)} {w:.0%}' for t, w in weights.items())}. "
                 f"Period {r.index[0].date()} to {r.index[-1].date()}. "
                 f"$1,000 became ${end_value:,.0f} (benchmark {bench_name}: ${bench_value:,.0f}). "
                 f"Annual return {kp['Annual return']:.1%} vs {kb['Annual return']:.1%}; "
                 f"volatility {kp['Volatility']:.1%} vs {kb['Volatility']:.1%}; "
                 f"Sharpe {kp['Sharpe']:.2f} vs {kb['Sharpe']:.2f}; max drawdown {kp['Max drawdown']:.1%}. "
                 f"Highest beta: {bt['stock'].iloc[0]} ({bt['beta'].iloc[0]:.2f}); "
                 f"lowest: {bt['stock'].iloc[-1]} ({bt['beta'].iloc[-1]:.2f}).")
        with st.spinner("Asking Claude..."):
            try:
                st.write(ai_summary(facts))
            except Exception as e:                     # network or key problems should not crash the app
                st.error(f"AI summary unavailable: {e}")
        st.caption("Generated by an AI model from the numbers above. Check it before relying on it.")
else:
    st.caption("Set the environment variable ANTHROPIC_API_KEY to enable an AI-written risk summary. "
               "Everything else works without it.")
