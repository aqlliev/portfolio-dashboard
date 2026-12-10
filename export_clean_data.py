"""export_clean_data.py - saves the cleaned data and the cleaning log to data/.

    python export_clean_data.py

Outputs (all rebuilt from data/prices.csv with the same clean() used by the notebook and the app):
    data/prices_clean.csv        cleaned daily prices, each stock in its own currency (KRW or USD)
    data/prices_clean_usd.csv    the same prices with Korean stocks converted to US dollars
    data/returns_clean_usd.csv   daily returns in US dollars (what every result in the report uses)
    data/cleaning_log.csv        the 8 cleaning steps: step, reason, rows before, rows after
    data/outliers_review.csv     every daily move above 25% and our keep/drop decision
"""
import analysis as A

raw = A.get_prices()
px, log, outliers = A.clean(raw)
fx = A.load_fx()
usd = A.convert_prices(px, fx, "USD")

px.round(4).to_csv("data/prices_clean.csv", index_label="Date")
usd.round(4).to_csv("data/prices_clean_usd.csv", index_label="Date")
A.daily_returns(usd).round(6).to_csv("data/returns_clean_usd.csv", index_label="Date")
log.to_csv("data/cleaning_log.csv", index=False)
outliers.to_csv("data/outliers_review.csv", index=False)

print(f"raw: {raw.shape[0]} rows -> clean: {px.shape[0]} rows, {px.shape[1]} series")
print(log.to_string(index=False))
