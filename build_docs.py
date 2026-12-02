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
SC_PORT = A.scorecard(pd.DataFrame({
    "Equal weight": F["port_eq"],
    "Inverse volatility": F["port_iv"],
    "S&P 500": r["^GSPC"],
    "KOSPI": r["^KS11"],
}))
CONTRIB = A.contributions(r[stocks], F["w_eq"]).sort_values(ascending=False)
pct = lambda x: f"{x:.1%}"


def money(x):
    return f"${x:,.0f}"


def table_stocks():
    t = S.loc[stocks].sort_values("total return", ascending=False)
    rows = [[A.name(i), "Korea" if t.loc[i, "market"] == "KR" else "USA", money(1000 * (1 + t.loc[i, "total return"])),
             pct(t.loc[i, "annual return"]), "±" + f"{t.loc[i, 'volatility']:.0%}", pct(t.loc[i, "max drawdown"]),
             f"{t.loc[i, 'sharpe']:.2f}", f"{B.loc[i, 'beta']:.2f}"] for i in t.index]
    for bm in ["^GSPC", "^KS11"]:
        rows.append([A.name(bm) + " (index)", "USA" if bm == "^GSPC" else "Korea", money(1000 * (1 + S.loc[bm, "total return"])),
                     pct(S.loc[bm, "annual return"]), "±" + f"{S.loc[bm, 'volatility']:.0%}", pct(S.loc[bm, "max drawdown"]),
                     f"{S.loc[bm, 'sharpe']:.2f}", "1.00"])
    return ["Stock", "Market", "$1,000 became", "Growth/yr", "Yearly swing", "Worst fall", "Sharpe", "Beta"], rows


def table_kpi():
    names = {"Equal weight": "Our portfolio (equal split)", "Inverse volatility": "'Calm' portfolio (inverse volatility)",
             "S&P 500": "S&P 500 index (USA)", "KOSPI": "KOSPI index (Korea)"}
    rows = [[names.get(n, n), money(K.loc[n, "$1,000 becomes"]), pct(K.loc[n, "Annual return"]),
             "±" + pct(K.loc[n, "Volatility"]), pct(K.loc[n, "Max drawdown"]), f"{K.loc[n, 'Sharpe']:.2f}",
             f"{SC_PORT.loc[n, 'sortino']:.2f}", pct(SC_PORT.loc[n, "VaR 95% (1 day)"])] for n in K.index]
    return ["Portfolio or index", "$1,000 became", "Growth/yr", "Swing", "Worst fall", "Sharpe", "Sortino", "VaR 95%"], rows


def table_measures():
    rows = [["$1,000 became", "What $1,000 invested on day one is worth on the last day", money(spx["$1,000 becomes"])],
            ["Growth per year (CAGR)", "The steady yearly growth rate that gives the same end result", pct(spx["Annual return"])],
            ["Yearly swing (volatility)", "How much the value typically moves up or down in a year", "±" + pct(spx["Volatility"])],
            ["Worst fall (max drawdown)", "The biggest drop from a high point to the next low", pct(spx["Max drawdown"])],
            ["Sharpe ratio", f"Return above a safe {A.RISK_FREE:.0%} rate, per unit of swing. Above 1 is good", f"{spx['Sharpe']:.2f}"],
            ["Correlation", "Do two stocks move together on the same day? 1 = always, 0 = no link", "-"],
            ["Beta", "When the market moves 1%, how many % the stock tends to move", "1.00 (by definition)"]]
    return ["Number", "What it means", "S&P 500 value"], rows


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
    ("GitHub repository (source code, notebook, unit tests, report)", "https://github.com/aqlliev/portfolio-dashboard"),
]

report = [
    ("title", TITLE),
    ("p", f"Team 6 (Python Panthers) — Authors: {TEAM}. {COURSE}."),
    ("p", f"Data: Yahoo Finance daily prices, {F['start']} to {F['end']} ({F['days']:,} trading days). All money amounts are in "
          "US dollars. Live web app: panthers-portfolio-dashboard.streamlit.app · Repo: github.com/aqlliev/portfolio-dashboard. "
          "This is a student project analysing past data, not investment advice."),
    ("kpis", [(money(eq["$1,000 becomes"]), "what $1,000 in our 9-stock portfolio became"),
              (money(spx["$1,000 becomes"]), "what $1,000 in the S&P 500 index became"),
              (f"{eq['Sharpe']:.2f}", f"Sharpe ratio, return per unit of risk (S&P 500: {spx['Sharpe']:.2f})"),
              (pct(eq["Max drawdown"]), f"worst fall from a high point (S&P 500: {pct(spx['Max drawdown'])})")]),

    ("h", "1. The question and our short answer"),
    ("p", "In this project we act as junior analysts at an investment advisory firm. A client asks us: if I had invested in a mix "
          "of Korean and US stocks five years ago, right after the COVID crash, how would it have gone, and how risky was it? "
          "We picked nine well-known companies: three Korean tech firms (Samsung Electronics, SK Hynix, Naver), three US tech "
          "firms (Apple, Nvidia, Microsoft), and three others for variety (KB Financial, JPMorgan Chase, Exxon Mobil). We compare "
          "them with two market indices, which are like the average of a whole stock market: the S&P 500 for the US and KOSPI "
          "for Korea. Our short answer:"),
    ("bullets", [
        f"A portfolio with $1,000 split equally across the nine stocks grew to {money(eq['$1,000 becomes'])}, about twice the "
        f"S&P 500 ({money(spx['$1,000 becomes'])}). That is {pct(eq['Annual return'])} growth per year, against "
        f"{pct(spx['Annual return'])}.",
        f"{tech_winner} came out ahead: $1,000 split across the three US tech stocks became {money(ut['$1,000 becomes'])}; "
        f"across the three Korean tech stocks, {money(kt['$1,000 becomes'])}.",
        f"Mixing the two markets made the ride smoother. A Korean stock and a US stock barely move together on the same day "
        f"(correlation {F['corr_kr_us']:.2f}, where 0 means no link), so their ups and downs partly cancel out.",
        f"The ride was still bumpy: at its worst the portfolio was {pct(-eq['Max drawdown'])} below its previous high, and single "
        f"stocks swung much more (SK Hynix about ±{S.loc[most_vol, 'volatility']:.0%} a year).",
    ]),
    ("p", "How to read our numbers. We use the same seven numbers everywhere in this report, the slides and the dashboard:"),
    ("table", table_measures()),
    ("p", f"Assumptions: the 'safe' rate for the Sharpe ratio is {A.RISK_FREE:.0%} a year; a year has {A.TRADING_DAYS} trading "
          "days; the portfolio is rebalanced every day to keep equal weights; no fees or taxes. Korean prices are converted to "
          f"dollars with each day's exchange rate (it moved from {fx0:,.0f} to {fx1:,.0f} won per dollar, so the won got weaker). "
          "Beta is the one exception: there we use each stock's own currency, so exchange-rate moves don't blur the result."),

    ("h", "2. Data and cleaning"),
    ("p", "We downloaded daily prices with the yfinance library and saved them to CSV files, so our notebook and dashboard "
          "still work if the download fails. Korea and the US have different holidays, so the raw table had gaps and an "
          "unfinished last row. We cleaned it in eight steps and wrote down the reason and the row count for each:"),
    ("table", table_clean()),
    ("p", f"We also checked unusually large moves: {len(outliers)} daily moves were bigger than 25%. On each of those days the "
          "whole Korean market moved strongly too, so they are real events and we kept them (deleting them would hide real "
          "risk). One small data issue: Yahoo shows the same SK Hynix price on 15-17 March 2022, which looks like a data "
          "provider glitch; it affects only two days."),

    ("h", "3. How did each stock do?"),
    ("img", "01_growth_lines.png", "What $1,000 in each stock was worth over time (US dollars). The scale is logarithmic, so "
            "equal distances mean equal % changes."),
    ("p", f"The two chip makers carried the five years: SK Hynix turned $1,000 into {money(1000 * (1 + S.loc[best, 'total return']))} "
          f"and Nvidia into {money(1000 * (1 + S.loc['NVDA', 'total return']))}. Both make chips that AI systems need. At the "
          f"other end, Naver shrank $1,000 to {money(1000 * (1 + S.loc[worst, 'total return']))}. {len(beat)} of the 9 stocks "
          "beat their own market index. The gap between the best and the worst Korean stock is the first reason not to bet "
          "everything on one company. The table summarises every stock:"),
    ("table", table_stocks()),

    ("h", "4. How risky was each stock?"),
    ("p", "We look at risk in two ways. Yearly swing (volatility) measures how bumpy the ride is: a stock with ±40% typically "
          "lands up to 40% above or below its average yearly return. Worst fall (maximum drawdown) measures the biggest drop "
          "from a high point to the next low, which is what an unlucky investor who bought at the top would have felt. We "
          f"wrote the drawdown function ourselves in Python. {A.name(most_vol)} was the bumpiest stock (±"
          f"{S.loc[most_vol, 'volatility']:.0%} a year, worst fall {pct(S.loc[most_vol, 'max drawdown'])}); {A.name(least_vol)} "
          f"was the calmest (±{S.loc[least_vol, 'volatility']:.0%}). For comparison, the S&P 500 swung about "
          f"±{spx['Volatility']:.0%} and fell at most {pct(spx['Max drawdown'])}."),
    ("img", "04_vol_drawdown_bar.png", "Left: yearly swing of each stock. Right: its worst fall from a high point."),

    ("h", "5. Do the stocks move together?"),
    ("img", "08_correlation_heatmap.png", "Correlation of daily returns: 1 = always move together, 0 = no link. Darker red = "
            "stronger link."),
    ("p", f"Stocks mostly move with their own market. The average correlation is {F['corr_within_kr']:.2f} among Korean stocks "
          f"and {F['corr_within_us']:.2f} among US stocks, but only {F['corr_kr_us']:.2f} between a Korean and a US stock. Part "
          "of this is real (different economies and investors) and part is time zones: Seoul closes before New York opens, so "
          "Korea reacts to US news one day later. For the client, it means a bad day in New York is usually not a bad day in "
          "Seoul, which is exactly what makes a mixed portfolio calmer."),

    ("h", "6. Our portfolio against the market"),
    ("img", "09_money_chart.png", f"What $1,000 invested in November 2021 was worth over time: our equal-split portfolio "
            f"{money(eq['$1,000 becomes'])}, S&P 500 {money(spx['$1,000 becomes'])}, KOSPI {money(ksp['$1,000 becomes'])}."),
    ("table", table_kpi()),
    ("p", f"Our equal-split portfolio grew {pct(eq['Annual return'])} per year with a yearly swing of ±{pct(eq['Volatility'])}. "
          f"Its Sharpe ratio of {eq['Sharpe']:.2f} (Sortino {SC_PORT.loc['Equal weight', 'sortino']:.2f}, 1-day VaR 95% "
          f"{pct(SC_PORT.loc['Equal weight', 'VaR 95% (1 day)'])}) beats the S&P 500 (Sharpe {spx['Sharpe']:.2f}, Sortino "
          f"{SC_PORT.loc['S&P 500', 'sortino']:.2f}), showing that the extra return was not just a reward for extra risk. "
          f"Using Carino compounded attribution (matching the dashboard), {A.name(CONTRIB.index[0])} contributed "
          f"{CONTRIB.iloc[0]:+.1%} and {A.name(CONTRIB.index[1])} contributed {CONTRIB.iloc[1]:+.1%} out of the portfolio's "
          f"{CONTRIB.sum():+.1%} total return. Single stocks swung between ±{S.loc[stocks, 'volatility'].min():.0%} and "
          f"±{S.loc[stocks, 'volatility'].max():.0%} a year, while the mix swung only about ±{eq['Volatility']:.0%}. "
          "We also tested a 'Calm' rule (inverse volatility), which puts more money in calmer stocks: it earned a bit less "
          "but swung less, fell less, and delivered an even higher Sharpe ratio."),

    ("h", "7. Our model: beta"),
    ("p", "Beta answers one question: when the market moves 1%, how much does the stock tend to move? We estimate it with a "
          "linear regression (scikit-learn LinearRegression) of each stock's daily returns on its market's daily returns; beta "
          f"is the slope of the line. Korean stocks are measured against KOSPI and US stocks against the S&P 500. {A.name(hb)} "
          f"has the highest beta, {B.loc[hb, 'beta']:.2f}: on a day the S&P 500 rose 1%, it tended to rise about "
          f"{B.loc[hb, 'beta']:.1f}%. {A.name(lb)} has the lowest, {B.loc[lb, 'beta']:.2f}, so it moved much less than its market."),
    ("img", "11_beta.png", f"Left: beta of each stock (above the dashed line = moves more than its market). Right: {A.name(hb)}'s "
            "daily returns against the S&P 500, with the fitted regression line."),
    ("p", f"Why the home market matters: {A.name(s0)}'s beta is {B.loc[s0, 'beta']:.2f} against KOSPI but only "
          f"{F['betas_vs_spx'].loc[s0, 'beta']:.2f} against the S&P 500 on the same date. That doesn't mean Samsung is safe; "
          "the two markets are simply never open at the same time. We also tested whether beta is stable: we fitted it on the "
          f"first 80% of days and checked it on the last 20%. It still worked well for {len(stable)} of {len(tt)} stocks "
          f"({', '.join(stable)}), so a single beta number should be used with care."),

    ("h", "8. When did risk rise? (extra question)"),
    ("img", "13_rolling_vol.png", f"Yearly swing measured over the previous 60 trading days. KOSPI peaked at about "
            f"±{roll['KOSPI'].max():.0%} ({roll['KOSPI'].idxmax():%d %b %Y}); the S&P 500 at ±{roll['S&P 500'].max():.0%} "
            f"({roll['S&P 500'].idxmax():%d %b %Y})."),
    ("p", "We matched the spikes to well-known events and checked each date in our own data (in local currency): the June "
          "2022 US bear market; the 5 August 2024 yen carry-trade sell-off (KOSPI "
          f"{r_local.loc['2024-08-05', '^KS11']:+.1%} that day); the 27 January 2025 DeepSeek AI news (Nvidia "
          f"{r_local.loc['2025-01-27', 'NVDA']:+.1%}); and the April 2025 US tariff shock (S&P 500 "
          f"{r_local.loc['2025-04-03', '^GSPC']:+.1%} on 3 April). The biggest spike came in July 2026: KOSPI fell "
          f"{r_local.loc['2026-07-28', '^KS11']:.1%} on 28 July ('Black Tuesday', when chip stocks were sold on fears that the AI "
          f"boom had peaked) and then rose {r_local.loc['2026-07-31', '^KS11']:+.1%} on 31 July, its biggest one-day gain on "
          "record. Our numbers match what the Korea Herald, Edaily and the Korea Times reported (see Sources)."),

    ("h", "9. Our interactive web dashboard"),
    ("p", "We built and deployed a live Streamlit web app (panthers-portfolio-dashboard.streamlit.app) backed by the exact same "
          "analysis.py engine and covered by automated pytest unit tests (tests/test_analysis.py). Clients can expand any of the "
          "four collapsible sidebar panels (Portfolio, Compare & period, Strategy, Display) or hide the sidebar completely for "
          "full-screen charts. They can choose stocks or quick presets, switch between S&P 500 and KOSPI benchmarks, test 1Y–5Y "
          "or custom date ranges, pick Equal, 'Calm' (inverse-volatility), or custom slider weights, and toggle $ USD, ₩ KRW, or "
          "Local currency alongside Global (green-up) or Korean (red-up) colour conventions."),
    ("p", "A top view switcher moves across six lazy-rendered workspaces — Overview, Stocks, Risk, Diversify, Beta, and Data — "
          "covering 3×2 KPI cards, plain-English insights, stock kanban cards, a sortable full scorecard (including textbook "
          "Sortino downside deviation, Calmar, and 1-day VaR 95%), Carino compounded return attribution, correlation heatmaps, "
          "home-index beta regressions with symmetric timezone warnings, a clean card-based glossary, and CSV export. A top-right "
          "Live Market button also opens a dark bento-grid Market Heatmap fetching real-time 1-day stock and index moves from "
          f"Yahoo Finance (with automatic CSV fallback). Under default settings, $10,000 grows to {money(10 * eq['$1,000 becomes'])}, "
          "matching this report to the dollar."),
    ("img", "16_dashboard_overview.png", "The live Panthers Portfolio Dashboard: collapsible sidebar, top view navigation, Live Market heatmap button, KPI cards, and insights."),

    ("h", "10. What we would tell the client"),
    ("bullets", [f"{t}: {d}" for t, d in recs]),
    ("p", "These results cover the past five years, with daily rebalancing and no costs. Past results do not guarantee future "
          "ones. This is a student analysis, not investment advice."),

    ("h", "11. Limitations"),
    ("bullets", ["Currency: we show a US-dollar investor's view. A Korean investor (in won) would see different numbers; the "
                 "dashboard can switch currency.",
                 "Hindsight: we chose nine companies that are famous today, which flatters past results.",
                 "Five years is about one market cycle; beta and correlation change over time.",
                 "No fees, taxes or trading costs, and daily rebalancing is a simplification."]),

    ("h", "Sources"),
    ("sources", SOURCES),
]


# ---------------------------------------------------------------------------
# 3. Renderers
# ---------------------------------------------------------------------------
FONT_DIR = ROOT / "assets" / "fonts"          # Inter, the dashboard's font (SIL Open Font License)
INK, MUTED, ACCENT = (17, 17, 17), (90, 90, 90), (213, 43, 30)   # black, grey, red (same as the slides)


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
        self.set_font(self.font_name, "I", 7.8)
        self.set_text_color(*MUTED)
        self.cell(0, 8, self.txt(f"Team 6 (Python Panthers): {TEAM}  |  page {self.page_no()}"),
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
        w = 102 if "heatmap" in name else (132 if "dashboard" in name else 132)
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
            pdf.multi_cell(0, 4.6, T(b[1]), align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.9)
        elif kind == "bullets":
            pdf.set_font(F_, "", 9.5)
            pdf.set_text_color(*INK)
            for x in b[1]:
                y = pdf.get_y()
                pdf.set_fill_color(*ACCENT)
                pdf.ellipse(pdf.l_margin + 1, y + 1.6, 1.4, 1.4, style="F")
                pdf.set_x(pdf.l_margin + 5)
                pdf.multi_cell(W - 5, 4.6, T(x), align="L", new_x="LMARGIN", new_y="NEXT")
                pdf.ln(0.6)
            pdf.ln(0.4)
        elif kind == "kpis":                  # row of stat cards under the title
            pdf.ln(2)
            n, gap = len(b[1]), 4
            cw = (W - gap * (n - 1)) / n
            y = pdf.get_y()
            for i, (val, lbl) in enumerate(b[1]):
                x = pdf.l_margin + i * (cw + gap)
                pdf.set_fill_color(255, 255, 255)
                pdf.set_draw_color(*INK)
                pdf.set_line_width(0.3)
                pdf.rect(x, y, cw, 22, style="DF")
                pdf.set_xy(x + 3.5, y + 3)
                pdf.set_font(F_, "B", 15)
                pdf.set_text_color(*(ACCENT if i == 0 else INK))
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
            widths = {"#": (6, 40, 80, 14, 14), "Number": (38, 100, 36),
                      "Stock": (36, 15, 22, 17, 19, 17, 13, 11),
                      "Portfolio or index": (44, 21, 17, 16, 18, 14, 14, 16)}.get(head[0])   # wider text columns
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
