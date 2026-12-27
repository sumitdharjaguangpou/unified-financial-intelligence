import pandas as pd
import streamlit as st

from core import data, scanner
from core.config import UNIVERSES, benchmark_for
from core.symbols import parse_list
from ui import state


def render() -> None:
    st.title("Stock Screener")
    st.caption("Rule-based screens on delayed daily data. A match is not a recommendation.")
    choices = [*UNIVERSES, "My watchlist", "Custom"]
    left, right = st.columns([1, 2])
    universe = left.selectbox("Universe", choices)
    if universe == "Custom":
        symbols = parse_list(right.text_area("Tickers (comma or line separated, max 60)", "RELIANCE.NS, AAPL"))
    else:
        symbols = (st.session_state["watchlist"] if universe == "My watchlist" else UNIVERSES[universe])[:60]
        right.caption(f"{len(symbols)} tickers: " + ", ".join(symbols))

    if st.button("Run scan", type="primary", disabled=not symbols):
        with st.spinner(f"Downloading {len(symbols)} tickers..."):
            benchmarks = {benchmark_for(s)[1] for s in symbols}
            frames = data.get_many([*symbols, *benchmarks], "1y")
            rows, skipped = [], []
            for symbol in symbols:
                row = scanner.analyse(symbol, frames.get(symbol), frames.get(benchmark_for(symbol)[1]))
                (rows if row else skipped).append(row or symbol)
        st.session_state["scan"] = (tuple(symbols), pd.DataFrame(rows), skipped)

    saved = st.session_state.get("scan")
    if not saved or saved[0] != tuple(symbols):
        st.info("Choose a universe and run the scan.")
        return
    _, table, skipped = saved
    if table.empty:
        st.error("No usable price history was returned.")
        return
    name = st.selectbox("Screen", list(scanner.SCREENS))
    st.markdown(f"**Criteria:** {scanner.SCREENS[name][0]}")
    result = scanner.run_screen(table, name)
    st.caption(f"{len(result)} of {len(table)} analysed tickers match.")
    if result.empty:
        st.info("No ticker meets this screen right now.")
    else:
        shown = result.drop(columns=["Above EMA50", "EMA20 gap (ATR)"])
        formats = {c: st.column_config.NumberColumn(format="%.2f")
                   for c in ("Price", "Day %", "20D %", "60D %", "vs Index 3M", "RSI", "ADX", "Rel. Volume", "ATR %")}
        st.dataframe(shown, hide_index=True, width="stretch", column_config=formats)
        left, right = st.columns(2)
        left.download_button("Download CSV", shown.to_csv(index=False).encode(), "screen.csv", "text/csv")
        right.button("Add matches to watchlist", on_click=state.add_to_watchlist, args=tuple(result["Symbol"]))
    if skipped:
        with st.expander(f"{len(skipped)} tickers without enough data"):
            st.write(", ".join(skipped))
