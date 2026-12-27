# Unified Financial Intelligence (UFI)

One Streamlit app for stock research, screening, backtesting, watchlist and portfolio
analysis, global and Indian markets, economy, crypto, calendars, news and AI reports.
It combines the former TORO AI and GFI applications. Research and education only;
not investment advice.

## Run locally (Windows)

Use Python 3.11 or newer.

```powershell
cd UFI
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Keys

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill it in.

| Name | Needed for | Without it |
|---|---|---|
| `GROQ_API_KEY` | AI reports | AI buttons explain that no key is set |
| `GROQ_MODEL` | optional model override | `openai/gpt-oss-120b` |
| `FINNHUB_API_KEY` | earnings and IPO calendar | that page explains how to enable it |

## Deploy on Streamlit Cloud

1. Push the contents of this folder to a GitHub repository (never `secrets.toml`).
2. In Streamlit Cloud create an app with `app.py` as the main file.
3. Paste the keys under **Settings > Secrets**.

## Data sources

| Data | Source | Cached | Notes |
|---|---|---|---|
| Prices, company data, statements | Yahoo Finance (yfinance) | 5 min / 1 h | Delayed, unofficial, can rate-limit |
| Headlines | Publisher RSS, Google News | 5-10 min | |
| Economy | World Bank | 24 h | Annual, often a year or more behind |
| Crypto | CoinGecko | 5 min | Free tier rate-limits |
| Calendars | Finnhub | 30 min | Coverage depends on plan |
| Announcements | NSE website | 10 min | Often blocks cloud servers |

Unavailable data is shown as unavailable and is never filled in.

## Limits

- Watchlist and portfolio last for the browser session. Export CSV to keep them.
- FII/DII, shareholding and bulk/block deals are links to official pages, not data.
- Screens use daily bars, so there is no true intraday scanner.
- Portfolio history applies today's weights to past prices, without currency effects.

## Structure

```
app.py            entry point and navigation
assets/           company name to ticker table
core/             data, analytics, signals, news, AI (no page layout)
ui/               style, charts, session state
views/            one file per page
tests/            offline tests
.streamlit/       theme and secrets example
```

## Tests

```powershell
pip install pytest
python -m pytest -q
```

The tests use synthetic prices and replace the network. They do not check the live
services or the look of the pages.
