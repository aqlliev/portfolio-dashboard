# Korea vs US tech since COVID: what would a 5-year portfolio have done?

Team 6, Python Panthers: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov. Programming for Business Analytics (400244-001), instructor Otabek Juraev.

Data: Yahoo Finance daily adjusted prices, 2021-11-29 to 2026-11-25 (1290 trading days). All results in US dollars. Educational analysis of historical data, not investment advice.

- **$3,227** what $1,000 in the equal-weight portfolio became
- **$1,563** the same $1,000 in the S&P 500
- **1.11** Sharpe ratio (S&P 500: 0.36)
- **-33.9%** worst fall (S&P 500: -25.4%)


## 1. The client's question and our answer

We act as junior analysts at an investment advisory firm. A client asks how a mix of Korean and US stocks would have performed over the last five years, and how risky it was. We compare Korean tech (Samsung Electronics, SK Hynix, Naver) with US tech (Apple, Nvidia, Microsoft), and add KB Financial, JPMorgan Chase and Exxon Mobil for sector diversification: 9 stocks, 3 sectors, 2 markets, benchmarked against the S&P 500 and KOSPI. The short answer:

- US tech came out ahead: $1,000 in an equal-weight Korean tech basket became $2,356, in US tech $2,962.
- Mixing both markets worked better than either alone: the 9-stock equal-weight portfolio turned $1,000 into $3,227 (25.7% a year), against $1,563 for the S&P 500, with a similar level of risk (20.5% vs 17.1% volatility).
- Korean and US stocks barely move together on the same day (correlation 0.02), which is why the mix was smooth even though most single stocks were very volatile.
- The ride was not calm: the portfolio fell -33.9% at its worst, and single stocks swung far more (SK Hynix: 58.7% a year).

Assumptions: risk-free rate 3% a year; 252 trading days a year; daily rebalancing; no fees or taxes. Returns are in US dollars: Korean prices are converted with the daily USD/KRW rate, which moved from 1,190 to 1,343 won per dollar over the period. Beta uses local-currency returns, so currency swings do not blur how a stock moves with its own market.


## 2. Data and cleaning

We downloaded 9 stocks and 2 indices with yfinance and saved them to data/prices.csv (plus data/fx_usdkrw.csv for the exchange rate), so the analysis still runs if the download fails. Korean and US markets have different holidays, and the latest row was incomplete, so we cleaned the data in eight logged steps. We also melted the wide price table into long format and merged a sector table (to group by market and sector), and resampled to monthly returns for the time-based analysis.

| # | Step | Reason | Before | After |
|---|---|---|---|---|
| 1 | Fix dtypes and sort by date | CSV stores text; we need dates and float prices in order | 1296 | 1296 |
| 2 | Remove duplicate dates | a date appearing twice would double-count a return | 1296 | 1296 |
| 3 | Zero/negative prices -> NaN (0 cells) | a price can never be <= 0, so it is a data error | 1296 | 1296 |
| 4 | Drop rows with no prices at all | dates with no trading anywhere carry no information | 1296 | 1296 |
| 5 | Drop incomplete last row(s) | the latest day was missing US prices (market not closed yet) | 1296 | 1295 |
| 6 | Forward-fill gaps of <=3 days (619 cells) | KR and US holidays differ; a closed market keeps its last price | 1295 | 1295 |
| 7 | Drop remaining NaN rows | every return needs a price for all tickers on both days | 1295 | 1291 |
| 8 | Flag daily moves > 25% (3 found) | could be data errors; the home index moved strongly the same day, so we keep them | 1291 | 1291 |

Outlier check: 3 daily moves larger than 25% were flagged. In each case the home index also moved strongly that day, so these were real market-wide moves and we kept them; deleting them would understate risk. Data-quality note: Yahoo reports an identical SK Hynix price on 15-17 March 2022 although KOSPI moved, probably a provider glitch affecting two daily returns.


## 3. Q1: Performance over five years

![Growth of $1,000 per stock (log scale, US dollars). SK Hynix turned $1,000 into $8,339; Naver shrank it to $372.](figures/01_growth_lines.png)

*Growth of $1,000 per stock (log scale, US dollars). SK Hynix turned $1,000 into $8,339; Naver shrank it to $372.*

7 of 9 stocks beat their home index. The spread inside Korea was huge: SK Hynix returned +734% while Naver returned -63%. That spread is the first argument for holding several stocks rather than betting on one.

| Stock | Mkt | Sector | 5y total | CAGR | Vol | Sharpe | Max DD | Beta |
|---|---|---|---|---|---|---|---|---|
| SK Hynix | KR | Tech | +734% | 51.3% | 58.7% | 0.82 | -59.7% | 1.52 |
| Nvidia | US | Tech | +376% | 35.6% | 53.3% | 0.61 | -66.3% | 2.23 |
| Exxon Mobil | US | Energy | +205% | 24.4% | 26.2% | 0.81 | -20.5% | 0.35 |
| KB Financial | KR | Finance | +202% | 24.1% | 38.2% | 0.55 | -43.0% | 0.48 |
| Samsung Electronics | KR | Tech | +134% | 18.1% | 45.4% | 0.33 | -45.7% | 1.23 |
| Apple | US | Tech | +132% | 17.9% | 27.7% | 0.54 | -33.4% | 1.14 |
| JPMorgan Chase | US | Finance | +121% | 16.8% | 24.1% | 0.57 | -37.9% | 0.88 |
| Microsoft | US | Tech | +55% | 8.9% | 28.1% | 0.21 | -37.0% | 1.13 |
| Naver | KR | Tech | -63% | -17.6% | 43.0% | -0.48 | -67.3% | 0.59 |
| S&P 500 | index | - | +56% | 9.1% | 17.1% | 0.36 | -25.4% | 1.00 |
| KOSPI | index | - | +42% | 7.1% | 34.0% | 0.12 | -42.0% | 1.00 |


## 4. Q2: Volatility and maximum drawdown

Volatility is the annualised standard deviation of daily returns. Maximum drawdown is the largest fall from a previous peak, computed with a function we wrote ourselves (it walks through the series once, keeping the running peak). SK Hynix was the most volatile stock (58.7% a year, worst drawdown -59.7%); JPMorgan Chase was the calmest (24.1%). The S&P 500's volatility was 17.1%, and the equal-weight portfolio's worst drawdown was -33.9% against -25.4% for the S&P 500.

![Annual volatility and maximum drawdown per stock.](figures/04_vol_drawdown_bar.png)

*Annual volatility and maximum drawdown per stock.*


## 5. Q3: How closely do the stocks move together?

![Correlation of daily returns (US dollars).](figures/08_correlation_heatmap.png)

*Correlation of daily returns (US dollars).*

Stocks move mostly with their own market: average correlation is 0.44 among Korean stocks and 0.30 among US stocks, but only 0.02 across the two markets. Part of this is real (different economies, currencies, investors) and part is time zones: Seoul closes before New York opens, so Korea reacts to US news the next day. For the client, the low cross-market correlation means Korean and US stocks rarely fall on the same day, which makes a mixed portfolio smoother.


## 6. Q4: Equal-weight portfolio vs the benchmark

![$1,000 invested five years ago: equal-weight portfolio $3,227, S&P 500 $1,563, KOSPI $1,418.](figures/09_money_chart.png)

*$1,000 invested five years ago: equal-weight portfolio $3,227, S&P 500 $1,563, KOSPI $1,418.*

| Portfolio / index | CAGR | Volatility | Sharpe | Max drawdown | $1,000 becomes |
|---|---|---|---|---|---|
| Equal weight | 25.7% | 20.5% | 1.11 | -33.9% | $3,227 |
| Inverse volatility | 23.4% | 17.7% | 1.15 | -29.5% | $2,933 |
| S&P 500 | 9.1% | 17.1% | 0.36 | -25.4% | $1,563 |
| KOSPI | 7.1% | 34.0% | 0.12 | -42.0% | $1,418 |

The equal-weight portfolio returned 25.7% a year with 20.5% volatility, a Sharpe ratio of 1.11 against 0.36 for the S&P 500. Its volatility stayed close to the S&P 500's even though most individual stocks were far more volatile: diversification at work. The inverse-volatility rule (stretch goal) gives calmer stocks more weight and trades some return for less risk.


## 7. Required model: beta

Beta is the slope of a linear regression (scikit-learn LinearRegression) of a stock's daily returns on its benchmark's daily returns. A beta of 1.5 means that when the market moved 1%, the stock tended to move about 1.5%. We regress Korean stocks on KOSPI and US stocks on the S&P 500. Nvidia has the highest beta (2.23); Exxon Mobil the lowest (0.35).

![Left: beta of each stock (red = moves more than the market). Right: Nvidia's daily returns against its index, with the fitted regression line.](figures/11_beta.png)

*Left: beta of each stock (red = moves more than the market). Right: Nvidia's daily returns against its index, with the fitted regression line.*

Why the home index matters: Samsung Electronics's beta is 1.23 against KOSPI but only 0.23 against the S&P 500 on the same calendar date, because the two markets are never open at the same time. Train/test check: fitting beta on the first 80% of days, the line still explained more than 30% of daily moves in the last 20% for 3 of 9 stocks (Samsung Electronics, SK Hynix, Nvidia). For the others the link to the market changed in the final year, so a single beta should be used with caution.


## 8. Q5 (extra credit): When did risk rise?

![60-day rolling volatility. KOSPI peaked at 86% (06 Aug 2026); S&P 500 at 33% (13 May 2025).](figures/13_rolling_vol.png)

*60-day rolling volatility. KOSPI peaked at 86% (06 Aug 2026); S&P 500 at 33% (13 May 2025).*

We matched risk spikes to well-documented events and checked each date against our own data (local-currency returns): the June 2022 bear market and the Fed's 0.75-point hike, the 5 August 2024 yen carry-trade sell-off (KOSPI -8.8% that day), the 27 January 2025 DeepSeek sell-off (Nvidia -17.0%), and the April 2025 US tariff shock (S&P 500 -4.8% on 3 April, +9.5% on the 9 April pause). The biggest spike of the whole period came in July 2026: KOSPI fell -10.8% on 28 July ('Black Tuesday', chip stocks sold on AI peak-out fears) and then posted its largest one-day gain on record, +17.9%, on 31 July. Our data matches the closing moves reported by the Korea Herald, Edaily and the Korea Times (see Sources).


## 9. The Portfolio Dashboard

The Streamlit dashboard lets the client test their own mix: pick stocks (or a quick preset such as Korea only), choose the benchmark, the period (1 to 5 years or custom), the weighting rule (equal, inverse volatility or custom sliders) and the currency (US dollar, Korean won or local). Every number updates: KPI cards with benchmark comparisons, plain-English key insights, a stock board with one card per company, a full scorecard (Sharpe, Sortino, Calmar, VaR, best and worst day), risk, correlation and beta tabs, a glossary and a CSV download. With the default settings, $10,000 grows to $32,268, the same result as in this report. Live link: panthers-portfolio-dashboard.streamlit.app

![Dashboard overview: KPI cards, insight banner and the bottom tab bar.](figures/16_dashboard_overview.png)

*Dashboard overview: KPI cards, insight banner and the bottom tab bar.*


## 10. Recommendations

- Mix Korean and US stocks instead of holding one market: Cross-market correlation is only 0.02. Korea-only (equal weight) had 35.7% volatility and US-only 21.9%; the combined portfolio had 20.5% with a higher annual return (25.7% vs 21.7% and 24.3%).
- For a cautious client, weight by inverse volatility: Volatility falls from 20.5% to 17.7% and max drawdown from -33.9% to -29.5%, at a cost of 2.3 percentage points of annual return (Sharpe 1.11 -> 1.15).
- Cap the most volatile stock (SK Hynix): Moving 20% of the portfolio from SK Hynix (59% volatility) to JPMorgan Chase (24%) would have cut volatility from 20.5% to 18.0%, with annual return changing from 25.7% to 20.8%.
- Treat high-beta stocks as the risk drivers: Nvidia (beta 2.23) amplifies market moves, Exxon Mobil (beta 0.35) dampens them. Clients who cannot tolerate deep drops should hold more low-beta names.

Estimates use the past five years and assume daily rebalancing without costs. Past performance does not guarantee future results. Educational analysis, not investment advice.


## 11. Limitations

- Currency: results are for a US-dollar investor. A Korean investor (in won) would see different numbers; the dashboard can switch currency.
- Hindsight bias: the nine stocks are large, well-known companies today.
- Five years is roughly one market cycle; beta and correlation change over time.
- No fees, taxes or slippage; daily rebalancing is a simplification.


## Sources

- [Yahoo Finance via yfinance: daily adjusted close prices and USD/KRW (ticker KRW=X)](https://finance.yahoo.com)
- [Korea Herald, 28 Jul 2026: Kospi plunges 10.8% in 'war-level' shock](https://mbiz.heraldcorp.com/article/10823181)
- [Edaily, 28 Jul 2026: KOSPI closes down 10.84% on 'Black Tuesday'](https://en.edaily.co.kr/news/eda202607285659/)
- [Korea Herald, 31 Jul 2026: Kospi surges record 17.9% in single day](https://mbiz.heraldcorp.com/article/10827340)
- [Korea Times, 31 Jul 2026: KOSPI rockets 18% in record-breaking rally](https://koreatimes.co.kr/economy/20260731/kospi-rockets-18-in-record-breaking-rally)
- [Live dashboard](https://panthers-portfolio-dashboard.streamlit.app/)
