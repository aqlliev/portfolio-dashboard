"""
build_docs.py - builds the report and the slide deck from the real data.

    python build_docs.py

Writes report/report.md + report/report.pdf and slides/slides.md + slides/slides.pdf.
Every number is computed by analysis.py at build time (nothing typed in by hand).
Charts come from report/figures/, which the notebook creates. Run the notebook first.
"""
from pathlib import Path

import pandas as pd
from fpdf import FPDF

import analysis as A

ROOT = Path(__file__).parent
FIG = ROOT / "report" / "figures"
TEAM = "Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov"
TITLE = "Korea vs US tech since COVID: what would a 5-year portfolio have done?"
COURSE = "Programming for Business Analytics (400244-001), instructor Otabek Juraev"


# ---------------------------------------------------------------------------
# 1. Compute everything
# ---------------------------------------------------------------------------
prices, r, clean_log, outliers = A.load_clean()
F = A.findings(r)
S = A.stock_summary(r)                       # stocks AND indices
K, TK, B = F["kpi"], F["tech_kpi"], F["betas"]
stocks = F["stocks"]
best, worst = S.loc[stocks, "total return"].idxmax(), S.loc[stocks, "total return"].idxmin()
most_vol, least_vol = F["most_vol"], F["least_vol"]
eq, spx, ksp = K.loc["Equal weight"], K.loc["S&P 500"], K.loc["KOSPI"]
kt, ut = TK.iloc[0], TK.iloc[1]
tech_winner = "US tech" if ut["$1,000 becomes"] > kt["$1,000 becomes"] else "Korean tech"
hb, lb = B["beta"].idxmax(), B["beta"].idxmin()
s0 = F["kr"][0]
beat = [t for t in stocks if S.loc[t, "total return"] > S.loc[A.home_benchmark(t), "total return"]]
tt = F["train_test"]
stable = [A.name(t) for t in tt.index if tt.loc[t, "R2 test"] > 0.3]
roll = pd.DataFrame({"KOSPI": A.rolling_vol(r["^KS11"]), "S&P 500": A.rolling_vol(r["^GSPC"])}).dropna()
recs = A.recommendations(F)
pct = lambda x: f"{x:.1%}"


def money(x):
    return f"${x:,.0f}"


def table_stocks():
    t = S.loc[stocks].sort_values("total return", ascending=False)
    rows = [[A.name(i), t.loc[i, "market"], t.loc[i, "sector"], f"{t.loc[i, 'total return']:+.0%}",
             pct(t.loc[i, "annual return"]), pct(t.loc[i, "volatility"]), f"{t.loc[i, 'sharpe']:.2f}",
             pct(t.loc[i, "max drawdown"]), f"{B.loc[i, 'beta']:.2f}"] for i in t.index]
    for bm in ["^GSPC", "^KS11"]:
        rows.append([A.name(bm), "index", "-", f"{S.loc[bm, 'total return']:+.0%}", pct(S.loc[bm, "annual return"]),
                     pct(S.loc[bm, "volatility"]), f"{S.loc[bm, 'sharpe']:.2f}", pct(S.loc[bm, "max drawdown"]), "1.00"])
    return ["Stock", "Mkt", "Sector", "5y total", "CAGR", "Vol", "Sharpe", "Max DD", "Beta"], rows


def table_kpi():
    rows = [[n, pct(K.loc[n, "Annual return"]), pct(K.loc[n, "Volatility"]), f"{K.loc[n, 'Sharpe']:.2f}",
             pct(K.loc[n, "Max drawdown"]), money(K.loc[n, "$1,000 becomes"])] for n in K.index]
    return ["Portfolio / index", "CAGR", "Volatility", "Sharpe", "Max drawdown", "$1,000 becomes"], rows


def table_clean():
    rows = [[str(i + 1), row["step"], row["reason"], str(row["rows before"]), str(row["rows after"])]
            for i, row in clean_log.iterrows()]
    return ["#", "Step", "Reason", "Before", "After"], rows


# ---------------------------------------------------------------------------
# 2. Report content as a list of blocks (rendered to both Markdown and PDF)
# ---------------------------------------------------------------------------
report = [
    ("title", TITLE),
    ("p", f"Team 6, Python Panthers: {TEAM}. {COURSE}."),
    ("p", f"Data: Yahoo Finance daily adjusted prices, {F['start']} to {F['end']} ({F['days']} trading days). "
          "Educational analysis of historical data, not investment advice."),

    ("h", "1. Business question"),
    ("p", "We act as junior analysts at an investment advisory firm. A client asks how a mix of Korean and US stocks "
          "would have performed over the last five years, and how risky it was. Our story compares Korean tech "
          "(Samsung Electronics, SK Hynix, Naver) with US tech (Apple, Nvidia, Microsoft), and adds KB Financial, "
          "JPMorgan Chase and Exxon Mobil for sector diversification: 9 stocks, 3 sectors, 2 markets, benchmarked "
          "against the S&P 500 and KOSPI. We answer: (1) performance vs the benchmark, (2) volatility and maximum "
          "drawdown, (3) correlation and diversification, (4) an equal-weight portfolio vs the benchmark, and "
          "(5) when risk rose. The required model is beta, estimated by linear regression."),
    ("p", f"Assumptions: risk-free rate {A.RISK_FREE:.0%} per year; {A.TRADING_DAYS} trading days per year; returns in "
          "local currency (KRW for Korean stocks, USD for US stocks, no currency conversion); daily rebalancing; "
          "no fees or taxes."),

    ("h", "2. Data and cleaning"),
    ("p", f"We downloaded {len(A.STOCKS)} stocks and 2 indices with yfinance and saved them to data/prices.csv, so the "
          "analysis still runs if the download fails. Korean and US markets have different holidays, and the latest "
          "row was incomplete, so we cleaned the data in eight logged steps. We also melted the wide price table "
          "into long format and merged a sector table (to group by market and sector), and resampled to monthly "
          "returns for the time-based analysis."),
    ("table", table_clean()),
    ("p", f"Outlier check: {len(outliers)} daily moves larger than 25% were flagged. In each case the home index also "
          "moved strongly that day, so these were real market-wide moves and we kept them. Deleting them would "
          "understate risk. One data-quality note: Yahoo reports an identical SK Hynix price on 15-17 March 2022 "
          "although KOSPI moved, probably a provider glitch affecting two daily returns."),

    ("h", "3. Q1: Performance over five years"),
    ("img", "01_growth_lines.png", f"Growth of $1,000 per stock (log scale). {A.name(best)} turned $1,000 into "
            f"{money(1000 * (1 + S.loc[best, 'total return']))}; {A.name(worst)} shrank it to "
            f"{money(1000 * (1 + S.loc[worst, 'total return']))}."),
    ("p", f"{len(beat)} of {len(stocks)} stocks beat their home index. The headline comparison: $1,000 in an equal-weight "
          f"Korean tech basket became {money(kt['$1,000 becomes'])} (volatility {pct(kt['Volatility'])}), while US tech "
          f"became {money(ut['$1,000 becomes'])} (volatility {pct(ut['Volatility'])}). {tech_winner} came out ahead, "
          f"but the spread inside Korea was huge: {A.name(best)} returned {S.loc[best, 'total return']:+.0%} while "
          f"{A.name(worst)} returned {S.loc[worst, 'total return']:+.0%}."),
    ("table", table_stocks()),

    ("h", "4. Q2: Volatility and maximum drawdown"),
    ("p", f"Volatility is the annualised standard deviation of daily returns. Maximum drawdown is the largest fall from "
          f"a previous peak, computed with a function we wrote ourselves (it walks through the series once, keeping "
          f"the running peak). {A.name(most_vol)} was the most volatile stock ({pct(S.loc[most_vol, 'volatility'])} a "
          f"year, worst drawdown {pct(S.loc[most_vol, 'max drawdown'])}); {A.name(least_vol)} was the calmest "
          f"({pct(S.loc[least_vol, 'volatility'])}). The S&P 500's volatility was {pct(spx['Volatility'])}."),
    ("img", "04_vol_drawdown_bar.png", "Annual volatility and maximum drawdown per stock."),
    ("img", "07_drawdown_area.png", f"Drawdown of the equal-weight portfolio vs the S&P 500. Worst portfolio drawdown: "
            f"{pct(eq['Max drawdown'])} vs {pct(spx['Max drawdown'])}."),

    ("h", "5. Q3: How closely do the stocks move together?"),
    ("img", "08_correlation_heatmap.png", "Correlation of daily returns."),
    ("p", f"Stocks move mostly with their own market: average correlation is {F['corr_within_kr']:.2f} among Korean stocks "
          f"and {F['corr_within_us']:.2f} among US stocks, but only {F['corr_kr_us']:.2f} across the two markets. Part of "
          "this is real (different economies, currencies, investors) and part is time zones: Seoul closes before New "
          "York opens, so Korea reacts to US news the next day. For a client, the low cross-market correlation means "
          "Korean and US stocks rarely fall on the same day, which makes a mixed portfolio smoother."),

    ("h", "6. Q4: Equal-weight portfolio vs the benchmark"),
    ("img", "09_money_chart.png", f"$1,000 invested five years ago: equal-weight portfolio {money(eq['$1,000 becomes'])}, "
            f"S&P 500 {money(spx['$1,000 becomes'])}, KOSPI {money(ksp['$1,000 becomes'])}."),
    ("table", table_kpi()),
    ("p", f"The equal-weight portfolio returned {pct(eq['Annual return'])} a year with {pct(eq['Volatility'])} volatility, "
          f"a Sharpe ratio of {eq['Sharpe']:.2f} against {spx['Sharpe']:.2f} for the S&P 500. Its volatility was close to "
          f"the S&P 500's even though most individual stocks were far more volatile. That is diversification at work. "
          "The inverse-volatility rule (stretch goal) gives calmer stocks more weight."),

    ("h", "7. Required model: beta"),
    ("p", "Beta is the slope of a linear regression (scikit-learn LinearRegression) of a stock's daily returns on its "
          "benchmark's daily returns. A beta of 1.5 means that when the market moved 1%, the stock tended to move about "
          f"1.5%. We regress Korean stocks on KOSPI and US stocks on the S&P 500. {A.name(hb)} has the highest beta "
          f"({B.loc[hb, 'beta']:.2f}); {A.name(lb)} the lowest ({B.loc[lb, 'beta']:.2f})."),
    ("img", "11_beta.png", f"Left: beta of each stock (red = moves more than the market). Right: {A.name(hb)}'s daily "
            "returns against its index, with the fitted regression line."),
    ("p", f"Why the home index matters: {A.name(s0)}'s beta is {B.loc[s0, 'beta']:.2f} against KOSPI but only "
          f"{F['betas_vs_spx'].loc[s0, 'beta']:.2f} against the S&P 500 on the same calendar date, because the two "
          f"markets are not open at the same time. Train/test check: fitting beta on the first 80% of days, the line "
          f"still explained more than 30% of daily moves in the last 20% for {len(stable)} of {len(tt)} stocks "
          f"({', '.join(stable)}). For the others, the link to the market changed in the final year, so a single beta "
          "should be used with caution."),

    ("h", "8. Q5 (extra credit): When did risk rise?"),
    ("img", "13_rolling_vol.png", f"60-day rolling volatility. KOSPI peaked at {roll['KOSPI'].max():.0%} "
            f"({roll['KOSPI'].idxmax().date()}); S&P 500 at {roll['S&P 500'].max():.0%} ({roll['S&P 500'].idxmax().date()})."),
    ("p", "We matched risk spikes to well-documented events and checked each date against our own data: the June 2022 "
          "bear market and the Fed's 0.75-point hike, the August 5, 2024 yen carry-trade sell-off (KOSPI "
          f"{r.loc['2024-08-05', '^KS11']:+.1%} that day), the January 27, 2025 DeepSeek sell-off (Nvidia "
          f"{r.loc['2025-01-27', 'NVDA']:+.1%}), and the April 2025 US tariff shock (S&P 500 "
          f"{r.loc['2025-04-03', '^GSPC']:+.1%} on April 3, {r.loc['2025-04-09', '^GSPC']:+.1%} on the April 9 pause). "
          "The largest spikes in 2026 are not yet matched to a verified event. We mark them 'to verify' rather "
          "than guess."),

    ("h", "9. Recommendations"),
    ("bullets", [f"{t}: {d}" for t, d in recs]),
    ("p", "Estimates use the past five years and assume daily rebalancing without costs. Past performance does not "
          "guarantee future results. Educational analysis, not investment advice."),

    ("h", "10. Limitations"),
    ("bullets", ["Local-currency returns: a US investor in Korean stocks would also have carried KRW/USD risk.",
                 "Hindsight bias: the nine stocks are large, well-known companies today.",
                 "Five years is roughly one market cycle; beta and correlation change over time.",
                 "No fees, taxes or slippage; daily rebalancing is a simplification."]),
]


# ---------------------------------------------------------------------------
# 3. Slide content: (title, bullets, image or None)
# ---------------------------------------------------------------------------
slides = [
    (TITLE, [f"Team 6, Python Panthers: {TEAM}", COURSE,
             f"Data: Yahoo Finance, {F['start']} to {F['end']}", "Educational analysis, not investment advice"], None),
    ("The client's question", ["We are junior analysts at an investment advisory firm",
                               "Client: \"How would a mix of Korean and US stocks have done over 5 years, and how risky was it?\"",
                               "9 stocks, 3 sectors (Tech, Finance, Energy), 2 markets, benchmarks S&P 500 and KOSPI",
                               f"Assumptions: risk-free {A.RISK_FREE:.0%}, {A.TRADING_DAYS} days/yr, local currency"], None),
    ("Data and cleaning: 8 logged steps", [f"{len(prices)} clean trading days after aligning KR and US calendars",
                                          "Forward-fill gaps of 3 days or less (different holidays), drop incomplete last row",
                                          f"{len(outliers)} moves > 25% flagged and kept (whole market moved)",
                                          "Melt + merge with a sector table; monthly resample"], None),
    ("Q1: Korea vs US tech", [f"KR tech basket: $1,000 -> {money(kt['$1,000 becomes'])}",
                              f"US tech basket: $1,000 -> {money(ut['$1,000 becomes'])}",
                              f"Best: {A.name(best)} {S.loc[best, 'total return']:+.0%}, worst: {A.name(worst)} "
                              f"{S.loc[worst, 'total return']:+.0%}"], "01_growth_lines.png"),
    ("Q2: Who was most volatile?", [f"{A.name(most_vol)}: {pct(S.loc[most_vol, 'volatility'])} volatility, "
                                    f"max drawdown {pct(S.loc[most_vol, 'max drawdown'])}",
                                    f"Calmest: {A.name(least_vol)} ({pct(S.loc[least_vol, 'volatility'])})",
                                    "Max drawdown: our own hand-written function"], "04_vol_drawdown_bar.png"),
    ("Q3: Correlation and diversification", [f"Within Korea {F['corr_within_kr']:.2f}, within US {F['corr_within_us']:.2f}",
                                             f"Korea vs US only {F['corr_kr_us']:.2f}: rarely fall on the same day",
                                             "Partly time zones: Seoul closes before New York opens"],
     "08_correlation_heatmap.png"),
    ("Q4: The money chart", [f"Equal-weight portfolio: $1,000 -> {money(eq['$1,000 becomes'])}",
                             f"S&P 500: {money(spx['$1,000 becomes'])}, KOSPI: {money(ksp['$1,000 becomes'])}",
                             f"Sharpe {eq['Sharpe']:.2f} vs {spx['Sharpe']:.2f} (S&P 500)"], "09_money_chart.png"),
    ("Beta: who moves harder than the market?", [f"{A.name(hb)}: beta {B.loc[hb, 'beta']:.2f} -> moves ~{B.loc[hb, 'beta']:.1f}% "
                                                 "when the market moves 1%",
                                                 f"{A.name(lb)}: beta {B.loc[lb, 'beta']:.2f} (dampens the market)",
                                                 "Linear regression of daily returns on the home index"], "11_beta.png"),
    ("Why the home index matters", [f"{A.name(s0)}: beta {B.loc[s0, 'beta']:.2f} vs KOSPI, "
                                    f"{F['betas_vs_spx'].loc[s0, 'beta']:.2f} vs S&P 500",
                                    "Different trading hours make same-day comparison misleading",
                                    f"Train/test (80/20): beta held up for {len(stable)} of {len(tt)} stocks"],
     "12_beta_timezone.png"),
    ("Q5: When did risk rise?", ["Verified: June 2022 Fed hike, Aug 2024 yen carry unwind, Apr 2025 tariff shock",
                                 "2026 spikes: marked 'to verify', not guessed"], "13_rolling_vol.png"),
    ("Recommendations", [f"{t}: {d}" for t, d in recs[:3]], None),
    ("Live demo and conclusion", ["Streamlit dashboard: pick stocks, weights, dates, benchmark",
                                  f"Answer: {tech_winner} won, but a KR + US mix beat both baskets "
                                  f"({money(eq['$1,000 becomes'])}) with lower risk",
                                  "Diversify across markets, cap high-beta names",
                                  "Educational analysis, not investment advice"], None),
]


# ---------------------------------------------------------------------------
# 4. Renderers
# ---------------------------------------------------------------------------
def latin(text):
    """The built-in PDF fonts only know Latin-1, so swap a few special characters."""
    for a, b in {"→": "->", "−": "-", "–": "-", "—": "-", "’": "'", "“": '"',
                 "”": '"', "≤": "<=", "²": "2", "β": "beta"}.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def to_markdown(blocks, img_prefix):
    out = []
    for b in blocks:
        kind = b[0]
        if kind == "title":
            out.append(f"# {b[1]}\n")
        elif kind == "h":
            out.append(f"\n## {b[1]}\n")
        elif kind == "p":
            out.append(b[1] + "\n")
        elif kind == "bullets":
            out.append("\n".join(f"- {x}" for x in b[1]) + "\n")
        elif kind == "img":
            out.append(f"![{b[2]}]({img_prefix}{b[1]})\n\n*{b[2]}*\n")
        elif kind == "table":
            head, rows = b[1]
            out.append("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
            out += ["| " + " | ".join(r) + " |" for r in rows]
            out.append("")
    return "\n".join(out)


class Report(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 8, f"Team 6 Python Panthers  |  page {self.page_no()}", align="C")


def report_pdf(blocks, path):
    pdf = Report(format="A4")
    pdf.set_margins(16, 14, 16)
    pdf.set_auto_page_break(True, margin=16)
    pdf.add_page()
    for b in blocks:
        kind = b[0]
        if kind == "title":
            pdf.set_font("Helvetica", "B", 15)
            pdf.multi_cell(0, 7, latin(b[1]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        elif kind == "h":
            if pdf.get_y() > 215:             # don't leave a heading alone at the bottom of a page
                pdf.add_page()
            pdf.ln(2)
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(20, 60, 120)
            pdf.multi_cell(0, 6, latin(b[1]), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
        elif kind == "p":
            pdf.set_font("Helvetica", "", 9.5)
            pdf.multi_cell(0, 4.6, latin(b[1]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        elif kind == "bullets":
            pdf.set_font("Helvetica", "", 9.5)
            for x in b[1]:
                pdf.multi_cell(0, 4.6, latin("- " + x), new_x="LMARGIN", new_y="NEXT")
                pdf.ln(0.8)
        elif kind == "img":
            img = FIG / b[1]
            if img.exists():
                w = 110 if "heatmap" in b[1] else 150      # square charts smaller
                if pdf.get_y() > 190:
                    pdf.add_page()
                pdf.image(str(img), x=(210 - w) / 2, w=w)
            pdf.set_font("Helvetica", "I", 8.5)
            pdf.multi_cell(0, 4.2, latin("Figure: " + b[2]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)
        elif kind == "table":
            head, rows = b[1]
            pdf.set_font("Helvetica", "", 7.5)
            widths = (6, 40, 80, 14, 14) if head[0] == "#" else None   # cleaning log: wide reason column
            with pdf.table(text_align="LEFT", line_height=3.8, first_row_as_headings=True,
                           col_widths=widths) as t:
                for row in [head] + rows:
                    rr = t.row()
                    for cell in row:
                        rr.cell(latin(cell))
            pdf.ln(2)
    pdf.output(str(path))
    return pdf.page_no()


def slides_markdown(slides):
    out = []
    for i, (title, bullets, img) in enumerate(slides, 1):
        out.append(f"## Slide {i}: {title}\n")
        out += [f"- {b}" for b in bullets]
        if img:
            out.append(f"\n![{title}](../report/figures/{img})")
        out.append("\n---\n")
    return "\n".join(out)


def slides_pdf(slides, path):
    pdf = FPDF(orientation="L", unit="mm", format=(190.5, 338.7))   # 16:9
    pdf.set_auto_page_break(False)
    for i, (title, bullets, img) in enumerate(slides, 1):
        pdf.add_page()
        pdf.set_fill_color(20, 40, 80)
        pdf.rect(0, 0, 338.7, 24, "F")
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 20 if i > 1 else 17)
        pdf.set_xy(12, 6)
        pdf.cell(0, 12, latin(title))
        pdf.set_text_color(25, 25, 25)
        text_w = 130 if img else 300
        pdf.set_xy(14, 36)
        pdf.set_font("Helvetica", "", 14 if img else 17)
        for b in bullets:
            pdf.set_x(14)
            pdf.multi_cell(text_w, 7.5 if img else 9, latin("- " + b), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        if img and (FIG / img).exists():
            pdf.image(str(FIG / img), x=150, y=32, w=180)
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(120, 120, 120)
        pdf.set_xy(12, 180)
        pdf.cell(0, 6, f"Team 6 Python Panthers  |  {i}/{len(slides)}")
    pdf.output(str(path))
    return len(slides)


if __name__ == "__main__":
    missing = [b[1] for b in report if b[0] == "img" and not (FIG / b[1]).exists()]
    if missing:
        print("Missing charts (run notebook/analysis.ipynb first):", missing)
    (ROOT / "report").mkdir(exist_ok=True)
    (ROOT / "slides").mkdir(exist_ok=True)
    (ROOT / "report" / "report.md").write_text(to_markdown(report, "figures/"), encoding="utf-8")
    pages = report_pdf(report, ROOT / "report" / "report.pdf")
    (ROOT / "slides" / "slides.md").write_text(
        f"# Slide outline (12-minute talk)\n\n" + slides_markdown(slides), encoding="utf-8")
    n = slides_pdf(slides, ROOT / "slides" / "slides.pdf")
    print(f"report/report.pdf: {pages} pages | slides/slides.pdf: {n} slides")
