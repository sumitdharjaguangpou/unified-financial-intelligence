import logging

import pandas as pd
import streamlit as st

from core import http, news
from ui import components as ui

logger = logging.getLogger(__name__)


@st.cache_data(ttl=300, show_spinner=False)
def _markets() -> pd.DataFrame:
    """Raises on failure so that errors are not cached."""
    response = http.get(
        "https://api.coingecko.com/api/v3/coins/markets",
        params={"vs_currency": "usd", "order": "market_cap_desc", "per_page": 25, "page": 1},
    )
    frame = pd.DataFrame(response.json())
    if frame.empty:
        raise ValueError("empty response")
    return frame


def render() -> None:
    st.title("Cryptocurrency")
    try:
        frame = _markets()
    except Exception as exc:
        logger.warning("CoinGecko unavailable: %s", exc)
        st.warning("CoinGecko data is unavailable (it rate-limits free access). Try again in a minute.")
    else:
        columns = {"market_cap_rank": "Rank", "name": "Name", "symbol": "Symbol",
                   "current_price": "Price (USD)", "price_change_percentage_24h": "24h %",
                   "market_cap": "Market cap", "total_volume": "24h volume"}
        table = frame.reindex(columns=list(columns)).rename(columns=columns)
        table["Symbol"] = table["Symbol"].str.upper()
        st.dataframe(table, hide_index=True, width="stretch",
                     column_config={"24h %": st.column_config.NumberColumn(format="%.2f")})
        updated = frame["last_updated"].dropna() if "last_updated" in frame else []
        st.caption(f"Source: CoinGecko, cached up to 5 min. Provider update: {max(updated) if len(updated) else 'n/a'}")
    st.subheader("Crypto headlines")
    ui.news_list(news.get_news("Crypto"))
