"""Session state shared between pages: active ticker, watchlist, holdings."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import data
from core.config import DEFAULT_SYMBOL
from core.portfolio import COLUMNS
from core.symbols import aliases, known_tickers, normalize, resolve, search_stocks

PAGES: dict = {}  # name -> st.Page, filled by app.py for st.page_link


def init() -> None:
    st.session_state.setdefault("symbol", DEFAULT_SYMBOL)
    st.session_state.setdefault("symbol_box", DEFAULT_SYMBOL)
    st.session_state.setdefault("watchlist", [])
    st.session_state.setdefault("holdings", pd.DataFrame(
        {name: pd.Series(dtype=str if name == "Symbol" else float) for name in COLUMNS}))


def symbol() -> str:
    return st.session_state["symbol"]


def _show(ticker: str) -> None:
    """Make `ticker` the active one and keep both ticker boxes in step."""
    st.session_state["symbol"] = ticker
    st.session_state["symbol_box"] = ticker
    st.session_state["stock_pick"] = ticker
    st.session_state.pop("suggestions", None)


def _listed(ticker: str) -> str:
    """Add .NS or .BO when the bare code has no price data but the Indian one does."""
    if any(mark in ticker for mark in ".^="):
        return ticker
    for candidate in (ticker, f"{ticker}.NS", f"{ticker}.BO"):
        if not data.get_history(candidate, "5d").empty:
            return candidate
    return ticker


def set_symbol(value: str) -> None:
    """Call only from widget callbacks: they run before widgets are drawn."""
    ticker = resolve(value)
    if ticker:
        _show(_listed(ticker))


def choose_suggestion(ticker: str) -> None:
    """A suggestion button. A code typed by hand may still need .NS or .BO."""
    _show(_listed(ticker))


def on_sidebar_symbol() -> None:
    """Load an exact match at once; otherwise offer the companies that match."""
    typed = normalize(st.session_state["symbol_box"])
    st.session_state.pop("suggestions", None)
    known = typed in aliases() or typed in known_tickers() or f"{typed}.NS" in known_tickers()
    # Several words that point to one company need no question.
    certain = known or (" " in typed and resolve(typed))
    matches = [] if certain else search_stocks(typed, limit=6)
    if matches:
        st.session_state["suggestions"] = (typed, matches)
        st.session_state["symbol_box"] = st.session_state["symbol"]
    elif resolve(typed):
        set_symbol(typed)
    else:
        st.session_state["symbol_box"] = st.session_state["symbol"]
        if typed:
            st.session_state["suggestions"] = (typed, [])


def add_to_watchlist(*symbols: str) -> None:
    current = st.session_state["watchlist"]
    st.session_state["watchlist"] = list(dict.fromkeys([*current, *(s for s in symbols if s)]))


def remove_from_watchlist(symbols: list[str]) -> None:
    st.session_state["watchlist"] = [s for s in st.session_state["watchlist"] if s not in symbols]
