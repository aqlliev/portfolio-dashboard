"""
build_docs.py - builds the written report from the real data.

    python build_docs.py

Writes report/report.md + report/report.pdf (the slide deck is built by slides/build_slides.js).
Every number is computed by analysis.py at build time (nothing typed in by hand).
Charts come from report/figures/, which the notebook creates. Run the notebook first.
Results are in US dollars (Korean prices converted with the daily USD/KRW rate), like the dashboard.
"""
from pathlib import Path

import pandas as pd
from fpdf import FPDF
from PIL import Image

import analysis as A

ROOT = Path(__file__).parent
FIG = ROOT / "report" / "figures"
TEAM = "Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov"
TITLE = "Korea vs US tech since COVID: what would a 5-year portfolio have done?"
COURSE = "Programming for Business Analytics (400244-001), instructor Otabek Juraev"


# ---------------------------------------------------------------------------
# 1. Compute everything
# ---------------------------------------------------------------------------
prices, r, r_local, clean_log, outliers = A.load_clean()
F = A.findings(r, r_local)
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
roll = pd.DataFrame({"KOSPI": A.rolling_vol(r["^KS11"]), "S&P 500": A.rolling_vol(r["^GSPC"])}).dropna()   # same as the notebook chart (USD)
fx = A.load_fx()
fx0, fx1 = fx.loc[prices.index[0]:].iloc[0], fx.loc[:prices.index[-1]].iloc[-1]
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
SOURCES = [
    ("Yahoo Finance via yfinance: daily adjusted close prices and USD/KRW (ticker KRW=X)", "https://finance.yahoo.com"),
    ("Korea Herald, 28 Jul 2026: Kospi plunges 10.8% in 'war-level' shock", "https://mbiz.heraldcorp.com/article/10823181"),
    ("Edaily, 28 Jul 2026: KOSPI closes down 10.84% on 'Black Tuesday'", "https://en.edaily.co.kr/news/eda202607285659/"),
    ("Korea Herald, 31 Jul 2026: Kospi surges record 17.9% in single day", "https://mbiz.heraldcorp.com/article/10827340"),
    ("Korea Times, 31 Jul 2026: KOSPI rockets 18% in record-breaking rally",
     "https://koreatimes.co.kr/economy/20260731/kospi-rockets-18-in-record-breaking-rally"),
    ("Live dashboard", "https://panthers-portfolio-dashboard.streamlit.app/"),
]

report = [
    ("title", TITLE),
    ("p", f"Team 6, Python Panthers: {TEAM}. {COURSE}."),
    ("p", f"Data: Yahoo Finance daily adjusted prices, {F['start']} to {F['end']} ({F['days']} trading days). "
          "All results in US dollars. Educational analysis of historical data, not investment advice."),
    ("kpis", [(money(eq["$1,000 becomes"]), "what $1,000 in the equal-weight portfolio became"),
              (money(spx["$1,000 becomes"]), "the same $1,000 in the S&P 500"),
              (f"{eq['Sharpe']:.2f}", f"Sharpe ratio (S&P 500: {spx['Sharpe']:.2f})"),
              (pct(eq["Max drawdown"]), f"worst fall (S&P 500: {pct(spx['Max drawdown'])})")]),

    ("h", "1. The client's question and our answer"),
    ("p", "We act as junior analysts at an investment advisory firm. A client asks how a mix of Korean and US stocks "
          "would have performed over the last five years, and how risky it was. We compare Korean tech "
          "(Samsung Electronics, SK Hynix, Naver) with US tech (Apple, Nvidia, Microsoft), and add KB Financial, "
          "JPMorgan Chase and Exxon Mobil for sector diversification: 9 stocks, 3 sectors, 2 markets, benchmarked "
          "against the S&P 500 and KOSPI. The short answer:"),
    ("bullets", [
        f"{tech_winner} came out ahead: $1,000 in an equal-weight Korean tech basket became {money(kt['$1,000 becomes'])}, "
        f"in US tech {money(ut['$1,000 becomes'])}.",
        f"Mixing both markets worked better than either alone: the 9-stock equal-weight portfolio turned $1,000 into "
        f"{money(eq['$1,000 becomes'])} ({pct(eq['Annual return'])} a year), against {money(spx['$1,000 becomes'])} "
        f"for the S&P 500, with a similar level of risk ({pct(eq['Volatility'])} vs {pct(spx['Volatility'])} volatility).",
        f"Korean and US stocks barely move together on the same day (correlation {F['corr_kr_us']:.2f}), which is why "
        "the mix was smooth even though most single stocks were very volatile.",
        f"The ride was not calm: the portfolio fell {pct(eq['Max drawdown'])} at its worst, and single stocks swung far "
        f"more ({A.name(most_vol)}: {pct(S.loc[most_vol, 'volatility'])} a year).",
    ]),
    ("p", f"Assumptions: risk-free rate {A.RISK_FREE:.0%} a year; {A.TRADING_DAYS} trading days a year; daily "
          "rebalancing; no fees or taxes. Returns are in US dollars: Korean prices are converted with the daily "
          f"USD/KRW rate, which moved from {fx0:,.0f} to {fx1:,.0f} won per dollar over the period. Beta uses "
          "local-currency returns, so currency swings do not blur how a stock moves with its own market."),

    ("h", "2. Data and cleaning"),
    ("p", f"We downloaded {len(A.STOCKS)} stocks and 2 indices with yfinance and saved them to data/prices.csv (plus "
          "data/fx_usdkrw.csv for the exchange rate), so the analysis still runs if the download fails. Korean and US "
          "markets have different holidays, and the latest row was incomplete, so we cleaned the data in eight logged "
          "steps. We also melted the wide price table into long format and merged a sector table (to group by market "
          "and sector), and resampled to monthly returns for the time-based analysis."),
    ("table", table_clean()),
    ("p", f"Outlier check: {len(outliers)} daily moves larger than 25% were flagged. In each case the home index also "
          "moved strongly that day, so these were real market-wide moves and we kept them; deleting them would "
          "understate risk. Data-quality note: Yahoo reports an identical SK Hynix price on 15-17 March 2022 although "
          "KOSPI moved, probably a provider glitch affecting two daily returns."),

    ("h", "3. Q1: Performance over five years"),
    ("img", "01_growth_lines.png", f"Growth of $1,000 per stock (log scale, US dollars). {A.name(best)} turned $1,000 "
            f"into {money(1000 * (1 + S.loc[best, 'total return']))}; {A.name(worst)} shrank it to "
            f"{money(1000 * (1 + S.loc[worst, 'total return']))}."),
    ("p", f"{len(beat)} of {len(stocks)} stocks beat their home index. The spread inside Korea was huge: "
          f"{A.name(best)} returned {S.loc[best, 'total return']:+.0%} while {A.name(worst)} returned "
          f"{S.loc[worst, 'total return']:+.0%}. That spread is the first argument for holding several stocks "
          "rather than betting on one."),
    ("table", table_stocks()),

    ("h", "4. Q2: Volatility and maximum drawdown"),
    ("p", f"Volatility is the annualised standard deviation of daily returns. Maximum drawdown is the largest fall from "
          f"a previous peak, computed with a function we wrote ourselves (it walks through the series once, keeping "
          f"the running peak). {A.name(most_vol)} was the most volatile stock ({pct(S.loc[most_vol, 'volatility'])} a "
          f"year, worst drawdown {pct(S.loc[most_vol, 'max drawdown'])}); {A.name(least_vol)} was the calmest "
          f"({pct(S.loc[least_vol, 'volatility'])}). The S&P 500's volatility was {pct(spx['Volatility'])}, and the "
          f"equal-weight portfolio's worst drawdown was {pct(eq['Max drawdown'])} against {pct(spx['Max drawdown'])} "
          "for the S&P 500."),
    ("img", "04_vol_drawdown_bar.png", "Annual volatility and maximum drawdown per stock."),

    ("h", "5. Q3: How closely do the stocks move together?"),
    ("img", "08_correlation_heatmap.png", "Correlation of daily returns (US dollars)."),
    ("p", f"Stocks move mostly with their own market: average correlation is {F['corr_within_kr']:.2f} among Korean stocks "
          f"and {F['corr_within_us']:.2f} among US stocks, but only {F['corr_kr_us']:.2f} across the two markets. Part of "
          "this is real (different economies, currencies, investors) and part is time zones: Seoul closes before New "
          "York opens, so Korea reacts to US news the next day. For the client, the low cross-market correlation means "
          "Korean and US stocks rarely fall on the same day, which makes a mixed portfolio smoother."),

    ("h", "6. Q4: Equal-weight portfolio vs the benchmark"),
    ("img", "09_money_chart.png", f"$1,000 invested five years ago: equal-weight portfolio {money(eq['$1,000 becomes'])}, "
            f"S&P 500 {money(spx['$1,000 becomes'])}, KOSPI {money(ksp['$1,000 becomes'])}."),
    ("table", table_kpi()),
    ("p", f"The equal-weight portfolio returned {pct(eq['Annual return'])} a year with {pct(eq['Volatility'])} volatility, "
          f"a Sharpe ratio of {eq['Sharpe']:.2f} against {spx['Sharpe']:.2f} for the S&P 500. Its volatility stayed close "
          "to the S&P 500's even though most individual stocks were far more volatile: diversification at work. The "
          "inverse-volatility rule (stretch goal) gives calmer stocks more weight and trades some return for less risk."),

    ("h", "7. Required model: beta"),
    ("p", "Beta is the slope of a linear regression (scikit-learn LinearRegression) of a stock's daily returns on its "
          "benchmark's daily returns. A beta of 1.5 means that when the market moved 1%, the stock tended to move about "
          f"1.5%. We regress Korean stocks on KOSPI and US stocks on the S&P 500. {A.name(hb)} has the highest beta "
          f"({B.loc[hb, 'beta']:.2f}); {A.name(lb)} the lowest ({B.loc[lb, 'beta']:.2f})."),
    ("img", "11_beta.png", f"Left: beta of each stock (red = moves more than the market). Right: {A.name(hb)}'s daily "
            "returns against its index, with the fitted regression line."),
    ("p", f"Why the home index matters: {A.name(s0)}'s beta is {B.loc[s0, 'beta']:.2f} against KOSPI but only "
          f"{F['betas_vs_spx'].loc[s0, 'beta']:.2f} against the S&P 500 on the same calendar date, because the two "
          "markets are never open at the same time. Train/test check: fitting beta on the first 80% of days, the line "
          f"still explained more than 30% of daily moves in the last 20% for {len(stable)} of {len(tt)} stocks "
          f"({', '.join(stable)}). For the others the link to the market changed in the final year, so a single beta "
          "should be used with caution."),

    ("h", "8. Q5 (extra credit): When did risk rise?"),
    ("img", "13_rolling_vol.png", f"60-day rolling volatility. KOSPI peaked at {roll['KOSPI'].max():.0%} "
            f"({roll['KOSPI'].idxmax():%d %b %Y}); S&P 500 at {roll['S&P 500'].max():.0%} "
            f"({roll['S&P 500'].idxmax():%d %b %Y})."),
    ("p", "We matched risk spikes to well-documented events and checked each date against our own data (local-currency "
          "returns): the June 2022 bear market and the Fed's 0.75-point hike, the 5 August 2024 yen carry-trade sell-off "
          f"(KOSPI {r_local.loc['2024-08-05', '^KS11']:+.1%} that day), the 27 January 2025 DeepSeek sell-off (Nvidia "
          f"{r_local.loc['2025-01-27', 'NVDA']:+.1%}), and the April 2025 US tariff shock (S&P 500 "
          f"{r_local.loc['2025-04-03', '^GSPC']:+.1%} on 3 April, {r_local.loc['2025-04-09', '^GSPC']:+.1%} on the "
          "9 April pause). The biggest spike of the whole period came in July 2026: KOSPI fell "
          f"{r_local.loc['2026-07-28', '^KS11']:.1%} on 28 July ('Black Tuesday', chip stocks sold on AI peak-out fears) "
          f"and then posted its largest one-day gain on record, {r_local.loc['2026-07-31', '^KS11']:+.1%}, on 31 July. "
          "Our data matches the closing moves reported by the Korea Herald, Edaily and the Korea Times (see Sources)."),

    ("h", "9. The Portfolio Dashboard"),
    ("p", "The Streamlit dashboard lets the client test their own mix: pick stocks (or a quick preset such as Korea only), "
          "choose the benchmark, the period (1 to 5 years or custom), the weighting rule (equal, inverse volatility or "
          "custom sliders) and the currency (US dollar, Korean won or local). Every number updates: KPI cards with "
          "benchmark comparisons, plain-English key insights, a stock board with one card per company, a full "
          "scorecard (Sharpe, Sortino, Calmar, VaR, best and worst day), risk, correlation and beta tabs, a glossary "
          f"and a CSV download. With the default settings, $10,000 grows to {money(10 * eq['$1,000 becomes'])}, the same "
          "result as in this report. Live link: panthers-portfolio-dashboard.streamlit.app"),
    ("img", "16_dashboard_overview.png", "Dashboard overview: KPI cards, insight banner and the bottom tab bar."),

    ("h", "10. Recommendations"),
    ("bullets", [f"{t}: {d}" for t, d in recs]),
    ("p", "Estimates use the past five years and assume daily rebalancing without costs. Past performance does not "
          "guarantee future results. Educational analysis, not investment advice."),

    ("h", "11. Limitations"),
    ("bullets", ["Currency: results are for a US-dollar investor. A Korean investor (in won) would see different numbers; "
                 "the dashboard can switch currency.",
                 "Hindsight bias: the nine stocks are large, well-known companies today.",
                 "Five years is roughly one market cycle; beta and correlation change over time.",
                 "No fees, taxes or slippage; daily rebalancing is a simplification."]),

    ("h", "Sources"),
    ("sources", SOURCES),
]


# ---------------------------------------------------------------------------
# 3. Renderers
# ---------------------------------------------------------------------------
FONT_DIR = ROOT / "assets" / "fonts"          # Inter, the dashboard's font (SIL Open Font License)
INK, MUTED, ACCENT = (24, 24, 27), (82, 82, 91), (37, 125, 224)


def find_inter():
    """Use the Inter font from assets/fonts (same as the dashboard); fall back to Helvetica if it is missing."""
    files = {s: FONT_DIR / f"Inter-{s}.ttf" for s in ("Regular", "Bold", "Italic")}
    return files if all(f.exists() for f in files.values()) else None


def latin(text):
    """The built-in PDF fonts only know Latin-1, so swap a few special characters (fallback only)."""
    for a, b in {"→": "->", "−": "-", "–": "-", "—": "-", "’": "'", "“": '"',
                 "”": '"', "≤": "<=", "²": "2", "β": "beta", "₩": "KRW "}.items():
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
        elif kind == "kpis":
            out.append("\n".join(f"- **{v}** {lbl}" for v, lbl in b[1]) + "\n")
        elif kind == "sources":
            out.append("\n".join(f"- [{t}]({u})" for t, u in b[1]) + "\n")
        elif kind == "img":
            out.append(f"![{b[2]}]({img_prefix}{b[1]})\n\n*{b[2]}*\n")
        elif kind == "table":
            head, rows = b[1]
            out.append("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
            out += ["| " + " | ".join(r) + " |" for r in rows]
            out.append("")
    return "\n".join(out)


class Report(FPDF):
    font_name = "Helvetica"

    def txt(self, text):
        return text if self.font_name == "Inter" else latin(text)

    def footer(self):
        self.set_y(-12)
        self.set_font(self.font_name, "I", 8)
        self.set_text_color(*MUTED)
        self.cell(0, 8, self.txt(f"Team 6 · Python Panthers  |  Korea vs US tech since COVID  |  page {self.page_no()}"),
                  align="C")


def report_pdf(blocks, path):
    pdf = Report(format="A4")
    fonts = find_inter()
    if fonts:
        pdf.add_font("Inter", "", str(fonts["Regular"]))
        pdf.add_font("Inter", "B", str(fonts["Bold"]))
        pdf.add_font("Inter", "I", str(fonts["Italic"]))
        pdf.font_name = "Inter"
    F_ = pdf.font_name
    T = pdf.txt
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, margin=16)
    pdf.add_page()
    W = 210 - 36

    def img_size(name):
        """Width on the page (mm) and the matching height, from the picture's own aspect ratio."""
        w = 104 if "heatmap" in name else (150 if "dashboard" in name else 136)
        with Image.open(FIG / name) as im:
            return w, w * im.height / im.width

    for n, b in enumerate(blocks):
        kind = b[0]
        nxt = blocks[n + 1] if n + 1 < len(blocks) else None
        if kind == "title":
            pdf.set_font(F_, "B", 17)
            pdf.set_text_color(*INK)
            pdf.multi_cell(0, 8, T(b[1]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
        elif kind == "h":
            room = 297 - 16 - pdf.get_y()
            need = 40                         # keep a heading with the start of what follows it
            if nxt and nxt[0] == "img" and (FIG / nxt[1]).exists():
                need = img_size(nxt[1])[1] + 22
            if room < need:
                pdf.add_page()
            pdf.ln(3)
            pdf.set_font(F_, "B", 12.5)
            pdf.set_text_color(*INK)
            pdf.multi_cell(0, 6.5, T(b[1]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.5)
        elif kind == "p":
            pdf.set_font(F_, "", 9.5)
            pdf.set_text_color(*INK)
            pdf.multi_cell(0, 4.8, T(b[1]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.2)
        elif kind == "bullets":
            pdf.set_font(F_, "", 9.5)
            pdf.set_text_color(*INK)
            for x in b[1]:
                y = pdf.get_y()
                pdf.set_fill_color(*ACCENT)
                pdf.ellipse(pdf.l_margin + 1, y + 1.7, 1.4, 1.4, style="F")
                pdf.set_x(pdf.l_margin + 5)
                pdf.multi_cell(W - 5, 4.8, T(x), new_x="LMARGIN", new_y="NEXT")
                pdf.ln(0.8)
            pdf.ln(0.5)
        elif kind == "kpis":                  # row of stat cards under the title
            pdf.ln(2)
            n, gap = len(b[1]), 4
            cw = (W - gap * (n - 1)) / n
            y = pdf.get_y()
            for i, (val, lbl) in enumerate(b[1]):
                x = pdf.l_margin + i * (cw + gap)
                pdf.set_fill_color(245, 245, 244)
                pdf.set_draw_color(231, 229, 228)
                pdf.rect(x, y, cw, 22, style="DF", round_corners=True, corner_radius=2.5)
                pdf.set_xy(x + 3.5, y + 3)
                pdf.set_font(F_, "B", 15)
                pdf.set_text_color(*INK)
                pdf.cell(cw - 7, 7, T(val))
                pdf.set_xy(x + 3.5, y + 11)
                pdf.set_font(F_, "", 7.5)
                pdf.set_text_color(*MUTED)
                pdf.multi_cell(cw - 7, 3.4, T(lbl), align="L")
            pdf.set_y(y + 26)
        elif kind == "img":
            img = FIG / b[1]
            if img.exists():
                w, h = img_size(b[1])
                if pdf.get_y() + h + 8 > 297 - 16:
                    pdf.add_page()
                pdf.image(str(img), x=(210 - w) / 2, w=w)
            pdf.set_font(F_, "I", 8.5)
            pdf.set_text_color(*MUTED)
            pdf.multi_cell(0, 4.2, T("Figure: " + b[2]), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.5)
        elif kind == "table":
            head, rows = b[1]
            pdf.set_font(F_, "", 7.5)
            pdf.set_text_color(*INK)
            pdf.set_draw_color(231, 229, 228)
            pdf.set_fill_color(255, 255, 255)
            widths = (6, 40, 80, 14, 14) if head[0] == "#" else None   # cleaning log: wide reason column
            with pdf.table(text_align="LEFT", line_height=4, first_row_as_headings=True, col_widths=widths,
                           headings_style=__import__("fpdf").fonts.FontFace(emphasis="BOLD", fill_color=(244, 244, 245)),
                           borders_layout="HORIZONTAL_LINES") as t:
                for row in [head] + rows:
                    rr = t.row()
                    for cell in row:
                        rr.cell(T(cell))
            pdf.ln(2.5)
        elif kind == "sources":
            pdf.set_font(F_, "", 8.5)
            for title, url in b[1]:
                pdf.set_text_color(*INK)
                pdf.multi_cell(0, 4.3, T(title), new_x="LMARGIN", new_y="NEXT")
                pdf.set_text_color(*ACCENT)
                pdf.multi_cell(0, 4.3, url, link=url, new_x="LMARGIN", new_y="NEXT")
                pdf.ln(0.8)
    pdf.output(str(path))
    return pdf.page_no()


if __name__ == "__main__":
    missing = [b[1] for b in report if b[0] == "img" and not (FIG / b[1]).exists()]
    if missing:
        print("Missing charts (run notebook/analysis.ipynb first):", missing)
    (ROOT / "report").mkdir(exist_ok=True)
    (ROOT / "report" / "report.md").write_text(to_markdown(report, "figures/"), encoding="utf-8")
    pages = report_pdf(report, ROOT / "report" / "report.pdf")
    print(f"report/report.pdf: {pages} pages")
