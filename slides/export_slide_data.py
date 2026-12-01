"""
export_slide_data.py - computes every number the slide deck shows and saves it to slides/slide_data.json.

    python slides/export_slide_data.py      (then: node slides/build_slides.js)

Same functions and same US-dollar data as the notebook, the report and the dashboard,
so the slides can never disagree with them.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import analysis as A  # noqa: E402

prices, r, r_local, clean_log, outliers = A.load_clean()
F = A.findings(r, r_local)
S = A.stock_summary(r)
K, TK, B = F["kpi"], F["tech_kpi"], F["betas"]
stocks = F["stocks"]
eq, iv, spx, ksp = K.loc["Equal weight"], K.loc["Inverse volatility"], K.loc["S&P 500"], K.loc["KOSPI"]
kt, ut = TK.iloc[0], TK.iloc[1]
fx = A.load_fx()


def month_end(series):
    """Month-end values, so a 5-year line chart has ~60 points instead of ~1,300."""
    m = series.resample("ME").last()
    return [round(float(v), 1) for v in m.values], [d.strftime("%b %y") for d in m.index]


money = {name: month_end(1000 * A.growth_of(x)) for name, x in
         (("Equal-weight portfolio", F["port_eq"]), ("S&P 500", r["^GSPC"]), ("KOSPI", r["^KS11"]))}
roll = {name: month_end(100 * A.rolling_vol(x).dropna()) for name, x in
        (("Equal-weight portfolio", F["port_eq"]), ("S&P 500", r["^GSPC"]), ("KOSPI", r["^KS11"]))}

order = S.loc[stocks].sort_values("total return", ascending=False).index
SHORT = {"005930.KS": "Memory chips, phones, TVs", "000660.KS": "Memory chips for AI servers",
         "035420.KS": "Korea's top search portal", "105560.KS": "One of Korea's biggest banks",
         "AAPL": "iPhone, Mac, services", "NVDA": "Chips that power AI", "MSFT": "Windows, Office, cloud",
         "JPM": "Largest US bank", "XOM": "Oil and gas"}
ep = A.drawdown_episode(A.growth_of(F["port_eq"]))
data = {
    "period": {"start": str(F["start"]), "end": str(F["end"]), "days": F["days"],
               "fx_start": round(float(fx.loc[prices.index[0]:].iloc[0])),
               "fx_end": round(float(fx.loc[:prices.index[-1]].iloc[-1]))},
    "risk_free": A.RISK_FREE,
    "clean_steps": len(clean_log), "outliers": len(outliers),
    "stocks": [{"ticker": t, "name": A.name(t), "market": A.STOCKS[t][2], "sector": A.STOCKS[t][1],
                "total": round(float(S.loc[t, "total return"]), 4), "cagr": round(float(S.loc[t, "annual return"]), 4),
                "vol": round(float(S.loc[t, "volatility"]), 4), "mdd": round(float(S.loc[t, "max drawdown"]), 4),
                "sharpe": round(float(S.loc[t, "sharpe"]), 2), "beta": round(float(B.loc[t, "beta"]), 2),
                "beta_spx": round(float(F["betas_vs_spx"].loc[t, "beta"]), 2),
                "k1000": round(1000 * (1 + float(S.loc[t, "total return"]))), "what": SHORT[t]} for t in order],
    "port_dd": {"depth": round(float(ep["depth"]), 4), "peak": ep["peak"].strftime("%b %Y"),
                "trough": ep["trough"].strftime("%b %Y"),
                "recovery": ep["recovery"].strftime("%b %Y") if ep["recovery"] is not None else None},
    "kpi": {name: {"cagr": round(float(row["Annual return"]), 4), "vol": round(float(row["Volatility"]), 4),
                   "sharpe": round(float(row["Sharpe"]), 2), "mdd": round(float(row["Max drawdown"]), 4),
                   "k1000": round(float(row["$1,000 becomes"]))}
            for name, row in (("eq", eq), ("iv", iv), ("spx", spx), ("kospi", ksp))},
    "tech": {"kr": round(float(kt["$1,000 becomes"])), "us": round(float(ut["$1,000 becomes"])),
             "kr_vol": round(float(kt["Volatility"]), 4), "us_vol": round(float(ut["Volatility"]), 4)},
    "corr": {"kr": round(float(F["corr_within_kr"]), 2), "us": round(float(F["corr_within_us"]), 2),
             "kr_us": round(float(F["corr_kr_us"]), 2)},
    "only": {"kr_vol": round(float(F["only_kr"]["Volatility"]), 4), "us_vol": round(float(F["only_us"]["Volatility"]), 4),
             "kr_cagr": round(float(F["only_kr"]["Annual return"]), 4),
             "us_cagr": round(float(F["only_us"]["Annual return"]), 4)},
    "shift": {"from": A.name(F["most_vol"]), "to": A.name(F["least_vol"]),
              "vol": round(float(F["shift_kpi"]["Volatility"]), 4), "cagr": round(float(F["shift_kpi"]["Annual return"]), 4)},
    "beta_stable": int((F["train_test"]["R2 test"] > 0.3).sum()),
    "events": [{"date": d, "label": lbl, "kospi": round(float(r_local.loc[d, "^KS11"]), 4),
                "spx": round(float(r_local.loc[d, "^GSPC"]), 4), "nvda": round(float(r_local.loc[d, "NVDA"]), 4)}
               for d, lbl in (("2022-06-13", "S&P 500 enters bear market"),
                              ("2024-08-05", "Yen carry-trade sell-off"),
                              ("2025-01-27", "DeepSeek AI sell-off"),
                              ("2025-04-03", "US tariff shock"),
                              ("2026-07-28", "KOSPI 'Black Tuesday'"),
                              ("2026-07-31", "KOSPI record one-day gain"))],
    "money": {k: v[0] for k, v in money.items()}, "money_labels": money["S&P 500"][1],
    "roll": {k: v[0] for k, v in roll.items()}, "roll_labels": roll["S&P 500"][1],
    "recs": [{"title": t, "detail": d} for t, d in A.recommendations(F)],
}
out = Path(__file__).parent / "slide_data.json"
out.write_text(json.dumps(data, indent=1), encoding="utf-8")
print("wrote", out)
