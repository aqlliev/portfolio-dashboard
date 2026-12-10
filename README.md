# Korea vs US Tech: What $1,000 Became (Nov 2021 to Nov 2026)

**Live dashboard:** https://panthers-portfolio-dashboard.streamlit.app/

**Team 6, Python Panthers**: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov
Programming for Data Analysis (400244-001). Project: *Build and Track a Portfolio: Stock Market Dashboard*.

We compare Korean tech (Samsung Electronics, SK Hynix, Naver) with US tech (Apple, Nvidia, Microsoft). KB Financial, JPMorgan Chase and Exxon Mobil add sector diversification. That's 9 stocks, 3 sectors and 2 markets, measured against the S&P 500 and KOSPI using 5 years of daily data from Yahoo Finance.

## How to run

You need Python 3.10 or newer.

```bash
# 1. install the libraries (a virtual environment is recommended)
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt   # app + notebook + PDF builder (the app alone needs only requirements.txt)

# 2. open the dashboard
streamlit run app/streamlit_app.py

# 2b. run the unit tests (financial calculations + UI formatters)
pytest -q

# 3. the analysis notebook: open notebook/analysis.ipynb in Jupyter / VS Code and "Run All"
#    or run it from the command line:
jupyter nbconvert --to notebook --execute --inplace notebook/analysis.ipynb

# 4. rebuild the report (after running the notebook, which saves the charts)
python build_docs.py

# 5. rebuild the slide deck (needs Node.js with pptxgenjs and sharp)
python slides/export_slide_data.py   # writes slides/slide_data.json from the data
cd slides && npm install pptxgenjs sharp && node build_slides.js
```

**Data.** `data/prices.csv` is already included, so everything works offline. To download fresh prices, set `REFRESH = True` in the notebook, or run `python -c "import analysis; analysis.download()"`. If the download fails, the code falls back to the CSV automatically.

**Google Colab.** Upload `notebook/analysis.ipynb`, `analysis.py` and `data/prices.csv` (keep the `data/` folder), then Run All.

**Deploy (optional).** Push the repo to GitHub, then create an app on [Streamlit Community Cloud](https://streamlit.io/cloud) with main file `app/streamlit_app.py`.

**Optional AI summary.** Set the environment variable `ANTHROPIC_API_KEY` and the app shows a button that asks Claude for a plain-language risk summary. Without the key, the app works exactly the same and just hides that button.

## What's in the repo

| File | What it does |
|---|---|
| `analysis.py` | All shared functions: download with CSV fallback, cleaning (with log), returns, volatility, **our own `max_drawdown()`**, **beta via `LinearRegression`**, portfolio weights, Sharpe, findings and recommendations |
| `notebook/analysis.ipynb` | Business question, data loading, cleaning, analysis (Q1-Q5 + beta), 15 charts, recommendations, conclusions |
| `app/streamlit_app.py` | Portfolio Dashboard: collapsible sidebar controls, live Market Heatmap popover (Yahoo Finance 1-day quotes), currency switch ($/₩/local), quick picks, benchmark, period buttons, weighting rule, KPI cards, key insights, stock cards, scorecard, yearly heatmap, risk, diversification, beta, automatic Key numbers & FAQ (rule-based Python, no AI), investment calculator (monthly top-ups on real history + a simple projection), glossary, CSV download |
| `app/ui.py` | Dashboard look and feel: colour palette (chosen by job, colour-blind checked), CSS, cards, chart style |
| `build_docs.py` | Builds `report/report.pdf` (and `report.md`) with every number computed from the data |
| `data/prices.csv` | Raw daily adjusted close prices from Yahoo Finance (232 KB) |
| `data/fx_usdkrw.csv` | Raw daily USD/KRW rate (Yahoo `KRW=X`), used for the currency conversion |
| `data/prices_clean.csv` / `prices_clean_usd.csv` / `returns_clean_usd.csv` | Cleaned prices (local currency and US dollars) and the daily US-dollar returns every result uses |
| `data/cleaning_log.csv` / `outliers_review.csv` | The 8 cleaning steps (rows before/after) and the 3 outliers we reviewed |
| `data/CLEANING_REPORT.md` | How and why we cleaned the data, step by step |
| `export_clean_data.py` | Rebuilds every cleaned file in `data/` from the raw CSVs |
| `report/` | `report.pdf` (6 pages), `report.md`, `figures/` (charts saved by the notebook + a dashboard screenshot) |
| `slides/` | `slides.pptx` (13 slides + 3 backup, presenter script in the speaker notes), `slides.pdf`, and the scripts that build them: `export_slide_data.py` (numbers), `build_slides.js` (deck) and the hand-drawn figures (`fig_*.png`, `qr.png`) |
| `assets/fonts/` | Inter font used by the PDF report (SIL Open Font License) |
| `ai_log.md` / `ai_log.pdf` | AI-use log: 13 key prompts, what we kept or changed, and the AI errors we caught |
| `contribution_sheet.md` / `contribution_sheet.pdf` | Who did what, signed by all three members |
| `tests/test_analysis.py` | Unit tests for `analysis.py` (drawdown, Sortino downside deviation, Carino attribution, FX conversion, beta, cleaning, live quotes) and `app/ui.py` |
| `requirements.txt` / `requirements-dev.txt` | Libraries for the app / extra libraries for the notebook and the PDF builder |

## Assumptions

- Risk-free rate **3%** per year (for the Sharpe ratio)
- **252** trading days per year (for annualising)
- Everything (notebook, report, slides, dashboard) in **US dollars** by default. Korean prices are converted with the daily USD/KRW rate, so returns include the currency move a dollar investor would have had. In the dashboard you can switch to ₩ or local currency. Beta always uses local-currency returns, so currency moves don't blur it.
- Daily rebalancing to the target weights, no fees or taxes
- Beta: Korean stocks against **KOSPI** and US stocks against the **S&P 500**. The markets trade at different hours, so same-day comparisons across them understate beta.

## Checklist against the brief

- 9 stocks (6-10), 3 sectors, 4 Korean `.KS` stocks, 2 benchmarks, 5 years of daily data, CSV fallback
- 8 logged cleaning steps (step, reason, rows before, rows after) and an outlier review
- Q1-Q4 answered, plus Q5 (60-day rolling volatility, events checked against the data)
- 15 charts across 7+ types (line, bar, box, histogram, heatmap, drawdown area, scatter with regression) and 2 interactive Plotly charts in the notebook
- `melt` + `merge`, `pivot_table`, `resample`, `rolling`, and our own max drawdown function
- Beta by linear regression with an 80/20 train/test check
- 4 recommendations, each tied to a number
- Stretch goals: 50/200-day moving averages, inverse-volatility weights, optional LLM summary

*Educational analysis of historical data, not investment advice.*
