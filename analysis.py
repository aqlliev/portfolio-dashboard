"""
analysis.py - shared functions for Team 6 (Python Panthers)
Project: "Korea vs US tech since COVID: what would a 5-year portfolio have done?"

The notebook, the Streamlit app and the report script all import this file,
so every number is computed in exactly one place.

Pipeline:  download (or load CSV)  ->  clean (with a log)  ->  returns
           ->  volatility / drawdown / beta / portfolio metrics
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

# ---------------------------------------------------------------------------
# Settings and assumptions (also stated in the notebook, app and report)
# ---------------------------------------------------------------------------
DATA = Path(__file__).parent / "data" / "prices.csv"
TRADING_DAYS = 252      # trading days per year, used to annualise
RISK_FREE = 0.03        # assumed annual risk-free rate (3%) for the Sharpe ratio
OUTLIER_LIMIT = 0.25    # a daily move bigger than +/-25% gets flagged in cleaning
YEARS = 5               # length of history we download

# The stock universe lives in ONE dict. Swap tickers here and everything else follows.
# ticker -> (company name, sector, market)
STOCKS = {
    "005930.KS": ("Samsung Electronics", "Tech", "KR"),
    "000660.KS": ("SK Hynix", "Tech", "KR"),
    "035420.KS": ("Naver", "Tech", "KR"),
    "105560.KS": ("KB Financial", "Finance", "KR"),
    "AAPL": ("Apple", "Tech", "US"),
    "NVDA": ("Nvidia", "Tech", "US"),
    "MSFT": ("Microsoft", "Tech", "US"),
    "JPM": ("JPMorgan Chase", "Finance", "US"),
    "XOM": ("Exxon Mobil", "Energy", "US"),
}
BENCHMARKS = {"^GSPC": "S&P 500", "^KS11": "KOSPI"}

# Short, stable descriptions for the client-facing stock cards (what the company does).
# Performance "stories" in the app are computed from the data, never typed in by hand.
STOCK_INFO = {
    "005930.KS": "Korea's largest company: memory chips, smartphones and consumer electronics.",
    "000660.KS": "Memory-chip maker (DRAM and NAND), a key supplier of high-bandwidth memory for AI servers.",
    "035420.KS": "Korea's leading internet portal: search, e-commerce, payments and webtoons.",
    "105560.KS": "One of Korea's biggest financial groups, parent of KB Kookmin Bank.",
    "AAPL": "Consumer tech: iPhone, Mac, wearables and a fast-growing services business.",
    "NVDA": "Designs GPUs; its data-center chips power most AI model training.",
    "MSFT": "Software and cloud: Windows, Office 365 and the Azure cloud platform.",
    "JPM": "The largest US bank by assets: consumer banking, investment banking, asset management.",
    "XOM": "One of the world's largest oil and gas companies.",
}

FX_DATA = Path(__file__).parent / "data" / "fx_usdkrw.csv"   # daily USD/KRW (KRW per 1 USD)


def name(ticker):
    """Readable name for a ticker, e.g. 'AAPL' -> 'Apple'."""
    if ticker in STOCKS:
        return STOCKS[ticker][0]
    return BENCHMARKS.get(ticker, ticker)


def sector_table():
    """Small lookup table (ticker, name, sector, market). Used for merges."""
    rows = [(t, n, s, m) for t, (n, s, m) in STOCKS.items()]
    return pd.DataFrame(rows, columns=["ticker", "name", "sector", "market"])


def home_benchmark(ticker):
    """Korean stocks are compared with KOSPI, US stocks with the S&P 500.
    The two markets trade in different time zones, so a Korean stock cannot react
    to a US move on the same calendar date (it reacts the next morning)."""
    return "^KS11" if ticker.endswith(".KS") else "^GSPC"


# ---------------------------------------------------------------------------
# 1. Data: download with CSV fallback
# ---------------------------------------------------------------------------
def download(path=DATA, years=YEARS):
    """Download daily adjusted close prices from Yahoo Finance and save them to CSV.
    If the download fails (no internet, Yahoo down), we fall back to the saved CSV."""
    import yfinance as yf  # imported here so the app still runs if yfinance breaks

    tickers = list(STOCKS) + list(BENCHMARKS)
    try:
        px = yf.download(tickers, period=f"{years}y", auto_adjust=True, progress=False)["Close"]
        if px.dropna(how="all").empty:
            raise RuntimeError("download returned no data")
        path.parent.mkdir(exist_ok=True)
        px.to_csv(path)
        print(f"Downloaded {px.shape[0]} rows x {px.shape[1]} tickers -> {path}")
    except Exception as e:
        print("Download failed, using saved CSV instead:", e)
    download_fx()
    return load(path)


def load(path=DATA):
    """Read the saved CSV (dates as the index)."""
    return pd.read_csv(path, index_col=0, parse_dates=True)


def get_prices(refresh=False):
    """Raw prices: download if asked to (or if no CSV exists yet), otherwise read the CSV."""
    if refresh or not DATA.exists():
        return download()
    return load()


# ---------------------------------------------------------------------------
# 2. Cleaning, with a log table (step, reason, rows before, rows after)
# ---------------------------------------------------------------------------
def clean(px):
    """Clean the raw price table. Returns (clean prices, log DataFrame, outlier table)."""
    log = []

    def step(name, reason, before, after):
        log.append({"step": name, "reason": reason, "rows before": before, "rows after": after})

    # Step 1: make sure the index is a proper, sorted DatetimeIndex and prices are numbers
    n = len(px)
    px = px.copy()
    px.index = pd.to_datetime(px.index)
    px = px.sort_index().apply(pd.to_numeric, errors="coerce")
    step("Fix dtypes and sort by date", "CSV stores text; we need dates and float prices in order", n, len(px))

    # Step 2: remove duplicate dates (keep the last value we received)
    n = len(px)
    px = px[~px.index.duplicated(keep="last")]
    step("Remove duplicate dates", "a date appearing twice would double-count a return", n, len(px))

    # Step 3: zero or negative prices are impossible -> treat them as missing
    n = len(px)
    bad = int((px <= 0).sum().sum())
    px = px.mask(px <= 0)
    step(f"Zero/negative prices -> NaN ({bad} cells)", "a price can never be <= 0, so it is a data error", n, len(px))

    # Step 4: drop rows where every ticker is empty
    n = len(px)
    px = px.dropna(how="all")
    step("Drop rows with no prices at all", "dates with no trading anywhere carry no information", n, len(px))

    # Step 5: drop the most recent row if it is incomplete (today's market still open)
    n = len(px)
    while len(px) and px.iloc[-1].isna().any():
        px = px.iloc[:-1]
    step("Drop incomplete last row(s)", "the latest day was missing US prices (market not closed yet)", n, len(px))

    # Step 6: align the Korean and US calendars by forward-filling holiday gaps (up to 5 trading days
    # so multi-day Korean holidays like Chuseok / Lunar New Year don't drop active US trading days)
    n = len(px)
    gaps = int(px.isna().sum().sum())
    px = px.ffill(limit=5)
    step(f"Forward-fill gaps of <=5 days ({gaps} cells)",
         "KR and US holidays differ; a closed market keeps its last price", n, len(px))

    # Step 7: drop anything still missing (e.g. the very first rows)
    n = len(px)
    px = px.dropna()
    step("Drop remaining NaN rows", "every return needs a price for all tickers on both days", n, len(px))

    # Step 8: flag outlier daily moves (> 25%) and decide: keep or drop
    r = px.pct_change()
    big = r.stack().dropna()                       # long list of (date, ticker) -> return
    flags = big[big.abs() > OUTLIER_LIMIT].reset_index()
    flags.columns = ["date", "ticker", "daily return"]
    if len(flags):
        # If the home index moved strongly the same day, it was a real market-wide event -> keep
        flags["home index move"] = [r.loc[d, home_benchmark(t)] if t in STOCKS else np.nan
                                    for d, t in zip(flags["date"], flags["ticker"])]
        flags["decision"] = np.where(flags["home index move"].abs() > 0.03,
                                     "keep: home index also moved >3% that day (market-wide event)",
                                     "keep, but verify: stock-specific move")
    n = len(px)
    step(f"Flag daily moves > {OUTLIER_LIMIT:.0%} ({len(flags)} found)",
         "could be data errors; the home index moved strongly the same day, so we keep them", n, len(px))

    return px, pd.DataFrame(log), flags


# ---------------------------------------------------------------------------
# 3. Returns and reshaping
# ---------------------------------------------------------------------------
def daily_returns(px):
    """Daily percentage change: (today / yesterday) - 1."""
    return px.pct_change().dropna()


def growth_of(r, start=1.0):
    """Value of `start` invested at the beginning, compounding the daily returns."""
    return start * (1 + r).cumprod()


def cumulative_return(px):
    """Total return since the first day, as a time series (0.5 = +50%)."""
    return px / px.iloc[0] - 1


def to_long(px):
    """Reshape wide prices (one column per ticker) to long format with melt,
    then merge the sector table so every row knows its sector and market."""
    long = px.reset_index().melt(id_vars=px.index.name or "index", var_name="ticker", value_name="price")
    long = long.rename(columns={px.index.name or "index": "date"})
    return long.merge(sector_table(), on="ticker", how="left")


# ---------------------------------------------------------------------------
# 4. Risk measures
# ---------------------------------------------------------------------------
def annual_return(r):
    """Compound annual growth rate (CAGR) from daily returns."""
    if len(r) == 0:
        return np.nan
    years = len(r) / TRADING_DAYS
    total = (1 + r).prod()
    if total <= 0:
        return -1.0
    return total ** (1 / years) - 1


def annual_vol(r):
    """Annualised volatility = daily standard deviation x sqrt(252)."""
    return r.std() * np.sqrt(TRADING_DAYS)


def max_drawdown(values):
    """Largest drop from a previous peak, written by hand (no library shortcut).

    values: a price series or a 'growth of $1' series.
    We walk through the series once, remembering the highest value so far (the peak).
    At each day the drawdown is value / peak - 1. The most negative one is the answer.
    """
    if len(values) == 0:
        return np.nan
    peak = values.iloc[0]
    worst = 0.0
    for v in values:
        if v > peak:            # new high: reset the peak
            peak = v
        drop = v / peak - 1     # how far below the peak are we today?
        if drop < worst:
            worst = drop
    return worst


def drawdown_series(values):
    """Drawdown on every day (for the area chart). Same idea as max_drawdown."""
    return values / values.cummax() - 1


def sharpe(r, rf=RISK_FREE):
    """Sharpe ratio = (annual return - risk-free rate) / annual volatility."""
    vol = annual_vol(r)
    return (annual_return(r) - rf) / vol if pd.notna(vol) and vol > 0 else np.nan


def rolling_vol(r, window=60):
    """60-day rolling volatility, annualised."""
    return r.rolling(window).std() * np.sqrt(TRADING_DAYS)


def kpis(r):
    """The four headline numbers for any return series."""
    return {
        "Annual return": annual_return(r),
        "Volatility": annual_vol(r),
        "Sharpe": sharpe(r),
        "Max drawdown": max_drawdown(growth_of(r)),
    }


def stock_summary(r):
    """One row per stock: total return, CAGR, volatility, Sharpe, max drawdown, sector."""
    rows = []
    for t in r.columns:
        rows.append({
            "ticker": t,
            "total return": growth_of(r[t]).iloc[-1] - 1,
            "annual return": annual_return(r[t]),
            "volatility": annual_vol(r[t]),
            "sharpe": sharpe(r[t]),
            "max drawdown": max_drawdown(growth_of(r[t])),
        })
    out = pd.DataFrame(rows)
    return out.merge(sector_table(), on="ticker", how="left").set_index("ticker")


# ---------------------------------------------------------------------------
# 5. Beta: linear regression of stock returns on benchmark returns
# ---------------------------------------------------------------------------
def beta(stock_r, bench_r):
    """Fit  stock_return = alpha + beta * benchmark_return  with scikit-learn.
    Returns (beta, alpha, R^2). Beta 1.5 means: when the market moves 1%,
    this stock has tended to move about 1.5% in the same direction."""
    X = bench_r.values.reshape(-1, 1)   # sklearn wants a 2-D table of inputs
    y = stock_r.values
    model = LinearRegression().fit(X, y)
    return float(model.coef_[0]), float(model.intercept_), float(model.score(X, y))


def beta_table(r, bench=None):
    """Beta for every stock in r. bench=None -> each stock vs its home index
    (KR -> KOSPI, US -> S&P 500). Otherwise every stock vs the given benchmark."""
    rows = []
    for t in r.columns:
        if t in BENCHMARKS:
            continue
        b = bench or home_benchmark(t)
        bt, alpha, r2 = beta(r[t], r[b])
        rows.append({"ticker": t, "benchmark": BENCHMARKS[b], "beta": bt,
                     "alpha (daily)": alpha, "R2": r2})
    return pd.DataFrame(rows).set_index("ticker")


def beta_train_test(stock_r, bench_r, train_share=0.8):
    """Sanity check: fit beta on the first 80% of days, then see how well that line
    explains the last 20% (out-of-sample R^2). Data is NOT shuffled (time order matters)."""
    cut = int(len(stock_r) * train_share)
    X_train, y_train = bench_r.values[:cut].reshape(-1, 1), stock_r.values[:cut]
    X_test, y_test = bench_r.values[cut:].reshape(-1, 1), stock_r.values[cut:]
    model = LinearRegression().fit(X_train, y_train)
    return {"beta (train)": float(model.coef_[0]),
            "R2 train": float(model.score(X_train, y_train)),
            "R2 test": float(model.score(X_test, y_test)),
            "test starts": bench_r.index[cut].date()}


# ---------------------------------------------------------------------------
# 6. Portfolios
# ---------------------------------------------------------------------------
def normalise(weights, columns):
    """Turn any weights (e.g. slider values 0-100) into fractions that sum to 1.
    If all weights are zero we fall back to equal weights instead of dividing by 0."""
    w = pd.Series(weights, dtype=float).reindex(columns).fillna(0).clip(lower=0)
    if w.sum() == 0:
        w[:] = 1.0
    return w / w.sum()


def equal_weights(columns):
    return normalise({c: 1 for c in columns}, columns)


def inverse_vol_weights(r):
    """Second weighting rule: weight each stock by 1 / its volatility,
    so calmer stocks get more money."""
    vol = annual_vol(r).replace(0, np.nan)
    inv = (1 / vol).fillna(0.0)
    if inv.sum() == 0:
        return equal_weights(r.columns)
    return inv / inv.sum()


def portfolio_returns(r, weights):
    """Daily portfolio return = weighted sum of stock returns.
    Assumes daily rebalancing back to the target weights (a simplification)."""
    w = normalise(weights, r.columns)
    return (r * w).sum(axis=1)


def moving_averages(prices, short=50, long=200):
    """Price with its 50-day and 200-day moving averages."""
    return pd.DataFrame({"price": prices,
                         f"MA{short}": prices.rolling(short).mean(),
                         f"MA{long}": prices.rolling(long).mean()})


def shift_weight(weights, from_t, to_t, amount=0.20):
    """What-if helper: move `amount` (e.g. 0.20 = 20 percentage points of the portfolio)
    from one stock to another. Never moves more than the stock actually has."""
    w = pd.Series(weights, dtype=float).copy()
    moved = min(amount, w[from_t])
    w[from_t] -= moved
    w[to_t] += moved
    return w


# ---------------------------------------------------------------------------
# 7. Convenience: everything at once (used by notebook, report and slides)
# ---------------------------------------------------------------------------
CURRENCY = "USD"    # the study's reporting currency (matches the dashboard's default)


def load_clean(currency=CURRENCY):
    """Load (or download) raw data, clean it, express it in one currency.

    Returns (prices, returns, returns_local, log, outliers):
      prices, returns  -> in `currency` (Korean prices converted with the daily USD/KRW rate)
      returns_local    -> each stock in its own currency, used for beta (so FX moves don't blur it)
    """
    raw = get_prices()
    px_local, log, flags = clean(raw)
    px = convert_prices(px_local, load_fx(), currency)
    return px, daily_returns(px), daily_returns(px_local), log, flags


def findings(r, r_local=None):
    """Compute every headline number of the story in one dict.
    The report and slides insert these numbers, so nothing is typed in by hand.

    r       : daily returns in the reporting currency (performance, risk, correlation, portfolios)
    r_local : daily returns in local currency, used for beta (defaults to r)"""
    if r_local is None:
        r_local = r
    stocks = [t for t in STOCKS if t in r.columns]
    kr = [t for t in stocks if STOCKS[t][2] == "KR"]
    us = [t for t in stocks if STOCKS[t][2] == "US"]
    kr_tech = [t for t in kr if STOCKS[t][1] == "Tech"]
    us_tech = [t for t in us if STOCKS[t][1] == "Tech"]
    rs = r[stocks]

    f = {"start": r.index[0].date(), "end": r.index[-1].date(), "days": len(r),
         "stocks": stocks, "kr": kr, "us": us}
    f["summary"] = stock_summary(rs)
    f["betas"] = beta_table(r_local)
    f["betas_vs_spx"] = beta_table(r_local, "^GSPC")

    # Portfolios
    w_eq = equal_weights(stocks)
    w_iv = inverse_vol_weights(rs)
    f["w_eq"], f["w_iv"] = w_eq, w_iv
    f["port_eq"] = portfolio_returns(rs, w_eq)
    f["port_iv"] = portfolio_returns(rs, w_iv)
    f["kpi"] = pd.DataFrame({
        "Equal weight": kpis(f["port_eq"]),
        "Inverse volatility": kpis(f["port_iv"]),
        "S&P 500": kpis(r["^GSPC"]),
        "KOSPI": kpis(r["^KS11"]),
    }).T
    f["kpi"]["$1,000 becomes"] = [1000 * growth_of(x).iloc[-1] for x in
                                  (f["port_eq"], f["port_iv"], r["^GSPC"], r["^KS11"])]

    # Korea vs US tech: the headline question
    f["kr_tech"] = portfolio_returns(rs[kr_tech], equal_weights(kr_tech))
    f["us_tech"] = portfolio_returns(rs[us_tech], equal_weights(us_tech))
    f["tech_kpi"] = pd.DataFrame({"KR tech (equal weight)": kpis(f["kr_tech"]),
                                  "US tech (equal weight)": kpis(f["us_tech"])}).T
    f["tech_kpi"]["$1,000 becomes"] = [1000 * growth_of(f["kr_tech"]).iloc[-1],
                                       1000 * growth_of(f["us_tech"]).iloc[-1]]

    # Correlation: average pairwise correlation within and across markets
    corr = rs.corr()
    f["corr"] = corr
    f["corr_within_kr"] = corr.loc[kr, kr].where(~np.eye(len(kr), dtype=bool)).stack().mean()
    f["corr_within_us"] = corr.loc[us, us].where(~np.eye(len(us), dtype=bool)).stack().mean()
    f["corr_kr_us"] = corr.loc[kr, us].stack().mean()

    # Recommendation 1: mixing markets vs staying in one
    f["only_kr"] = kpis(portfolio_returns(rs[kr], equal_weights(kr)))
    f["only_us"] = kpis(portfolio_returns(rs[us], equal_weights(us)))

    # Recommendation 2: move 20% from the most volatile stock into the least volatile
    vol = f["summary"]["volatility"]
    f["most_vol"], f["least_vol"] = vol.idxmax(), vol.idxmin()
    w_shift = shift_weight(w_eq, f["most_vol"], f["least_vol"], 0.20)
    f["w_shift"] = w_shift
    f["shift_kpi"] = kpis(portfolio_returns(rs, w_shift))

    # Beta train/test sanity check for every stock vs its home index
    f["train_test"] = pd.DataFrame({t: beta_train_test(r_local[t], r_local[home_benchmark(t)])
                                    for t in stocks}).T
    return f


def recommendations(f):
    """Recommendations as text, each tied to a computed number (used by report and slides)."""
    k = f["kpi"]
    eq, iv, sh = k.loc["Equal weight"], k.loc["Inverse volatility"], f["shift_kpi"]
    okr, ous = f["only_kr"], f["only_us"]
    vol = f["summary"]["volatility"]
    b = f["betas"]["beta"]
    return [
        ("Mix both markets instead of holding just one",
         f"A Korean and a US stock barely move together (correlation {f['corr_kr_us']:.2f}). Korean stocks alone swung "
         f"about ±{okr['Volatility']:.0%} a year and US stocks alone ±{ous['Volatility']:.0%}, but the mix only "
         f"±{eq['Volatility']:.0%}, and it grew faster ({eq['Annual return']:.1%} a year vs {okr['Annual return']:.1%} "
         f"and {ous['Annual return']:.1%})."),
        ("For a careful client, use the 'Calm' weighting (inverse volatility)",
         f"Putting more money in calmer stocks cuts the yearly swing from ±{eq['Volatility']:.1%} to "
         f"±{iv['Volatility']:.1%} and the worst fall from {-eq['Max drawdown']:.1%} to {-iv['Max drawdown']:.1%}, "
         f"for about {(eq['Annual return'] - iv['Annual return']) * 100:.1f} percentage points less growth per year."),
        (f"Limit the riskiest stock ({name(f['most_vol'])})",
         f"Moving 20% of the money from {name(f['most_vol'])} (swing ±{vol[f['most_vol']]:.0%}) to "
         f"{name(f['least_vol'])} (±{vol[f['least_vol']]:.0%}) would have cut the portfolio's swing from "
         f"±{eq['Volatility']:.1%} to ±{sh['Volatility']:.1%}. In hindsight it would also have lowered growth from "
         f"{eq['Annual return']:.1%} to {sh['Annual return']:.1%} a year, because {name(f['most_vol'])} was the best "
         "performer: less risk usually means less return."),
        ("Know which stocks magnify the market",
         f"{name(b.idxmax())} (beta {b.max():.2f}) tends to move about {b.max():.1f}x as much as its market; "
         f"{name(b.idxmin())} (beta {b.min():.2f}) moves much less. A client who cannot stand deep drops should hold "
         "more low-beta stocks."),
    ]


# ---------------------------------------------------------------------------
# 8. Currency conversion (used by the dashboard's currency switch)
# ---------------------------------------------------------------------------
def download_fx(path=FX_DATA, years=YEARS):
    """Download daily USD/KRW (Yahoo ticker KRW=X) and save it. Falls back to the saved CSV."""
    import yfinance as yf
    try:
        fx = yf.download("KRW=X", period=f"{years}y", auto_adjust=True, progress=False)["Close"]
        fx.columns = ["USDKRW"]
        fx.index.name = "Date"
        if fx.dropna().empty:
            raise RuntimeError("download returned no data")
        fx.dropna().to_csv(path)
    except Exception as e:
        print("FX download failed, using saved CSV instead:", e)


def load_fx(path=FX_DATA):
    """USD/KRW as a Series (KRW per 1 USD), or None if the file is missing."""
    if not path.exists():
        return None
    return pd.read_csv(path, index_col=0, parse_dates=True)["USDKRW"]


def is_korean(ticker):
    """Korean tickers end in .KS (and KOSPI is ^KS11)."""
    return ticker.endswith(".KS") or ticker == "^KS11"


def convert_prices(px, fx, currency):
    """Express every price in one currency so Korean and US returns are comparable.

    currency = "KRW":   US prices x USD/KRW    (what a Korean investor really earned)
    currency = "USD":   Korean prices / USD/KRW (what a US investor really earned)
    currency = "Local": no conversion (each stock in its own currency, as in the report)

    The FX rate is aligned to the price dates; on days without an FX quote we use the
    last known rate (forward-fill).
    """
    if currency == "Local" or fx is None:
        return px.copy()
    rate = fx.reindex(px.index.union(fx.index)).ffill().reindex(px.index).bfill()
    out = px.copy()
    for t in out.columns:
        if currency == "KRW" and not is_korean(t):
            out[t] = out[t] * rate
        elif currency == "USD" and is_korean(t):
            out[t] = out[t] / rate
    return out


# ---------------------------------------------------------------------------
# 9. Extra client metrics (dashboard scorecard)
# ---------------------------------------------------------------------------
def sortino(r, rf=RISK_FREE, target=0.0):
    """Like Sharpe, but only 'bad' volatility (returns below target) counts as risk.
    Uses textbook downside deviation (RMS of min(r - target, 0) across all trading days)."""
    if len(r) == 0:
        return np.nan
    downside_diff = np.minimum(r - target, 0.0)
    downside = float(np.sqrt(np.mean(downside_diff ** 2)) * np.sqrt(TRADING_DAYS))
    return (annual_return(r) - rf) / downside if downside > 0 else np.nan


def calmar(r):
    """Annual return divided by the size of the worst drop (higher is better)."""
    mdd = max_drawdown(growth_of(r))
    return annual_return(r) / abs(mdd) if mdd < 0 else np.nan


def var_95(r):
    """Historical 1-day Value at Risk: on 95% of days the loss was smaller than this."""
    return r.quantile(0.05)


def positive_months(r):
    """Share of calendar months with a positive return."""
    m = (1 + r).resample("ME").prod() - 1
    return (m > 0).mean()


def scorecard(r):
    """One row per column of r with every metric the client scorecard shows."""
    rows = []
    for t in r.columns:
        x = r[t]
        g = growth_of(x)
        rows.append({
            "ticker": t,
            "total return": g.iloc[-1] - 1,
            "annual return": annual_return(x),
            "volatility": annual_vol(x),
            "sharpe": sharpe(x),
            "sortino": sortino(x),
            "max drawdown": max_drawdown(g),
            "calmar": calmar(x),
            "VaR 95% (1 day)": var_95(x),
            "best day": x.max(),
            "worst day": x.min(),
            "positive months": positive_months(x),
        })
    return pd.DataFrame(rows).set_index("ticker")


def yearly_returns(r):
    """Calendar-year returns (first and last years may be partial)."""
    y = (1 + r).groupby(r.index.year).prod() - 1
    y.index.name = "year"
    return y


def drawdown_episode(values):
    """Peak date, trough date and (if it happened) recovery date of the worst drawdown."""
    dd = drawdown_series(values)
    trough = dd.idxmin()
    peak = values.loc[:trough].idxmax()
    after = values.loc[trough:]
    recovered = after[after >= values.loc[peak]]
    return {"depth": dd.min(), "peak": peak, "trough": trough,
            "recovery": recovered.index[0] if len(recovered) else None}


def contributions(r, weights):
    """Compounded return contribution of each stock using Carino logarithmic linking
    (daily rebalancing). Contributions sum exactly to the portfolio's total return."""
    w = normalise(weights, r.columns)
    weighted = r * w
    port_r = weighted.sum(axis=1)
    if len(port_r) == 0:
        return pd.Series(0.0, index=r.columns)
    total_r = float((1 + port_r).prod() - 1)
    # Daily linking factor k_t = ln(1 + R_t) / R_t (limit 1 as R_t -> 0)
    kt = np.where(np.abs(port_r) > 1e-12, np.log1p(port_r) / port_r, 1.0)
    K = float(np.log1p(total_r) / total_r) if abs(total_r) > 1e-12 else 1.0
    return weighted.mul(kt / K, axis=0).sum()


# ---------------------------------------------------------------------------
# 10. Live market quotes (Yahoo Finance v8 chart API with CSV fallback)
# ---------------------------------------------------------------------------
def fetch_live_quotes(tickers=None, fallback_prices=None, timeout=5):
    """Fetch latest live/intraday market quotes and 1-day percentage moves in parallel.

    Returns (quotes_list, is_live, fetched_at_str):
      each item in quotes_list is a dict with keys:
        ticker, name, market, kind ('Stock' or 'Index'), price, change_pct, currency
    Falls back cleanly to the latest two rows of `fallback_prices` if offline.
    """
    import json
    import urllib.parse
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timezone

    tickers = list(tickers) if tickers is not None else (list(STOCKS) + list(BENCHMARKS))

    def _one(t):
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?interval=1d&range=5d"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            res = json.loads(resp.read().decode())["chart"]["result"][0]
        meta = res["meta"]
        closes = [c for c in res.get("indicators", {}).get("quote", [{}])[0].get("close", []) if c is not None]
        px = meta.get("regularMarketPrice") or (closes[-1] if closes else None)
        prev = closes[-2] if len(closes) >= 2 else (meta.get("previousClose") or meta.get("chartPreviousClose"))
        chg = (px - prev) / prev if (px and prev) else 0.0
        cur = meta.get("currency") or ("KRW" if is_korean(t) else "USD")
        return {
            "ticker": t,
            "name": name(t),
            "market": "KR" if is_korean(t) else "US",
            "kind": "Index" if t in BENCHMARKS else "Stock",
            "price": float(px),
            "change_pct": float(chg),
            "currency": cur,
        }

    quotes = []
    live_ok = False
    try:
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(_one, t) for t in tickers]
            for f in futs:
                try:
                    quotes.append(f.result())
                    live_ok = True
                except Exception:
                    pass
    except Exception:
        pass

    # Fill any missing ticker from fallback_prices so the heatmap is always complete
    seen = {q["ticker"] for q in quotes}
    if fallback_prices is not None and len(fallback_prices) >= 2:
        for t in tickers:
            if t not in seen and t in fallback_prices.columns:
                s = fallback_prices[t].dropna()
                if len(s) >= 2:
                    px, prev = float(s.iloc[-1]), float(s.iloc[-2])
                    quotes.append({
                        "ticker": t,
                        "name": name(t),
                        "market": "KR" if is_korean(t) else "US",
                        "kind": "Index" if t in BENCHMARKS else "Stock",
                        "price": px,
                        "change_pct": (px - prev) / prev if prev else 0.0,
                        "currency": "KRW" if is_korean(t) else "USD",
                    })

    order = {t: i for i, t in enumerate(tickers)}
    quotes.sort(key=lambda q: order.get(q["ticker"], 999))
    ts = datetime.now(timezone.utc).astimezone().strftime("%H:%M")
    return quotes, live_ok, ts


# ---------------------------------------------------------------------------
# 10. Automatic key numbers and FAQ (rule-based text, no AI)
# ---------------------------------------------------------------------------
def _m(x, sym):
    return f"{sym}{x:,.0f}"


def key_numbers(port, bench_r, rs, weights, invested=1000, sym="$"):
    """Headline numbers for any portfolio the user builds, as a list of (label, value, note)."""
    g, gb = growth_of(port), growth_of(bench_r)
    ep = drawdown_episode(g)
    card = scorecard(rs)
    best, worst = card["total return"].idxmax(), card["total return"].idxmin()
    days = len(port)
    rec = ep["recovery"]
    rec_txt = f"{(rec - ep['trough']).days / 30.44:.0f} months to recover" if rec is not None else "not recovered yet"
    return [
        (f"{_m(invested, sym)} became", _m(invested * g.iloc[-1], sym), f"benchmark: {_m(invested * gb.iloc[-1], sym)}"),
        ("Growth a year", f"{annual_return(port):.1%}", f"benchmark: {annual_return(bench_r):.1%}"),
        ("Typical yearly swing", f"±{annual_vol(port):.1%}", f"benchmark: ±{annual_vol(bench_r):.1%}"),
        ("Worst fall", f"{ep['depth']:.1%}", f"{ep['peak']:%b %Y} → {ep['trough']:%b %Y}, {rec_txt}"),
        ("Sharpe ratio", f"{sharpe(port):.2f}", f"benchmark: {sharpe(bench_r):.2f}"),
        ("Months that went up", f"{positive_months(port):.0%}", f"of {len((1 + port).resample('ME').prod())} months"),
        ("Best stock", name(best), f"{card.loc[best, 'total return']:+.0%} total"),
        ("Weakest stock", name(worst), f"{card.loc[worst, 'total return']:+.0%} total"),
        ("Trading days", f"{days:,}", f"{port.index[0]:%d %b %Y} → {port.index[-1]:%d %b %Y}"),
    ]


def faq(port, bench_r, bench_name, rs, weights, invested=1000, sym="$"):
    """Frequently asked questions answered from the numbers with if/else rules. Returns [(question, answer)]."""
    g, gb = growth_of(port), growth_of(bench_r)
    end_v, end_b = invested * g.iloc[-1], invested * gb.iloc[-1]
    ep = drawdown_episode(g)
    vol_p, vol_b = annual_vol(port), annual_vol(bench_r)
    card = scorecard(rs)
    contrib = contributions(rs, weights)
    top = contrib.idxmax()
    daily = port
    best_day, worst_day = daily.idxmax(), daily.idxmin()
    yearly = (1 + port).groupby(port.index.year).prod() - 1
    by, wy = yearly.idxmax(), yearly.idxmin()
    kr = [t for t in rs.columns if STOCKS.get(t, ("", "", ""))[2] == "KR"]
    us = [t for t in rs.columns if STOCKS.get(t, ("", "", ""))[2] == "US"]
    out = []

    ratio = end_v / end_b if end_b else float("nan")
    if end_v >= end_b:
        a = (f"Yes. {_m(invested, sym)} grew to {_m(end_v, sym)}, while the same money in the {bench_name} "
             f"became {_m(end_b, sym)}, about {ratio:.1f}× as much.")
    else:
        a = (f"No. {_m(invested, sym)} grew to {_m(end_v, sym)}, below the {bench_name}'s {_m(end_b, sym)}.")
    out.append((f"Did the portfolio beat the {bench_name}?", a))

    out.append(("What would my money be worth today?",
                f"{_m(invested, sym)} invested on {port.index[0]:%d %b %Y} would be {_m(end_v, sym)} on "
                f"{port.index[-1]:%d %b %Y}, a total gain of {g.iloc[-1] - 1:+.0%} or {annual_return(port):.1%} a year."))

    a = (f"{ep['depth']:.1%}, from the peak in {ep['peak']:%b %Y} to the bottom in {ep['trough']:%b %Y}. ")
    if ep["recovery"] is not None:
        months = (ep["recovery"] - ep["trough"]).days / 30.44
        a += f"It was back at its old high by {ep['recovery']:%b %Y}, about {months:.0f} months after the bottom."
    else:
        a += "It has not yet climbed back to that old high."
    out.append(("What was the worst fall, and how long did it take to recover?", a))

    if vol_p > vol_b * 1.05:
        a = f"Yes, a bit. It swings about ±{vol_p:.1%} a year versus ±{vol_b:.1%} for the {bench_name}."
    elif vol_p < vol_b * 0.95:
        a = f"No, it was calmer: ±{vol_p:.1%} a year versus ±{vol_b:.1%} for the {bench_name}."
    else:
        a = f"About the same: ±{vol_p:.1%} a year versus ±{vol_b:.1%} for the {bench_name}."
    out.append(("Is it riskier than the market?", a))

    s = sharpe(port)
    out.append(("Was the extra risk worth it?",
                f"The Sharpe ratio is {s:.2f} (above 1 counts as good) versus {sharpe(bench_r):.2f} for the "
                f"{bench_name}. " + ("So each unit of risk earned more than the market did."
                                    if s > sharpe(bench_r) else "So the market paid better for each unit of risk.")))

    share = contrib[top] / contrib[contrib > 0].sum() if (contrib > 0).any() else float("nan")
    out.append(("Which stock helped the most?",
                f"{name(top)} added {contrib[top]:+.1%} to the portfolio"
                + (f", about {share:.0%} of all the gains." if share == share else ".")
                + f" The weakest was {name(card['total return'].idxmin())} "
                  f"({card['total return'].min():+.0%} on its own)."))

    out.append(("What were the best and worst years?",
                f"Best: {by} ({yearly[by]:+.0%}). Worst: {wy} ({yearly[wy]:+.0%}). "
                f"Partial years at the start or end count only the days in the chosen period."))

    out.append(("What were the biggest single days?",
                f"Best day: {best_day:%d %b %Y} ({daily[best_day]:+.1%}). "
                f"Worst day: {worst_day:%d %b %Y} ({daily[worst_day]:+.1%})."))

    out.append(("How often did it go up?",
                f"In {positive_months(port):.0%} of months and on {(daily > 0).mean():.0%} of trading days."))

    if kr and us:
        corr = rs.corr().loc[kr, us].stack().mean()
        kr_g = growth_of(portfolio_returns(rs[kr], equal_weights(kr))).iloc[-1] - 1
        us_g = growth_of(portfolio_returns(rs[us], equal_weights(us))).iloc[-1] - 1
        win = "Korea" if kr_g >= us_g else "The US"
        out.append(("Why mix Korean and US stocks?",
                    f"{win} won this period (Korea {kr_g:+.0%}, US {us_g:+.0%}), but the two markets barely move "
                    f"together (average correlation {corr:.2f}), so their bad days often cancel out."))
    else:
        out.append(("Why mix Korean and US stocks?",
                    "This mix holds only one market. Add stocks from the other market to see how much "
                    "the swing drops when the two are combined."))
    return out


# ---------------------------------------------------------------------------
# Investment calculator: monthly top-ups on real history, and a simple projection
# ---------------------------------------------------------------------------
def monthly_plan(daily_ret, start=1000.0, monthly=100.0):
    """Invest `start` on day one, add `monthly` on the first trading day of each new month,
    and let the money follow the real daily returns. Returns a DataFrame with 'put_in' and 'value'."""
    value, put_in, rows, last = float(start), float(start), [], None
    for d, r in daily_ret.items():
        if last is not None and (d.year, d.month) != (last.year, last.month):
            value += monthly
            put_in += monthly
        value *= 1 + r
        rows.append((d, put_in, value))
        last = d
    return pd.DataFrame(rows, columns=["date", "put_in", "value"]).set_index("date")


def projection(start=1000.0, monthly=100.0, years=10, yearly_rate=0.091):
    """Grow `start` at a fixed yearly rate, compounded monthly, adding `monthly` at each month end.
    Returns a DataFrame indexed by month number (0..years*12) with 'put_in' and 'value'."""
    m_rate = (1 + yearly_rate) ** (1 / 12) - 1
    value, put_in, rows = float(start), float(start), [(0, start, start)]
    for m in range(1, int(years * 12) + 1):
        value = value * (1 + m_rate) + monthly
        put_in += monthly
        rows.append((m, put_in, value))
    return pd.DataFrame(rows, columns=["month", "put_in", "value"]).set_index("month")


def plan_by_year(plan, bench_plan=None):
    """Year-end snapshot of a monthly plan: money put in so far, value, gain (and the benchmark's value)."""
    y = plan.groupby(plan.index.year).last()
    y["gain"] = y["value"] - y["put_in"]
    if bench_plan is not None:
        y["bench_value"] = bench_plan.groupby(bench_plan.index.year).last()["value"]
    y.index.name = "year"
    return y
