# Prompt for Claude Code: Stock Market Dashboard (Team 6, Python Panthers)

You are building a university group project, "Build and Track a Portfolio: Stock Market Dashboard", for the course Programming for Business Analytics (400244-001, instructor Otabek Juraev). Build the whole repo, run it, fix errors, and tell me what you did. Write clean, commented, beginner-readable code, because students must explain every line in a presentation.

## Theme (the story)
Default theme: **"Korea vs US tech since COVID: what would a 5-year portfolio have done?"**
Default tickers (swappable, keep them in one dict in `analysis.py`):
- Tech KR: 005930.KS Samsung Electronics, 000660.KS SK Hynix, 035420.KS Naver
- Finance KR: 105560.KS KB Financial
- Tech US: AAPL, NVDA, MSFT
- Finance US: JPM
- Energy US: XOM
- Benchmarks: ^GSPC (S&P 500) and ^KS11 (KOSPI), user selectable

Every narrative element (titles, report text, slide outline) should follow this story. If I swap tickers, nothing else should break.

## Hard requirements from the brief
- Data: yfinance, 6 to 10 stocks, at least 3 sectors, at least 2 Korean stocks (.KS), plus one benchmark, 5 years of daily data.
- Save downloaded data to CSV in `data/` so the notebook and app still work if the download fails (load CSV as fallback).
- Questions (3-person team: answer 1 to 4; 5 is extra credit):
  1. How did each stock perform over 5 years? Cumulative returns vs the benchmark.
  2. Which stocks were most volatile? Daily returns and annual volatility, plus a **function we write ourselves** for maximum drawdown (largest drop from a peak). No library shortcut.
  3. How closely do the stocks move together? Correlation heatmap plus a plain-language explanation of what it means for diversification.
  4. Equal-weight portfolio: compare return, volatility and Sharpe ratio with the benchmark. State the assumed risk-free rate.
  5. (Extra credit) 60-day rolling volatility. When did risk rise and what happened in the market then? Verify event dates, do not invent them.
- Stretch goals (up to +5 bonus total, +3 each): 50- and 200-day moving averages on a price chart; compare equal weights with a second weighting rule (e.g. inverse volatility); an LLM feature in the app that writes a plain-language risk summary (optional, API key via env var, app must work without it).
- **Beta is the graded math, make it the cleanest part.** Estimate each stock's beta by linear regression of its daily returns on the benchmark's daily returns, using scikit-learn `LinearRegression` or SciPy `linregress`. Explain beta in plain language (beta 1.5 = tends to move 1.5% when the market moves 1%). Show one clear chart: bar chart of betas with a line at 1, plus a scatter with regression line for one example stock. Note: Korean and US markets trade in different time zones, so regress Korean stocks against ^KS11 and US stocks against ^GSPC by default, and explain why. (Comparing KR stocks to ^GSPC on the same calendar date gives misleadingly low betas.)
- Minimum analysis standard (from the handbook, 3-person team):
  - Cleaning: at least 6 cleaning steps in a cleaning-log table (step, reason, rows before, rows after). Examples: remove duplicate dates, align KR/US trading calendars, forward-fill short gaps, drop remaining NaN rows, fix dtypes/index, check for zero or negative prices, flag outlier daily moves (>25%) and decide to keep or drop, with reasons.
  - Answer at least 4 business questions with data (the four above).
  - At least 8 clear charts, each with a title, axis labels, units and a one-sentence takeaway, using at least 5 chart types (line, bar, heatmap, histogram, scatter with regression line, box plot, drawdown area chart...). At least 2 interactive Plotly charts. Libraries: matplotlib, seaborn, Plotly.
  - Required techniques: at least one table merge or reshape (merge, pivot_table or melt, e.g. melt wide prices to long, merge a sector table), one time-based analysis (resample, e.g. monthly returns, or rolling), and one function we write ourselves (max drawdown).
  - One step beyond description: the beta regression below. Also do a train/test split sanity check if easy (fit on the first 80% of days, report R^2 on the last 20% in plain words).
  - Recommendations: at least 3, each tied to a number from the analysis and an estimated impact (e.g. "moving 20% from X to Y would have cut volatility from A% to B% with return change C%"). State clearly: educational analysis, not investment advice. Scenario: we are junior analysts at an investment advisory firm and a client wants to know how a mix of stocks would have performed over the last 5 years.
  - Notebook sections: business question, data loading, cleaning, analysis, visualisations, conclusions. Must run top to bottom without errors. Also usable in Colab.
- App ("Portfolio Dashboard", Streamlit; deploy on Streamlit Community Cloud or demo live from a laptop): minimum 3 filters/inputs (stock multiselect, weight sliders, date range, benchmark picker), at least 4 charts that update with them (cumulative return vs benchmark, KPIs for return/volatility/Sharpe, correlation heatmap, beta chart), and a CSV download button.

## How to stand out (graded on impression, not just the checklist)
1. **A story, not 8 random stocks.** Open the notebook, app and slides with the Korea-vs-US-tech question and finish with a clear answer.
2. **Genuinely interactive app.** Pick tickers, drag date range, change weights, and see the portfolio rebalance live. Make it feel like a real product: clean layout, sidebar controls, KPI cards with benchmark deltas, sensible defaults, helpful captions, no crashes on edge cases (fewer than 2 stocks, zero weights, short date range).
3. **Beta explained simply.** One chart that shows "this stock moves harder than the market".
4. **The money chart.** Portfolio vs benchmark over 5 years on one screen, instantly readable (for example, "$1,000 invested 5 years ago is now ...").
Add a small "what $1,000 would be worth" KPI to the app.

## Deliverables and repo layout
```
README.md          run instructions (rubric: README must explain how to run) (pip install -r requirements.txt; streamlit run app/streamlit_app.py)
requirements.txt
analysis.py        shared functions: download, clean (with log), returns, vol, max_drawdown, beta, portfolio, sharpe
notebook/analysis.ipynb   runnable top to bottom, markdown explanations, answers Q1-Q4 (+Q5 extra credit)
app/streamlit_app.py
data/prices.csv    (link instead if over 25 MB)
report/            source for a 4-6 page report -> report.pdf
slides/            outline for a 12-minute deck -> slides.pdf
ai_log.md          template for 1-2 page AI-use log -> ai_log.pdf
contribution_sheet.md   template, signed by all members
```
Generate `report.pdf` and `slides.pdf` if you can; otherwise write complete Markdown sources and say how to convert them. Do not fabricate the AI log: leave a template with the required fields (5 to 10 prompts, what the AI suggested, what we changed or rejected, and one AI error we caught). Mark the contribution sheet as unsigned.

## Grading (100 pts) so you can aim at it
Problem/questions 10, cleaning 10, analysis correctness 15, required model (beta) 10, visualisation 15, app 15, recommendations 10, presentation/Q&A 10, code quality + reproducibility + AI log 5. Bonus up to +5. Any member may be asked to explain any line of code, so keep it simple and commented. Data may not be invented; extra context data is OK if the source is cited.

## Timeline context
Week 13 kick-off and work plan. Draft presentation Dec 3 (progress, cleaned data, first charts, feedback). Final presentation Dec 10 (12 + 5 min Q&A), all deliverables due that day. Late work loses 10% of the team score per day. Prioritise: working data pipeline and notebook first, then app, then report and slides.

## Working rules
- Use real data only. Never hard-code or invent numbers in text; compute them and insert them programmatically into report and slides.
- State assumptions (risk-free rate, local currency returns, trading-day count 252) in the notebook, app and report.
- Run the notebook and app before reporting done. Show the commands you ran and any known gaps.
- Keep code simple. The students must be able to explain it.

Team: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov (Team 6, Python Panthers).
