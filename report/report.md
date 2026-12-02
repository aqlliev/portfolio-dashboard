# Korea vs US tech since COVID: what would a 5-year portfolio have done?

Team 6 (Python Panthers) — Authors: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov. Programming for Business Analytics (400244-001), instructor Otabek Juraev.

Data: Yahoo Finance daily prices, 2021-11-29 to 2026-11-25 (1,294 trading days). All money amounts are in US dollars. Live web app: panthers-portfolio-dashboard.streamlit.app · Repo: github.com/aqlliev/portfolio-dashboard. This is a student project analysing past data, not investment advice.

- **$3,229** what $1,000 in our 9-stock portfolio became
- **$1,563** what $1,000 in the S&P 500 index became
- **1.11** Sharpe ratio, return per unit of risk (S&P 500: 0.36)
- **-33.9%** worst fall from a high point (S&P 500: -25.4%)


## 1. The question and our short answer

In this project we act as junior analysts at an investment advisory firm. A client asks us: if I had invested in a mix of Korean and US stocks five years ago, right after the COVID crash, how would it have gone, and how risky was it? We picked nine well-known companies: three Korean tech firms (Samsung Electronics, SK Hynix, Naver), three US tech firms (Apple, Nvidia, Microsoft), and three others for variety (KB Financial, JPMorgan Chase, Exxon Mobil). We compare them with two market indices, which are like the average of a whole stock market: the S&P 500 for the US and KOSPI for Korea. Our short answer:

- A portfolio with $1,000 split equally across the nine stocks grew to $3,229, about twice the S&P 500 ($1,563). That is 25.6% growth per year, against 9.1%.
- US tech came out ahead: $1,000 split across the three US tech stocks became $2,964; across the three Korean tech stocks, $2,356.
- Mixing the two markets made the ride smoother. A Korean stock and a US stock barely move together on the same day (correlation 0.02, where 0 means no link), so their ups and downs partly cancel out.
- The ride was still bumpy: at its worst the portfolio was 33.9% below its previous high, and single stocks swung much more (SK Hynix about ±59% a year).

How to read our numbers. We use the same seven numbers everywhere in this report, the slides and the dashboard:

| Number | What it means | S&P 500 value |
|---|---|---|
| $1,000 became | What $1,000 invested on day one is worth on the last day | $1,563 |
| Growth per year (CAGR) | The steady yearly growth rate that gives the same end result | 9.1% |
| Yearly swing (volatility) | How much the value typically moves up or down in a year | ±17.1% |
| Worst fall (max drawdown) | The biggest drop from a high point to the next low | -25.4% |
| Sharpe ratio | Return above a safe 3% rate, per unit of swing. Above 1 is good | 0.36 |
| Correlation | Do two stocks move together on the same day? 1 = always, 0 = no link | - |
| Beta | When the market moves 1%, how many % the stock tends to move | 1.00 (by definition) |

Assumptions: the 'safe' rate for the Sharpe ratio is 3% a year; a year has 252 trading days; the portfolio is rebalanced every day to keep equal weights; no fees or taxes. Korean prices are converted to dollars with each day's exchange rate (it moved from 1,190 to 1,343 won per dollar, so the won got weaker). Beta is the one exception: there we use each stock's own currency, so exchange-rate moves don't blur the result.


## 2. Data and cleaning

We downloaded daily prices with the yfinance library and saved them to CSV files, so our notebook and dashboard still work if the download fails. Korea and the US have different holidays, so the raw table had gaps and an unfinished last row. We cleaned it in eight steps and wrote down the reason and the row count for each:

| # | Step | Reason | Before | After |
|---|---|---|---|---|
| 1 | Fix dtypes and sort by date | CSV stores text; we need dates and float prices in order | 1296 | 1296 |
| 2 | Remove duplicate dates | a date appearing twice would double-count a return | 1296 | 1296 |
| 3 | Zero/negative prices -> NaN (0 cells) | a price can never be <= 0, so it is a data error | 1296 | 1296 |
| 4 | Drop rows with no prices at all | dates with no trading anywhere carry no information | 1296 | 1296 |
| 5 | Drop incomplete last row(s) | the latest day was missing US prices (market not closed yet) | 1296 | 1295 |
| 6 | Forward-fill gaps of <=5 days (619 cells) | KR and US holidays differ; a closed market keeps its last price | 1295 | 1295 |
| 7 | Drop remaining NaN rows | every return needs a price for all tickers on both days | 1295 | 1295 |
| 8 | Flag daily moves > 25% (3 found) | could be data errors; the home index moved strongly the same day, so we keep them | 1295 | 1295 |

We also checked unusually large moves: 3 daily moves were bigger than 25%. On each of those days the whole Korean market moved strongly too, so they are real events and we kept them (deleting them would hide real risk). One small data issue: Yahoo shows the same SK Hynix price on 15-17 March 2022, which looks like a data provider glitch; it affects only two days.


## 3. How did each stock do?

![What $1,000 in each stock was worth over time (US dollars). The scale is logarithmic, so equal distances mean equal % changes.](figures/01_growth_lines.png)

*What $1,000 in each stock was worth over time (US dollars). The scale is logarithmic, so equal distances mean equal % changes.*

The two chip makers carried the five years: SK Hynix turned $1,000 into $8,339 and Nvidia into $4,760. Both make chips that AI systems need. At the other end, Naver shrank $1,000 to $372. 7 of the 9 stocks beat their own market index. The gap between the best and the worst Korean stock is the first reason not to bet everything on one company. The table summarises every stock:

| Stock | Market | $1,000 became | Growth/yr | Yearly swing | Worst fall | Sharpe | Beta |
|---|---|---|---|---|---|---|---|
| SK Hynix | Korea | $8,339 | 51.1% | ±59% | -59.7% | 0.82 | 1.52 |
| Nvidia | USA | $4,760 | 35.5% | ±53% | -66.3% | 0.61 | 2.23 |
| Exxon Mobil | USA | $3,054 | 24.3% | ±26% | -20.5% | 0.81 | 0.34 |
| KB Financial | Korea | $3,021 | 24.0% | ±38% | -43.0% | 0.55 | 0.48 |
| Samsung Electronics | Korea | $2,342 | 18.0% | ±45% | -45.7% | 0.33 | 1.23 |
| Apple | USA | $2,323 | 17.8% | ±28% | -33.4% | 0.54 | 1.14 |
| JPMorgan Chase | USA | $2,214 | 16.7% | ±24% | -37.9% | 0.57 | 0.87 |
| Microsoft | USA | $1,549 | 8.9% | ±28% | -37.0% | 0.21 | 1.13 |
| Naver | Korea | $372 | -17.5% | ±43% | -67.3% | -0.48 | 0.59 |
| S&P 500 (index) | USA | $1,563 | 9.1% | ±17% | -25.4% | 0.36 | 1.00 |
| KOSPI (index) | Korea | $1,418 | 7.0% | ±34% | -42.0% | 0.12 | 1.00 |


## 4. How risky was each stock?

We look at risk in two ways. Yearly swing (volatility) measures how bumpy the ride is: a stock with ±40% typically lands up to 40% above or below its average yearly return. Worst fall (maximum drawdown) measures the biggest drop from a high point to the next low, which is what an unlucky investor who bought at the top would have felt. We wrote the drawdown function ourselves in Python. SK Hynix was the bumpiest stock (±59% a year, worst fall -59.7%); JPMorgan Chase was the calmest (±24%). For comparison, the S&P 500 swung about ±17% and fell at most -25.4%.

![Left: yearly swing of each stock. Right: its worst fall from a high point.](figures/04_vol_drawdown_bar.png)

*Left: yearly swing of each stock. Right: its worst fall from a high point.*


## 5. Do the stocks move together?

![Correlation of daily returns: 1 = always move together, 0 = no link. Darker red = stronger link.](figures/08_correlation_heatmap.png)

*Correlation of daily returns: 1 = always move together, 0 = no link. Darker red = stronger link.*

Stocks mostly move with their own market. The average correlation is 0.44 among Korean stocks and 0.30 among US stocks, but only 0.02 between a Korean and a US stock. Part of this is real (different economies and investors) and part is time zones: Seoul closes before New York opens, so Korea reacts to US news one day later. For the client, it means a bad day in New York is usually not a bad day in Seoul, which is exactly what makes a mixed portfolio calmer.


## 6. Our portfolio against the market

![What $1,000 invested in November 2021 was worth over time: our equal-split portfolio $3,229, S&P 500 $1,563, KOSPI $1,418.](figures/09_money_chart.png)

*What $1,000 invested in November 2021 was worth over time: our equal-split portfolio $3,229, S&P 500 $1,563, KOSPI $1,418.*

| Portfolio or index | $1,000 became | Growth/yr | Swing | Worst fall | Sharpe | Sortino | VaR 95% |
|---|---|---|---|---|---|---|---|
| Our portfolio (equal split) | $3,229 | 25.6% | ±20.4% | -33.9% | 1.11 | 1.63 | -2.0% |
| 'Calm' portfolio (inverse volatility) | $2,934 | 23.3% | ±17.7% | -29.5% | 1.15 | 1.68 | -1.7% |
| S&P 500 index (USA) | $1,563 | 9.1% | ±17.1% | -25.4% | 0.36 | 0.51 | -1.6% |
| KOSPI index (Korea) | $1,418 | 7.0% | ±34.0% | -42.0% | 0.12 | 0.17 | -3.1% |

Our equal-split portfolio grew 25.6% per year with a yearly swing of ±20.4%. Its Sharpe ratio of 1.11 (Sortino 1.63, 1-day VaR 95% -2.0%) beats the S&P 500 (Sharpe 0.36, Sortino 0.51), showing that the extra return was not just a reward for extra risk. Using Carino compounded attribution (matching the dashboard), SK Hynix contributed +58.7% and Nvidia contributed +44.7% out of the portfolio's +222.9% total return. Single stocks swung between ±24% and ±59% a year, while the mix swung only about ±20%. We also tested a 'Calm' rule (inverse volatility), which puts more money in calmer stocks: it earned a bit less but swung less, fell less, and delivered an even higher Sharpe ratio.


## 7. Our model: beta

Beta answers one question: when the market moves 1%, how much does the stock tend to move? We estimate it with a linear regression (scikit-learn LinearRegression) of each stock's daily returns on its market's daily returns; beta is the slope of the line. Korean stocks are measured against KOSPI and US stocks against the S&P 500. Nvidia has the highest beta, 2.23: on a day the S&P 500 rose 1%, it tended to rise about 2.2%. Exxon Mobil has the lowest, 0.34, so it moved much less than its market.

![Left: beta of each stock (above the dashed line = moves more than its market). Right: Nvidia's daily returns against the S&P 500, with the fitted regression line.](figures/11_beta.png)

*Left: beta of each stock (above the dashed line = moves more than its market). Right: Nvidia's daily returns against the S&P 500, with the fitted regression line.*

Why the home market matters: Samsung Electronics's beta is 1.23 against KOSPI but only 0.22 against the S&P 500 on the same date. That doesn't mean Samsung is safe; the two markets are simply never open at the same time. We also tested whether beta is stable: we fitted it on the first 80% of days and checked it on the last 20%. It still worked well for 3 of 9 stocks (Samsung Electronics, SK Hynix, Nvidia), so a single beta number should be used with care.


## 8. When did risk rise? (extra question)

![Yearly swing measured over the previous 60 trading days. KOSPI peaked at about ±86% (06 Aug 2026); the S&P 500 at ±33% (13 May 2025).](figures/13_rolling_vol.png)

*Yearly swing measured over the previous 60 trading days. KOSPI peaked at about ±86% (06 Aug 2026); the S&P 500 at ±33% (13 May 2025).*

We matched the spikes to well-known events and checked each date in our own data (in local currency): the June 2022 US bear market; the 5 August 2024 yen carry-trade sell-off (KOSPI -8.8% that day); the 27 January 2025 DeepSeek AI news (Nvidia -17.0%); and the April 2025 US tariff shock (S&P 500 -4.8% on 3 April). The biggest spike came in July 2026: KOSPI fell -10.8% on 28 July ('Black Tuesday', when chip stocks were sold on fears that the AI boom had peaked) and then rose +17.9% on 31 July, its biggest one-day gain on record. Our numbers match what the Korea Herald, Edaily and the Korea Times reported (see Sources).


## 9. Our interactive web dashboard

We built and deployed a live Streamlit web app (panthers-portfolio-dashboard.streamlit.app) backed by the exact same analysis.py engine and covered by automated pytest unit tests (tests/test_analysis.py). Clients can expand any of the four collapsible sidebar panels (Portfolio, Compare & period, Strategy, Display) or hide the sidebar completely for full-screen charts. They can choose stocks or quick presets, switch between S&P 500 and KOSPI benchmarks, test 1Y–5Y or custom date ranges, pick Equal, 'Calm' (inverse-volatility), or custom slider weights, and toggle $ USD, ₩ KRW, or Local currency alongside Global (green-up) or Korean (red-up) colour conventions.

A top view switcher moves across six lazy-rendered workspaces — Overview, Stocks, Risk, Diversify, Beta, and Data — covering 3×2 KPI cards, plain-English insights, stock kanban cards, a sortable full scorecard (including textbook Sortino downside deviation, Calmar, and 1-day VaR 95%), Carino compounded return attribution, correlation heatmaps, home-index beta regressions with symmetric timezone warnings, a clean card-based glossary, and CSV export. A top-right Live Market button also opens a dark bento-grid Market Heatmap fetching real-time 1-day stock and index moves from Yahoo Finance (with automatic CSV fallback). Under default settings, $10,000 grows to $32,285, matching this report to the dollar.

![The live Panthers Portfolio Dashboard: collapsible sidebar, top view navigation, Live Market heatmap button, KPI cards, and insights.](figures/16_dashboard_overview.png)

*The live Panthers Portfolio Dashboard: collapsible sidebar, top view navigation, Live Market heatmap button, KPI cards, and insights.*


## 10. What we would tell the client

- Mix both markets instead of holding just one: A Korean and a US stock barely move together (correlation 0.02). Korean stocks alone swung about ±36% a year and US stocks alone ±22%, but the mix only ±20%, and it grew faster (25.6% a year vs 21.6% and 24.3%).
- For a careful client, use the 'Calm' weighting (inverse volatility): Putting more money in calmer stocks cuts the yearly swing from ±20.4% to ±17.7% and the worst fall from 33.9% to 29.5%, for about 2.3 percentage points less growth per year.
- Limit the riskiest stock (SK Hynix): Moving 20% of the money from SK Hynix (swing ±59%) to JPMorgan Chase (±24%) would have cut the portfolio's swing from ±20.4% to ±18.0%. In hindsight it would also have lowered growth from 25.6% to 20.8% a year, because SK Hynix was the best performer: less risk usually means less return.
- Know which stocks magnify the market: Nvidia (beta 2.23) tends to move about 2.2x as much as its market; Exxon Mobil (beta 0.34) moves much less. A client who cannot stand deep drops should hold more low-beta stocks.

These results cover the past five years, with daily rebalancing and no costs. Past results do not guarantee future ones. This is a student analysis, not investment advice.


## 11. Limitations

- Currency: we show a US-dollar investor's view. A Korean investor (in won) would see different numbers; the dashboard can switch currency.
- Hindsight: we chose nine companies that are famous today, which flatters past results.
- Five years is about one market cycle; beta and correlation change over time.
- No fees, taxes or trading costs, and daily rebalancing is a simplification.


## Sources

- [Yahoo Finance via yfinance: daily adjusted close prices and USD/KRW (ticker KRW=X)](https://finance.yahoo.com)
- [Korea Herald, 28 Jul 2026: Kospi plunges 10.8% in 'war-level' shock](https://mbiz.heraldcorp.com/article/10823181)
- [Edaily, 28 Jul 2026: KOSPI closes down 10.84% on 'Black Tuesday'](https://en.edaily.co.kr/news/eda202607285659/)
- [Korea Herald, 31 Jul 2026: Kospi surges record 17.9% in single day](https://mbiz.heraldcorp.com/article/10827340)
- [Korea Times, 31 Jul 2026: KOSPI rockets 18% in record-breaking rally](https://koreatimes.co.kr/economy/20260731/kospi-rockets-18-in-record-breaking-rally)
- [Live dashboard](https://panthers-portfolio-dashboard.streamlit.app/)
- [GitHub repository (source code, notebook, unit tests, report)](https://github.com/aqlliev/portfolio-dashboard)
