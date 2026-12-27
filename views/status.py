import streamlit as st

from core import ai, data, news
from ui import components as ui


def render() -> None:
    st.title("Data Status")
    st.subheader("Credentials")
    for name, use in (("GROQ_API_KEY", "AI reports"), ("FINNHUB_API_KEY", "Earnings & IPO calendar")):
        st.write(f"{'✅' if ai.secret(name) else '⚪'} **{name}**: {use}" + ("" if ai.secret(name) else " (not configured)"))
    st.caption(f"AI model: {ai.model_name()}. Key values are never displayed.")

    st.subheader("Price feed test")
    symbol = st.text_input("Ticker", "RELIANCE.NS").strip().upper()
    if st.button("Test", type="primary"):
        frame = data.get_history(symbol, "1mo")
        if frame.empty:
            st.error("No data returned. Check the symbol or try again later.")
        else:
            st.success(f"{len(frame)} daily rows for {symbol}.")
            ui.data_status(frame)
    if st.button("Clear cached market data and news"):
        data.clear_cache()
        news.clear_cache()
        st.success("Caches cleared.")
