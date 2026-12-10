# Data Cleaning Report, Team 6 (Python Panthers)

Programming for Data Analysis (400244-001), instructor Otabek Juraev.

This report explains how we turned the raw Yahoo Finance download into the clean table every result is built on. The cleaning code is `clean()` in `analysis.py`; the same function runs in the notebook, the report and the Streamlit app, so all three use identical data. Run `python export_clean_data.py` to rebuild every file below.

## 1. Files in this folder

| File | What it is | Rows |
|---|---|---|
| `prices.csv` | **Raw** daily adjusted close prices from Yahoo Finance (9 stocks + S&P 500 + KOSPI) | 1,296 |
| `fx_usdkrw.csv` | Raw daily USD/KRW exchange rate from Yahoo Finance | 1,321 |
| `prices_clean.csv` | **Cleaned** prices, each stock in its own currency (Korean stocks and KOSPI in KRW, the rest in USD) | 1,295 |
| `prices_clean_usd.csv` | Cleaned prices with Korean stocks and KOSPI converted to US dollars at each day's rate | 1,295 |
| `returns_clean_usd.csv` | Daily returns in US dollars, the input for every result in the report and slides | 1,294 |
| `cleaning_log.csv` | The 8 cleaning steps: step, reason, rows before, rows after | 8 |
| `outliers_review.csv` | Every daily move above 25% and our decision | 3 |

## 2. The raw data

- **Source:** Yahoo Finance adjusted close (adjusted for splits and dividends), downloaded with `yfinance`.
- **Tickers:** Korea: Samsung Electronics (005930.KS), SK Hynix (000660.KS), Naver (035420.KS), KB Financial (105560.KS). USA: Apple (AAPL), Nvidia (NVDA), Microsoft (MSFT), JPMorgan Chase (JPM), Exxon Mobil (XOM). Benchmarks: S&P 500 (^GSPC), KOSPI (^KS11).
- **Period downloaded:** 26 Nov 2021 to 26 Nov 2026, 1,296 dates, 11 series.
- **Missing cells in the raw table:** 76 for each Korean stock, 75 for KOSPI, 41 for each US stock and the S&P 500. These are almost all holidays: Yahoo puts both markets on one calendar, so a Korean holiday (Chuseok, Lunar New Year) leaves an empty Korean cell on a day the US traded, and the other way round (Thanksgiving, Independence Day).

## 3. The 8 cleaning steps

| # | Step | Why | Rows before | Rows after |
|---|---|---|---|---|
| 1 | Fix data types and sort by date | The CSV stores text; we need real dates and decimal prices in time order | 1,296 | 1,296 |
| 2 | Remove duplicate dates | A date appearing twice would count one day's return twice | 1,296 | 1,296 |
| 3 | Zero or negative prices to missing (0 cells found) | A price can never be 0 or below, so it would be a data error | 1,296 | 1,296 |
| 4 | Drop rows with no prices at all | A date with no trading anywhere carries no information | 1,296 | 1,296 |
| 5 | Drop the incomplete last row | 26 Nov 2026 had Korean prices but no US prices yet (Thanksgiving), so it would give a fake 0% US return | 1,296 | 1,295 |
| 6 | Forward-fill gaps of up to 5 trading days (619 cells) | Korean and US holidays differ; a closed market keeps its last price. 5 days covers the longest Korean holiday so no US trading days are lost | 1,295 | 1,295 |
| 7 | Drop rows still missing any price | Every return needs a price for every ticker on both days | 1,295 | 1,295 |
| 8 | Flag daily moves above 25% (3 found) | A jump that big can be a data error, so we checked each one (section 4) | 1,295 | 1,295 |

**Result:** 1,295 clean price dates from 26 Nov 2021 to 25 Nov 2026, with no missing values. Taking daily returns uses the first date as the starting price, so the analysis covers **1,294 trading days, 29 Nov 2021 to 25 Nov 2026**.

**Why forward-fill and not delete?** Deleting every date where either market was closed would remove 116 days and throw away real US or Korean trading. Forward-filling means a closed market shows a 0% return that day, which is what an investor actually experienced.

**Why a 5-day limit?** A longer fill could hide a real data gap (for example, a stock that stopped trading). Five days is enough for Chuseok and Lunar New Year; nothing in our data needed more.

## 4. Outlier review

We flagged every daily move above ±25% and checked whether the stock's home market moved strongly the same day. If the whole market moved by more than 3%, we treated it as a real event and kept it.

| Date | Stock | Daily move | Home index same day | Decision |
|---|---|---|---|---|
| 31 Jul 2026 | SK Hynix | +30.0% | KOSPI +17.9% | Keep: market-wide event (KOSPI record one-day gain) |
| 31 Jul 2026 | Samsung Electronics | +26.8% | KOSPI +17.9% | Keep: market-wide event |
| 23 Nov 2026 | Nvidia | +31.5% | S&P 500 +4.7% | Keep: the S&P 500 also moved more than 3% that day |

We kept all three. Removing real moves would make the portfolio look calmer than it really was. The July 2026 KOSPI dates were also checked against news reports (Korea Herald, Edaily, Korea Times).

## 5. Currency conversion

Korean prices are in won and US prices in dollars, so they cannot be compared directly. For the main results we convert Korean prices to US dollars:

> price in USD = price in KRW ÷ USD/KRW rate on the same day

The exchange rate is matched to each price date; on a day with no FX quote we use the last known rate. The rate moved from about ₩1,190 to ₩1,343 per dollar over the period, so a Korean stock's dollar return is lower than its won return. Betas are the one exception: they are measured in each stock's local currency against its home index, so exchange-rate moves don't blur them.

## 6. Checks

- `tests/test_analysis.py` checks that the cleaned table has no missing values, all 8 steps are logged, and every stock is present.
- The notebook prints the cleaning log and the outlier table, and was re-run top to bottom with 0 errors.
- The clean data gives the same headline result everywhere: $1,000 equal-weighted in the 9 stocks grows to $3,229 (S&P 500: $1,563; KOSPI: $1,418).
