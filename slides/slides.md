# Slide outline (12-minute talk)

## Slide 1: Korea vs US tech since COVID: what would a 5-year portfolio have done?

- Team 6, Python Panthers: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov
- Programming for Business Analytics (400244-001), instructor Otabek Juraev
- Data: Yahoo Finance, 2021-11-29 to 2026-11-25
- Educational analysis, not investment advice

---

## Slide 2: The client's question

- We are junior analysts at an investment advisory firm
- Client: "How would a mix of Korean and US stocks have done over 5 years, and how risky was it?"
- 9 stocks, 3 sectors (Tech, Finance, Energy), 2 markets, benchmarks S&P 500 and KOSPI
- Assumptions: risk-free 3%, 252 days/yr, local currency

---

## Slide 3: Data and cleaning: 8 logged steps

- 1291 clean trading days after aligning KR and US calendars
- Forward-fill gaps of 3 days or less (different holidays), drop incomplete last row
- 3 moves > 25% flagged and kept (whole market moved)
- Melt + merge with a sector table; monthly resample

---

## Slide 4: Q1: Korea vs US tech

- KR tech basket: $1,000 -> $2,657
- US tech basket: $1,000 -> $2,962
- Best: SK Hynix +841%, worst: Naver -58%

![Q1: Korea vs US tech](../report/figures/01_growth_lines.png)

---

## Slide 5: Q2: Who was most volatile?

- SK Hynix: 56.0% volatility, max drawdown -64.7%
- Calmest: JPMorgan Chase (24.1%)
- Max drawdown: our own hand-written function

![Q2: Who was most volatile?](../report/figures/04_vol_drawdown_bar.png)

---

## Slide 6: Q3: Correlation and diversification

- Within Korea 0.36, within US 0.30
- Korea vs US only 0.03: rarely fall on the same day
- Partly time zones: Seoul closes before New York opens

![Q3: Correlation and diversification](../report/figures/08_correlation_heatmap.png)

---

## Slide 7: Q4: The money chart

- Equal-weight portfolio: $1,000 -> $3,346
- S&P 500: $1,563, KOSPI: $1,600
- Sharpe 1.22 vs 0.36 (S&P 500)

![Q4: The money chart](../report/figures/09_money_chart.png)

---

## Slide 8: Beta: who moves harder than the market?

- Nvidia: beta 2.23 -> moves ~2.2% when the market moves 1%
- Exxon Mobil: beta 0.35 (dampens the market)
- Linear regression of daily returns on the home index

![Beta: who moves harder than the market?](../report/figures/11_beta.png)

---

## Slide 9: Why the home index matters

- Samsung Electronics: beta 1.23 vs KOSPI, 0.23 vs S&P 500
- Different trading hours make same-day comparison misleading
- Train/test (80/20): beta held up for 3 of 9 stocks

![Why the home index matters](../report/figures/12_beta_timezone.png)

---

## Slide 10: Q5: When did risk rise?

- Verified: June 2022 Fed hike, Aug 2024 yen carry unwind, Apr 2025 tariff shock
- 2026 spikes: marked 'to verify', not guessed

![Q5: When did risk rise?](../report/figures/13_rolling_vol.png)

---

## Slide 11: Recommendations

- Mix Korean and US stocks instead of holding one market: Cross-market correlation is only 0.03. Korea-only (equal weight) had 31.9% volatility and US-only 21.9%; the combined portfolio had 19.3% with a higher annual return (26.6% vs 24.6% and 24.3%).
- For a cautious client, weight by inverse volatility: Volatility falls from 19.3% to 17.1% and max drawdown from -28.4% to -25.2%, at a cost of 2.6 percentage points of annual return (Sharpe 1.22 -> 1.23).
- Cap the most volatile stock (SK Hynix): Moving 20% of the portfolio from SK Hynix (56% volatility) to JPMorgan Chase (24%) would have cut volatility from 19.3% to 17.4%, with annual return changing from 26.6% to 21.4%.

---

## Slide 12: Live demo and conclusion

- Streamlit dashboard: pick stocks, weights, dates, benchmark
- Answer: US tech won, but a KR + US mix beat both baskets ($3,346) with lower risk
- Diversify across markets, cap high-beta names
- Educational analysis, not investment advice

---
