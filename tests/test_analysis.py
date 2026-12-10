"""Unit tests for analysis.py financial calculations and ui.py helpers."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

import analysis as A  # noqa: E402
import ui  # noqa: E402


def test_normalise_weights_handles_zero_and_negatives():
    cols = ["A", "B", "C"]
    w = A.normalise({"A": 2, "B": -5, "C": 6}, cols)
    assert pytest.approx(w.sum()) == 1.0
    assert w["B"] == 0.0
    assert pytest.approx(w["A"]) == 0.25
    assert pytest.approx(w["C"]) == 0.75

    w_zero = A.normalise({"A": 0, "B": 0, "C": 0}, cols)
    assert np.allclose(w_zero.values, [1 / 3, 1 / 3, 1 / 3])


def test_max_drawdown_and_episode():
    idx = pd.date_range("2024-01-01", periods=6, freq="B")
    vals = pd.Series([100.0, 120.0, 90.0, 60.0, 110.0, 125.0], index=idx)
    assert pytest.approx(A.max_drawdown(vals)) == -0.5
    ep = A.drawdown_episode(vals)
    assert pytest.approx(ep["depth"]) == -0.5
    assert ep["peak"] == idx[1]
    assert ep["trough"] == idx[3]
    assert ep["recovery"] == idx[5]

    rising = pd.Series([1.0, 2.0, 3.0], index=idx[:3])
    assert A.max_drawdown(rising) == 0.0
    assert pd.isna(A.max_drawdown(pd.Series(dtype=float)))


def test_sortino_uses_textbook_downside_deviation():
    # Constant -1% every day: old r[r < 0].std() was 0 -> NaN; textbook downside dev is 0.01 * sqrt(252)
    r_neg = pd.Series([-0.01] * 252)
    expected_downside = 0.01 * np.sqrt(A.TRADING_DAYS)
    expected_sortino = (A.annual_return(r_neg) - A.RISK_FREE) / expected_downside
    assert pytest.approx(A.sortino(r_neg), rel=1e-6) == expected_sortino

    # All positive returns -> zero downside deviation -> NaN
    r_pos = pd.Series([0.01] * 50)
    assert pd.isna(A.sortino(r_pos))


def test_sharpe_zero_volatility_guard():
    flat = pd.Series([0.0] * 100)
    assert pd.isna(A.sharpe(flat))
    assert pd.isna(A.annual_return(pd.Series(dtype=float)))


def test_inverse_vol_weights_prefers_calmer_asset():
    idx = pd.date_range("2024-01-01", periods=200, freq="B")
    rng = np.random.default_rng(42)
    df = pd.DataFrame({"calm": rng.normal(0, 0.005, 200), "wild": rng.normal(0, 0.03, 200)}, index=idx)
    w = A.inverse_vol_weights(df)
    assert pytest.approx(w.sum()) == 1.0
    assert w["calm"] > w["wild"]


def test_carino_contributions_sum_exactly_to_total_return():
    idx = pd.date_range("2024-01-01", periods=250, freq="B")
    rng = np.random.default_rng(7)
    r = pd.DataFrame({
        "A": rng.normal(0.0015, 0.025, 250),
        "B": rng.normal(-0.0004, 0.015, 250),
        "C": rng.normal(0.0008, 0.018, 250),
    }, index=idx)
    w = {"A": 0.5, "B": 0.2, "C": 0.3}
    port = A.portfolio_returns(r, w)
    total_r = float(A.growth_of(port).iloc[-1] - 1)
    c = A.contributions(r, w)
    assert pytest.approx(float(c.sum()), abs=1e-10) == total_r

    # Also verify exactness in an all-negative scenario
    r_down = pd.DataFrame({"A": [-0.01] * 30, "B": [-0.005] * 30}, index=idx[:30])
    port_down = A.portfolio_returns(r_down, {"A": 0.5, "B": 0.5})
    assert pytest.approx(float(A.contributions(r_down, {"A": 0.5, "B": 0.5}).sum()), abs=1e-10) == float(
        A.growth_of(port_down).iloc[-1] - 1
    )


def test_beta_linear_regression():
    idx = pd.date_range("2024-01-01", periods=100, freq="B")
    bench = pd.Series(np.linspace(-0.02, 0.02, 100), index=idx)
    stock = 0.001 + 1.75 * bench
    b, alpha, r2 = A.beta(stock, bench)
    assert pytest.approx(b, abs=1e-8) == 1.75
    assert pytest.approx(alpha, abs=1e-8) == 0.001
    assert pytest.approx(r2, abs=1e-8) == 1.0


def test_convert_prices_usd_krw_local():
    idx = pd.date_range("2024-01-01", periods=3, freq="B")
    px = pd.DataFrame({"005930.KS": [100000.0, 100000.0, 100000.0], "AAPL": [100.0, 100.0, 100.0]}, index=idx)
    fx = pd.Series([1000.0, 1250.0, 1000.0], index=idx)

    usd = A.convert_prices(px, fx, "USD")
    assert list(usd["005930.KS"]) == [100.0, 80.0, 100.0]
    assert list(usd["AAPL"]) == [100.0, 100.0, 100.0]

    krw = A.convert_prices(px, fx, "KRW")
    assert list(krw["005930.KS"]) == [100000.0, 100000.0, 100000.0]
    assert list(krw["AAPL"]) == [100000.0, 125000.0, 100000.0]

    loc = A.convert_prices(px, fx, "Local")
    assert loc.equals(px)


def test_clean_real_dataset_and_holiday_fill():
    raw = A.get_prices()
    px, log, outliers = A.clean(raw)
    assert not px.isna().any().any()
    assert len(log) == 8
    assert len(px) > 1000
    assert set(A.STOCKS).issubset(px.columns)


def test_ui_formatting_helpers():
    assert ui.money(10_000, "$") == "$10K"
    assert ui.money(33_460_000, "₩") == "₩33.5M"
    assert ui.money(10_000, "$", compact=False) == "$10,000"
    assert ui.article_for_pct(0.111) == "an"
    assert ui.article_for_pct(0.082) == "an"
    assert ui.article_for_pct(0.184) == "an"
    assert ui.article_for_pct(0.25) == "a"


def test_market_heatmap_html_and_offline_fallback():
    idx = pd.date_range("2024-01-01", periods=3, freq="B")
    fb = pd.DataFrame({"AAPL": [100.0, 102.0, 105.0], "005930.KS": [70000.0, 71000.0, 69000.0]}, index=idx)
    quotes, _, _ = A.fetch_live_quotes(tickers=["INVALID_TICKER_XYZ"], fallback_prices=fb, timeout=1)
    assert quotes == []

    sample = [
        {"ticker": "NVDA", "name": "Nvidia", "market": "US", "kind": "Stock", "price": 156.67, "change_pct": 0.027, "currency": "USD"},
        {"ticker": "005930.KS", "name": "Samsung Electronics", "market": "KR", "kind": "Stock", "price": 195500.0, "change_pct": -0.012, "currency": "KRW"},
    ]
    html_global = ui.market_heatmap_html(sample, True, "16:00", is_korean_conv=False)
    assert "Market heatmap" in html_global
    assert "$156.67" in html_global
    assert "₩195,500" in html_global
    assert "Green = up, red = down" in html_global

    html_kr = ui.market_heatmap_html(sample, False, "16:00", is_korean_conv=True)
    assert "Red = up, blue = down" in html_kr
    assert "Latest close" in html_kr


def _real_portfolio(stocks=None):
    px = A.load_clean("USD")[0]
    r = A.daily_returns(px)
    stocks = stocks or [t for t in A.STOCKS if t in r.columns]
    w = A.equal_weights(stocks)
    return A.portfolio_returns(r[stocks], w), r, stocks, w


def test_key_numbers_match_headline_results():
    port, r, stocks, w = _real_portfolio()
    nums = {lab: (val, note) for lab, val, note in A.key_numbers(port, r["^GSPC"], r[stocks], w)}
    assert nums["$1,000 became"][0] == "$3,229"
    assert nums["Growth a year"][0] == "25.6%"
    assert nums["Worst fall"][0] == "-33.9%"


def test_faq_rules_pick_the_right_branch():
    port, r, stocks, w = _real_portfolio()
    answers = dict(A.faq(port, r["^GSPC"], "S&P 500", r[stocks], w))
    assert answers["Did the portfolio beat the S&P 500?"].startswith("Yes")
    assert "Jun 2023" in answers["What was the worst fall, and how long did it take to recover?"]

    # A steadily falling portfolio must say "No" and "not yet recovered"
    idx = pd.date_range("2024-01-01", periods=120, freq="B")
    down = pd.DataFrame({"AAPL": -0.002, "NVDA": -0.001}, index=idx)
    up = pd.Series(0.001, index=idx)
    wd = A.equal_weights(["AAPL", "NVDA"])
    pd_ = A.portfolio_returns(down, wd)
    ans = dict(A.faq(pd_, up, "S&P 500", down, wd))
    assert ans["Did the portfolio beat the S&P 500?"].startswith("No")
    assert "not yet" in ans["What was the worst fall, and how long did it take to recover?"]
    assert "only one market" in ans["Why mix Korean and US stocks?"]


def test_monthly_plan_adds_topups_each_new_month():
    idx = pd.to_datetime(["2024-01-30", "2024-01-31", "2024-02-01", "2024-03-01"])
    plan = A.monthly_plan(pd.Series(0.0, index=idx), start=1000, monthly=100)
    assert plan["put_in"].tolist() == [1000, 1000, 1100, 1200]
    assert plan["value"].iloc[-1] == pytest.approx(1200)


def test_projection_matches_closed_form():
    out = A.projection(start=0, monthly=100, years=1, yearly_rate=0.0)
    assert out["value"].iloc[-1] == pytest.approx(1200)
    one = A.projection(start=1000, monthly=0, years=2, yearly_rate=0.10)
    assert one["value"].iloc[-1] == pytest.approx(1000 * 1.1 ** 2)
