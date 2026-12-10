# AI-Use Log, Team 6 (Python Panthers)

Programming for Data Analysis (400244-001), instructor Otabek Juraev. Built from the repository's commit history (github.com/aqlliev/portfolio-dashboard).

**Tools used:** Claude Code (Claude Opus) for building the code, dashboard, report and slides; Hark (AI assistant) for the final deck, the handbook check, and the last dashboard and data updates.
**How we used them:** the team agreed on the question, the stocks and the method first, then used AI for the heavy lifting. Every AI result was read, run and checked by the team member responsible for that part before we kept it.
**How we checked AI output:** re-ran the notebook top to bottom (0 errors); wrote pytest unit tests for the finance functions (tests/test_analysis.py); compared the dashboard's default result ($1,000 to $3,229) with the report to the dollar; checked the July 2026 KOSPI event dates and moves against Korea Herald, Edaily and Korea Times; read the code before keeping it.

## Prompt log

| # | Date | Our prompt (short) | What the AI suggested | How we reacted: kept / changed / rejected, and why |
|---|---|---|---|---|
| 1 | 2026-11-26 | "Build a Python project from our course brief: compare 4 Korean and 5 US stocks over 5 years, answer Q1 to Q5, write our own max-drawdown function, estimate beta with LinearRegression, at least 8 charts and a Streamlit app." | A first complete repo: analysis.py, a notebook, a Streamlit app, and draft report and slides | Kept the structure. We had already chosen the theme (Korea vs US tech) and the tickers. We changed beta to use each stock's home index, because Korean and US markets never trade at the same time |
| 2 | 2026-11-29 | "Make the dashboard ready for a client: add a currency switch, a card for each stock, a scorecard and key insights." | KRW/USD switch (KRW as default), stock cards, a sortable scorecard with Sortino, Calmar and VaR, plain-English insights, a new theme | Kept most. Before this, we had already switched the theme to light mode by hand |
| 3 | 2026-11-29 | "Redesign the sidebar so it is easier for a first-time user." | Grouped sidebar cards and the Inter font | Kept the layout, but changed the default currency from KRW to USD so the app matches the report and slides |
| 4 | 2026-11-29 | "Restyle the dashboard to a clean SaaS look like this reference, with the tabs as a bottom dock." | Warm-grey layout, stat cards, a floating tab dock that hides on scroll | Kept, then asked for a fix: the dock was off-centre when the sidebar was open |
| 5 | 2026-11-30 | "Clean up the repo." | Remove the unused .devcontainer folder, split requirements into app and dev, move the build prompt into docs/ | Kept. The build prompt stayed as evidence of how we used AI |
| 6 | 2026-11-30 | "Show everything in US dollars and build the PDF report and the PowerPoint deck from the data." | Daily USD/KRW conversion, a 6-page report and a 12-slide deck generated from the data | Kept the conversion, but kept beta in local currency so exchange-rate moves don't blur it |
| 7 | 2026-12-01 | "Rewrite the report and slides in plain student language and restyle the slides." | A 20-slide black and red deck, a glossary, plain-English speaker notes | Kept the wording. Rejected the length: 20 slides was too long for 12 minutes, so we removed the divider slides |
| 8 | 2026-12-02 | "Polish the dashboard layout, add a live market view, check the maths, and add unit tests." | Collapsible sidebar, live Yahoo quotes with a CSV fallback, Carino return attribution, pytest tests | Kept, but fixed the Sortino formula (see the AI error below) and widened the forward-fill to 5 days so Chuseok and Lunar New Year gaps don't drop US trading days |
| 9 | 2026-12-03 | "Update the slides with the new data and add a slide for the live demo." | New numbers, a demo slide, speaker notes | Kept. After the Round 1 draft we shortened the demo video and cut the divider slides |
| 10 | 2026-12-09 | "Rebuild the deck from our hand-drawn template, then check the repo and notebook against the project handbook." | A 16-slide deck (13 main + 3 backup) in our doodle style, plus a gap list: no limitations slide, two charts without a takeaway, old slide files, an outdated course name | Kept the deck and fixed every gap. Before accepting it we checked each number on the slides against the notebook output |
| 11 | 2026-12-10 | "Add a little animation to the dashboard, and fix the slow loading when we click the main page buttons." | Card fade-in, a count-up of the $3,229 result, a "Play the 5 years" button on the growth chart; for speed, fetch live quotes in the background and send lighter chart data | Kept all of it after testing every tab. We checked that the animation never changes a number and that the charts still show the same values on hover |
| 12 | 2026-12-10 | "Save the cleaned data in the data folder and write up the cleaning process." | An export script for the clean prices, USD prices, returns, cleaning log and outlier table, plus a cleaning report | Kept. We checked the row counts (1,296 raw, 1,295 clean, 1,294 return days) and the three outliers against our notebook |
| 13 | 2026-12-10 | "Add automatic key numbers and frequently asked questions to the dashboard, using Python rules only, no AI." | A "Key numbers & FAQ" tab: 9 key numbers and 10 questions answered by if/else rules and text templates (analysis.key_numbers() and analysis.faq()) that update with the chosen stocks, dates, weights and currency, plus 2 unit tests | Kept. We checked that the default answers match the deck ($3,229, 25.6% a year, worst fall −33.9%, back to its peak by Jun 2023) and that a losing portfolio gets "No" answers. No AI runs inside the app for this tab |

## One AI error we caught (required)

- **What the AI produced:** the first `sortino()` in analysis.py computed downside risk as the standard deviation of only the negative daily returns (`r[r < 0].std()`).
- **How we noticed:** while writing unit tests for the finance functions, we checked each formula against its textbook definition, and the Sortino one did not match.
- **What was actually correct:** textbook downside deviation is the root-mean-square of min(r − target, 0) over all trading days, not the standard deviation of the negative days only.
- **What we changed:** rewrote `sortino()` on 2026-12-02 (commit c5e91d9) and added a unit test for downside deviation in tests/test_analysis.py. Portfolio Sortino is now 1.63 (S&P 500: 0.51).

Smaller one: the README and the report still said "12 slides" and "6 pages" after the AI rebuilt the deck (20 slides) and the report (7 pages). We caught it when checking the deliverables against the handbook.

Another one: early AI drafts said our client invested "right after the COVID crash". Our data starts in November 2021, almost two years after the crash, so we removed that phrase from the title, notebook, report and slides.

## Reflection

AI helped most with the volume of work: dashboard styling, building the report and slides from the data, and boilerplate code. It was less reliable on the finance detail: the Sortino formula was wrong, and text such as slide and page counts went stale after changes. We had to understand the core maths ourselves (returns, drawdown, beta regression, Sharpe) to check its output and to explain every line in class. Our rule was that every number in the report is computed from the data, never typed in by hand.
