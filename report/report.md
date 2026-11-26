# Korea vs US tech since COVID: what would a 5-year portfolio have done?

Team 6, Python Panthers: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov. Programming for Business Analytics (400244-001), instructor Otabek Juraev.

Data: Yahoo Finance daily adjusted prices, 2021-11-29 to 2026-11-25 (1290 trading days). Educational analysis of historical data, not investment advice.


## 1. Business question

We act as junior analysts at an investment advisory firm. A client asks how a mix of Korean and US stocks would have performed over the last five years, and how risky it was. Our story compares Korean tech (Samsung Electronics, SK Hynix, Naver) with US tech (Apple, Nvidia, Microsoft), and adds KB Financial, JPMorgan Chase and Exxon Mobil for sector diversification: 9 stocks, 3 sectors, 2 markets, benchmarked against the S&P 500 and KOSPI. We answer: (1) performance vs the benchmark, (2) volatility and maximum drawdown, (3) correlation and diversification, (4) an equal-weight portfolio vs the benchmark, and (5) when risk rose. The required model is beta, estimated by linear regression.

Assumptions: risk-free rate 3% per year; 252 trading days per year; returns in local currency (KRW for Korean stocks, USD for US stocks, no currency conversion); daily rebalancing; no fees or taxes.


## 2. Data and cleaning

We downloaded 9 stocks and 2 indices with yfinance and saved them to data/prices.csv, so the analysis still runs if the download fails. Korean and US markets have different holidays, and the latest row was incomplete, so we cleaned the data in eight logged steps. We also melted the wide price table into long format and merged a sector table (to group by market and sector), and resampled to monthly returns for the time-based analysis.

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

Outlier check: 3 daily moves larger than 25% were flagged. In each case the home index also moved strongly that day, so these were real market-wide moves and we kept them. Deleting them would understate risk. One data-quality note: Yahoo reports an identical SK Hynix price on 15-17 March 2022 although KOSPI moved, probably a provider glitch affecting two daily returns.


## 3. Q1: Performance over five years

![Growth of $1,000 per stock (log scale). SK Hynix turned $1,000 into $9,407; Naver shrank it to $419.](figures/01_growth_lines.png)

*Growth of $1,000 per stock (log scale). SK Hynix turned $1,000 into $9,407; Naver shrank it to $419.*

7 of 9 stocks beat their home index. The headline comparison: $1,000 in an equal-weight Korean tech basket became $2,657 (volatility 37.4%), while US tech became $2,962 (volatility 30.1%). US tech came out ahead, but the spread inside Korea was huge: SK Hynix returned +841% while Naver returned -58%.

| Stock | Mkt | Sector | 5y total | CAGR | Vol | Sharpe | Max DD | Beta |
|---|---|---|---|---|---|---|---|---|
| SK Hynix | KR | Tech | +841% | 54.9% | 56.0% | 0.93 | -64.7% | 1.52 |
| Nvidia | US | Tech | +376% | 35.6% | 53.3% | 0.61 | -66.3% | 2.23 |
| KB Financial | KR | Finance | +241% | 27.1% | 35.1% | 0.69 | -31.8% | 0.48 |
| Exxon Mobil | US | Energy | +205% | 24.4% | 26.2% | 0.81 | -20.5% | 0.35 |
| Samsung Electronics | KR | Tech | +164% | 20.9% | 42.2% | 0.42 | -52.0% | 1.23 |
| Apple | US | Tech | +132% | 17.9% | 27.7% | 0.54 | -33.4% | 1.14 |
| JPMorgan Chase | US | Finance | +121% | 16.8% | 24.1% | 0.57 | -37.9% | 0.88 |
| Microsoft | US | Tech | +55% | 8.9% | 28.1% | 0.21 | -37.0% | 1.13 |
| Naver | KR | Tech | -58% | -15.6% | 40.3% | -0.46 | -61.7% | 0.59 |
| S&P 500 | index | - | +56% | 9.1% | 17.1% | 0.36 | -25.4% | 1.00 |
| KOSPI | index | - | +60% | 9.6% | 30.0% | 0.22 | -48.5% | 1.00 |


## 4. Q2: Volatility and maximum drawdown

Volatility is the annualised standard deviation of daily returns. Maximum drawdown is the largest fall from a previous peak, computed with a function we wrote ourselves (it walks through the series once, keeping the running peak). SK Hynix was the most volatile stock (56.0% a year, worst drawdown -64.7%); JPMorgan Chase was the calmest (24.1%). The S&P 500's volatility was 17.1%.

![Annual volatility and maximum drawdown per stock.](figures/04_vol_drawdown_bar.png)

*Annual volatility and maximum drawdown per stock.*

![Drawdown of the equal-weight portfolio vs the S&P 500. Worst portfolio drawdown: -28.4% vs -25.4%.](figures/07_drawdown_area.png)

*Drawdown of the equal-weight portfolio vs the S&P 500. Worst portfolio drawdown: -28.4% vs -25.4%.*


## 5. Q3: How closely do the stocks move together?

![Correlation of daily returns.](figures/08_correlation_heatmap.png)

*Correlation of daily returns.*

Stocks move mostly with their own market: average correlation is 0.36 among Korean stocks and 0.30 among US stocks, but only 0.03 across the two markets. Part of this is real (different economies, currencies, investors) and part is time zones: Seoul closes before New York opens, so Korea reacts to US news the next day. For a client, the low cross-market correlation means Korean and US stocks rarely fall on the same day, which makes a mixed portfolio smoother.


## 6. Q4: Equal-weight portfolio vs the benchmark

![$1,000 invested five years ago: equal-weight portfolio $3,346, S&P 500 $1,563, KOSPI $1,600.](figures/09_money_chart.png)

*$1,000 invested five years ago: equal-weight portfolio $3,346, S&P 500 $1,563, KOSPI $1,600.*

| Portfolio / index | CAGR | Volatility | Sharpe | Max drawdown | $1,000 becomes |
|---|---|---|---|---|---|
| Equal weight | 26.6% | 19.3% | 1.22 | -28.4% | $3,346 |
| Inverse volatility | 24.0% | 17.1% | 1.23 | -25.2% | $3,012 |
| S&P 500 | 9.1% | 17.1% | 0.36 | -25.4% | $1,563 |
| KOSPI | 9.6% | 30.0% | 0.22 | -48.5% | $1,600 |

The equal-weight portfolio returned 26.6% a year with 19.3% volatility, a Sharpe ratio of 1.22 against 0.36 for the S&P 500. Its volatility was close to the S&P 500's even though most individual stocks were far more volatile. That is diversification at work. The inverse-volatility rule (stretch goal) gives calmer stocks more weight.


## 7. Required model: beta

Beta is the slope of a linear regression (scikit-learn LinearRegression) of a stock's daily returns on its benchmark's daily returns. A beta of 1.5 means that when the market moved 1%, the stock tended to move about 1.5%. We regress Korean stocks on KOSPI and US stocks on the S&P 500. Nvidia has the highest beta (2.23); Exxon Mobil the lowest (0.35).

![Left: beta of each stock (red = moves more than the market). Right: Nvidia's daily returns against its index, with the fitted regression line.](figures/11_beta.png)

*Left: beta of each stock (red = moves more than the market). Right: Nvidia's daily returns against its index, with the fitted regression line.*

Why the home index matters: Samsung Electronics's beta is 1.23 against KOSPI but only 0.23 against the S&P 500 on the same calendar date, because the two markets are not open at the same time. Train/test check: fitting beta on the first 80% of days, the line still explained more than 30% of daily moves in the last 20% for 3 of 9 stocks (Samsung Electronics, SK Hynix, Nvidia). For the others, the link to the market changed in the final year, so a single beta should be used with caution.


## 8. Q5 (extra credit): When did risk rise?

![60-day rolling volatility. KOSPI peaked at 81% (2026-08-06); S&P 500 at 33% (2025-05-13).](figures/13_rolling_vol.png)

*60-day rolling volatility. KOSPI peaked at 81% (2026-08-06); S&P 500 at 33% (2025-05-13).*

We matched risk spikes to well-documented events and checked each date against our own data: the June 2022 bear market and the Fed's 0.75-point hike, the August 5, 2024 yen carry-trade sell-off (KOSPI -8.8% that day), the January 27, 2025 DeepSeek sell-off (Nvidia -17.0%), and the April 2025 US tariff shock (S&P 500 -4.8% on April 3, +9.5% on the April 9 pause). The largest spikes in 2026 are not yet matched to a verified event. We mark them 'to verify' rather than guess.


## 9. Recommendations

- Mix Korean and US stocks instead of holding one market: Cross-market correlation is only 0.03. Korea-only (equal weight) had 31.9% volatility and US-only 21.9%; the combined portfolio had 19.3% with a higher annual return (26.6% vs 24.6% and 24.3%).
- For a cautious client, weight by inverse volatility: Volatility falls from 19.3% to 17.1% and max drawdown from -28.4% to -25.2%, at a cost of 2.6 percentage points of annual return (Sharpe 1.22 -> 1.23).
- Cap the most volatile stock (SK Hynix): Moving 20% of the portfolio from SK Hynix (56% volatility) to JPMorgan Chase (24%) would have cut volatility from 19.3% to 17.4%, with annual return changing from 26.6% to 21.4%.
- Treat high-beta stocks as the risk drivers: Nvidia (beta 2.23) amplifies market moves, Exxon Mobil (beta 0.35) dampens them. Clients who cannot tolerate deep drops should hold more low-beta names.

Estimates use the past five years and assume daily rebalancing without costs. Past performance does not guarantee future results. Educational analysis, not investment advice.


## 10. Limitations

- Local-currency returns: a US investor in Korean stocks would also have carried KRW/USD risk.
- Hindsight bias: the nine stocks are large, well-known companies today.
- Five years is roughly one market cycle; beta and correlation change over time.
- No fees, taxes or slippage; daily rebalancing is a simplification.
