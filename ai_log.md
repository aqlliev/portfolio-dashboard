# AI-Use Log, Team 6 (Python Panthers)

DRAFT built from the repository's real commit history (github.com/aqlliev/portfolio-dashboard). Items marked [CONFIRM] need a team member to check or fill in before export to ai_log.pdf. Do not add entries nobody actually did.

**Tools used:** Claude Code (Claude Opus, via claude.ai/code). [CONFIRM: add ChatGPT or others if any member used them]
**Who used them:** Qodiriy Aqlliev ran the Claude Code sessions. [CONFIRM: Diyorbek / Saidakhror, if they used AI for their parts]
**How we checked AI output:** re-ran the notebook top to bottom (0 errors); wrote pytest unit tests for the finance functions (tests/test_analysis.py); compared the dashboard's default result ($10,000 to $32,285) with the report to the dollar; checked the July 2026 KOSPI event dates and moves against Korea Herald, Edaily and Korea Times; read the code before keeping it.

## Prompt log

| # | Date | Member | Prompt (short) | What the AI suggested | What we kept / changed / rejected, and why |
|---|---|---|---|---|---|
| 1 | 2026-11-26 | Qodiriy | Full build prompt from the course brief (saved as docs/claude_build_prompt.md): 9 tickers, Q1-Q5, own max-drawdown function, beta by LinearRegression, 8+ charts, Streamlit app, "do not fabricate the AI log" | First complete repo: analysis.py, notebook, Streamlit app, report and slide drafts, AI-log and contribution templates | Kept the structure. We chose the theme (Korea vs US tech) and tickers ourselves; asked for beta against each stock's home index because KR and US markets never trade at the same time |
| 2 | 2026-11-29 | Qodiriy | Make the dashboard client-ready: currency switch, stock cards, scorecard, insights | KRW currency switch (KRW as default), stock cards, sortable scorecard (Sortino, Calmar, VaR), key insights, new theme | Kept most. Before this, Qodiriy changed the theme to light mode by hand |
| 3 | 2026-11-29 | Qodiriy | Redesign the sidebar | Grouped sidebar cards, Inter font | Changed the default currency from KRW to USD so the app matches the report and slides |
| 4 | 2026-11-29 | Qodiriy | Restyle to a clean SaaS look from a reference design; tabs as a bottom dock | Warm-grey layout, stat cards, floating glass tab dock that hides on scroll | Kept, then asked for a fix: the dock was off-centre when the sidebar was open |
| 5 | 2026-11-30 | Qodiriy | Clean up the repo | Removed the .devcontainer folder, split requirements into app vs dev, moved the build prompt to docs/ | Kept. The devcontainer was ours but unused; the prompt was kept as AI-use evidence |
| 6 | 2026-11-30 | Qodiriy | Show everything in US dollars; build the PDF report and PowerPoint deck | USD conversion with daily USD/KRW; beta kept in local currency; 6-page report and 12-slide deck generated from the data | Kept beta in local currency so exchange-rate moves don't blur it [CONFIRM: other changes] |
| 7 | 2026-12-01 | Qodiriy | Rewrite deliverables in plain student language; restyle slides | 20-slide black/red deck, glossary, plain-English speaker notes | Kept the wording. For the final we cut the deck back toward 12 minutes (divider slides removed) |
| 8 | 2026-12-02 | Qodiriy | [CONFIRM: was this commit AI-assisted?] Dashboard layout polish, live market heatmap, math fixes, unit tests | Collapsible sidebar, live Yahoo quotes with CSV fallback, Carino attribution, pytest tests | Fixed the Sortino formula (see AI error below) and widened the forward-fill to 5 days so Chuseok / Lunar New Year gaps don't drop US trading days |
| 9 | 2026-12-03 | Qodiriy | Update slides with the Dec 2 data and add a dashboard demo slide | New numbers, demo slide, speaker notes | Kept. After the Round 1 draft we cut the video length and the divider slides |

## One AI error we caught (required)

- **What the AI produced:** the first `sortino()` in analysis.py computed downside risk as the standard deviation of only the negative daily returns (`r[r < 0].std()`).
- **How we noticed:** [CONFIRM how: e.g. comparing the Sortino numbers with a textbook formula / another calculator while writing unit tests]
- **What was actually correct:** textbook downside deviation is the root-mean-square of min(r − target, 0) over all trading days, not the standard deviation of the negative days only.
- **What we changed:** rewrote `sortino()` on 2026-12-02 (commit c5e91d9) and added a unit test for downside deviation in tests/test_analysis.py. Portfolio Sortino is now 1.63 (S&P 500: 0.51).

Smaller one: the README and the report still said "12 slides" and "6 pages" after the AI rebuilt the deck (20 slides) and the report (7 pages). We caught it when checking the deliverables against the handbook.

## Reflection

[CONFIRM / rewrite in your own words] AI helped most with the volume of work: dashboard styling, building the report and slides from the data, and boilerplate code. It was less reliable on the finance detail: the Sortino formula was wrong, and text such as slide and page counts went stale after changes. We had to understand the core maths ourselves (returns, drawdown, beta regression, Sharpe) to check its output and to explain every line in class. Our rule was that every number in the report is computed from the data, never typed in by hand.
