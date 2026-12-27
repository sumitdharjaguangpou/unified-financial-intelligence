# Changes from Phase 7

Paths on the left are Phase 7; on the right is where the work lives now.

## Consolidated

| Phase 7 | Now |
|---|---|
| core/market_data.py, modules/market_data.py | core/data.py |
| core/quant_engine.py, toro_engine/advanced_math.py (statistics) | core/risk.py |
| toro_engine/brain_ultimate.py (indicators, score) | core/indicators.py, core/signals.py |
| toro_engine/regime_models.py | core/regime.py (unused imports removed) |
| core/stock_scanner.py, modules/intelligent_scanner.py | core/scanner.py, views/screener.py |
| toro_engine/backtest_engine.py, backtest_page.py | core/backtest.py, views/backtest.py |
| toro_engine/stocks.py | assets/symbols.json |
| toro_engine/watchlist.py | ui/state.py, views/watchlist.py |
| modules/stock_analysis, company_fundamentals, unified_stock_workspace, unified_research, toro_quantitative, advanced_quantitative; core/unified_stock_engine, intelligence_engine | views/stock.py, core/research.py |
| modules/overview.py | views/dashboard.py |
| modules/global_markets.py, market_intelligence.py | views/markets.py |
| modules/market_news.py, company_news.py, toro_engine/news.py | core/news.py, views/news.py |
| modules/ai_market_intelligence.py, ai_market_impact.py | views/ai_intel.py, core/ai.py |
| modules/corporate_announcements.py, institutional_intelligence.py | views/filings.py |
| modules/crypto.py | views/crypto.py |
| modules/economic_intelligence.py | views/economy.py |
| modules/events_calendar.py | views/events.py |
| core/data_health.py | views/status.py |
| modules/styles.py, toro_engine/ui.py | ui/style.py, ui/components.py |

## New

core/config.py, core/http.py, core/symbols.py, core/portfolio.py, views/compare.py,
views/portfolio.py, tests/conftest.py, tests/test_analytics.py, tests/test_services.py,
.streamlit/secrets.toml.example, CHANGES.md

## Modified in place

app.py, README.md, requirements.txt (scipy removed, minimum versions raised),
.gitignore. .streamlit/config.toml is unchanged.

## Deleted

PHASE3-7 notes; core/research_context.py; toro_engine/about.py (contact page),
chart.py, indices.py, live_data.py, data_manager.py, ui.py; the three old test files
(they tested removed modules).

## Outputs deliberately removed

The old TORO quant panel showed these. They were not validated, and looked more
certain than they were:

- "Win probability", "expected value" and Buy/Avoid verdicts
- Bayesian "up probability"
- Chances of hitting a target or stop, from a simulation with assumed parameters
- Kelly position sizing and suggested target/stop levels

The historical bootstrap range, risk statistics and the 0-100 rule score remain.

## Bugs fixed

- ADX was wrong: a clean uptrend read 100 and a downtrend read blank.
- Company Fundamentals used an undefined variable.
- Run buttons wrote to the sidebar's ticker widget, which Streamlit rejects.
- Monthly resampling used a rule current pandas no longer accepts.
- Dividend yield could be multiplied by 100 twice.
- RSS text was inserted into pages without escaping.
- The backtest ignored open positions, filled on the signal's own close and had
  sliders that did nothing.
- One watchlist file was shared by every visitor.
- Entropy was scaled with mismatched logarithm bases; Sortino used the wrong deviation.
