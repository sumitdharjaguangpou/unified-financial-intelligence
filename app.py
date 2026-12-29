"""Unified Financial Intelligence: application entry point."""
import logging

import streamlit as st

st.set_page_config(page_title="Unified Financial Intelligence", page_icon="🌐",
                   layout="wide", initial_sidebar_state="auto")

from ui import splash  # noqa: E402

splash.show()  # first, so it covers the page while the rest loads

from core.symbols import resolve  # noqa: E402
from ui import state, storage, style  # noqa: E402
from views import (  # noqa: E402
    ai_intel, backtest, compare, crypto, dashboard, economy, events, filings,
    markets, news, portfolio, screener, status, stock, watchlist,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("ufi")

NAVIGATION = {
    "Home": [("dashboard", "Dashboard", ":material/dashboard:", dashboard.render)],
    "Markets": [
        ("markets", "Markets", ":material/public:", markets.render),
        ("economy", "Economy", ":material/account_balance:", economy.render_economic_overview),
        ("crypto", "Crypto", ":material/currency_bitcoin:", crypto.render),
        ("events", "Earnings & IPOs", ":material/event:", events.render_events_calendar),
    ],
    "Research": [
        ("stock", "Stock Research", ":material/query_stats:", stock.render),
        ("compare", "Compare", ":material/compare_arrows:", compare.render),
        ("screener", "Screener", ":material/filter_alt:", screener.render),
        ("backtest", "Backtest", ":material/history:", backtest.render),
        ("filings", "Filings & Institutions", ":material/description:", filings.render),
    ],
    "Portfolio": [
        ("watchlist", "Watchlist", ":material/star:", watchlist.render),
        ("portfolio", "Portfolio", ":material/pie_chart:", portfolio.render),
    ],
    "Intelligence": [
        ("news", "News", ":material/newspaper:", news.render),
        ("ai", "AI Market Intelligence", ":material/auto_awesome:", ai_intel.render_ai_market_intelligence),
    ],
    "System": [("status", "Data Status", ":material/monitor_heart:", status.render)],
}

state.init()
style.apply()

sections = {}
for section, pages in NAVIGATION.items():
    sections[section] = []
    for key, title, icon, render in pages:
        page = st.Page(render, title=title, icon=icon, url_path=key, default=key == "dashboard")
        state.PAGES[key] = page
        sections[section].append(page)

current = st.navigation(sections)

st.sidebar.text_input(
    "Active ticker or company", key="symbol_box", on_change=state.on_sidebar_symbol,
    help="Press Enter to search. e.g. RELIANCE.NS, AAPL, Infosys",
)

if "suggestions" in st.session_state:
    typed, matches = st.session_state["suggestions"]
    if matches:
        st.sidebar.caption(f"Matches for “{typed}”. Choose one:")
    else:
        st.sidebar.caption("No company or ticker found. Check the spelling.")
    for name, ticker in matches:
        st.sidebar.button(f"{name} · {ticker}", key=f"suggest_{ticker}", width="stretch",
                          on_click=state.choose_suggestion, args=(ticker,))
    # A US ticker that is not in the local list must still be reachable.
    if matches and " " not in typed and typed not in [t for _, t in matches] and resolve(typed):
        st.sidebar.button(f"Use “{typed}” as typed", key="suggest_typed", width="stretch",
                          on_click=state.choose_suggestion, args=(typed,))

try:
    current.run()
except Exception:  # last line of defence: one broken page must not take down the app
    logger.exception("Page failed: %s", current.title)
    st.error("This page hit an unexpected error. The other pages still work; see the logs for details.")

storage.sync()  # after the page, so its changes are saved

st.caption("Unified Financial Intelligence · Data may be delayed or incomplete · Research and education only, not investment advice.")
