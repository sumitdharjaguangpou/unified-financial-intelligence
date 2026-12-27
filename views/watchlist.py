import pandas as pd
import streamlit as st

from core import data, scanner
from core.symbols import parse_list
from ui import state


def _add() -> None:
    state.add_to_watchlist(*parse_list(st.session_state["watch_add"]))
    st.session_state["watch_add"] = ""


def _import() -> None:
    upload = st.session_state["watch_file"]
    if upload is not None:
        state.add_to_watchlist(*parse_list(upload.getvalue().decode("utf-8", "ignore").replace("Symbol", "")))


def _remove() -> None:
    state.remove_from_watchlist(st.session_state["watch_remove"])
    st.session_state["watch_remove"] = []


def _open() -> None:
    state.set_symbol(st.session_state["watch_open"])


def render() -> None:
    st.title("Watchlist")
    st.caption("Kept for this browser session only. Export it to keep it, import it to restore.")
    st.text_input("Add tickers or company names", key="watch_add", on_change=_add, placeholder="INFY.NS, AAPL")
    st.file_uploader("Import CSV", type="csv", key="watch_file", on_change=_import)
    symbols = st.session_state["watchlist"]
    if not symbols:
        st.info("Your watchlist is empty.")
        return

    frames = data.get_many(symbols, "1y")
    rows = []
    for symbol in symbols:
        frame = frames.get(symbol)
        row = scanner.analyse(symbol, frame) if frame is not None else None
        snap = data.snapshot(frame) if frame is not None else None
        rows.append({
            "Symbol": symbol,
            "Last": snap and snap["price"], "Day %": snap and snap["change"],
            "20D %": row and row["20D %"], "RSI": row and row["RSI"],
            "Uptrend": row and row["Uptrend"], "Data": "OK" if snap else "Unavailable",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="%.2f") for c in ("Last", "Day %", "20D %", "RSI")})

    left, right = st.columns(2)
    left.multiselect("Remove", symbols, key="watch_remove")
    left.button("Remove selected", on_click=_remove)
    right.selectbox("Research a ticker", symbols, index=None, key="watch_open", on_change=_open)
    if state.PAGES:
        right.page_link(state.PAGES["stock"], label="Open Stock Research →")
    st.download_button("Export CSV", "Symbol\n" + "\n".join(symbols), "watchlist.csv", "text/csv")
