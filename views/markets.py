import pandas as pd
import streamlit as st

from core import data
from core.config import (ALL_INDICES, COMMODITIES, CURRENCIES, INDICES, SECTORS,
                         UNIVERSES, VOLATILITY)
from core.indicators import period_returns
from ui import components as ui

PERIODS = {"3 months": "3mo", "6 months": "6mo", "1 year": "1y", "2 years": "2y", "5 years": "5y"}


def _history_section(names: dict[str, str], key: str) -> None:
    left, right = st.columns([3, 1])
    chosen = left.multiselect("Compare (indexed to 100)", list(names), default=list(names)[:3], key=f"{key}_pick")
    period = right.selectbox("Period", list(PERIODS), index=2, key=f"{key}_period")
    if not chosen:
        return
    frames = data.get_many([names[n] for n in chosen], PERIODS[period])
    series = ui.rebased({n: frames[names[n]]["Close"] for n in chosen if names[n] in frames})
    if series:
        ui.line_chart(series, "Indexed (start = 100)")
    else:
        st.warning("History is unavailable for this selection.")


def _performance_table(names: dict[str, str], frames: dict) -> pd.DataFrame:
    rows = []
    for name, symbol in names.items():
        frame = frames.get(symbol)
        if frame is None or len(frame) < 2:
            continue
        close = frame["Close"]
        moves = period_returns(close)
        rows.append({"Name": name, "Last": close.iloc[-1],
                     "1D %": (close.iloc[-1] / close.iloc[-2] - 1) * 100,
                     **{f"{k} %": moves[k] for k in ("1W", "1M", "3M", "6M")},
                     "Date": close.index[-1].date()})
    return pd.DataFrame(rows)


def _show(table: pd.DataFrame, filename: str) -> None:
    formats = {c: st.column_config.NumberColumn(format="%.2f") for c in table.columns if c == "Last" or c.endswith("%")}
    st.dataframe(table, hide_index=True, width="stretch", column_config=formats)
    st.download_button("Download CSV", table.to_csv(index=False).encode(), filename, "text/csv")


def _indices() -> None:
    region = st.selectbox("Region", ["All", *INDICES], key="mkt_region")
    names = ALL_INDICES if region == "All" else INDICES[region]
    frames = data.get_many(list(names.values()), "1y")
    ui.quote_grid(names, frames)
    ui.data_status(list(frames.values()))
    table = _performance_table(names, frames)
    if not table.empty:
        _show(table, "indices.csv")
        _history_section(names, f"idx_{region}")


def _sectors() -> None:
    group = st.selectbox("Sector set", list(SECTORS), key="mkt_sector_set")
    names = SECTORS[group]
    frames = data.get_many(list(names.values()), "1y")
    table = _performance_table(names, frames)
    if table.empty:
        st.warning("Sector data is unavailable.")
        return
    window = st.radio("Ranking window", ["1D %", "1W %", "1M %", "3M %", "6M %"], horizontal=True, key="mkt_window")
    ui.change_bar(table.dropna(subset=[window]), "Name", window)
    _show(table, "sectors.csv")
    ui.data_status(list(frames.values()))
    missing = [n for n, s in names.items() if s not in frames]
    if missing:
        st.caption("Unavailable from the provider: " + ", ".join(missing))
    _history_section(names, f"sec_{group}")


def _macro_assets() -> None:
    for title, names, key in (("Currencies", CURRENCIES, "fx"), ("Commodities (front-month futures)", COMMODITIES, "cmd")):
        st.subheader(title)
        frames = data.get_many(list(names.values()), "1y")
        ui.quote_grid(names, frames, 6 if key == "cmd" else 5)
        ui.data_status(list(frames.values()))
        with st.expander("History"):
            _history_section(names, key)


def _breadth() -> None:
    st.subheader("Volatility gauges")
    frames = data.get_many(list(VOLATILITY.values()), "1y")
    ui.quote_grid(VOLATILITY, frames, 4)
    for name, symbol in VOLATILITY.items():
        if symbol in frames:
            close = frames[symbol]["Close"]
            rank = (close < close.iloc[-1]).mean() * 100
            st.caption(f"{name}: higher than {rank:.0f}% of closes in the past year.")

    st.subheader("Market breadth")
    universe = st.selectbox("Sample", list(UNIVERSES), key="mkt_universe")
    symbols = UNIVERSES[universe]
    stocks = data.get_many(symbols, "1y")
    closes = [f["Close"] for f in stocks.values() if len(f) >= 200]
    if not closes:
        st.warning("Not enough data to measure breadth.")
        return
    total = len(closes)
    advancing = sum(c.iloc[-1] > c.iloc[-2] for c in closes)
    above50 = sum(c.iloc[-1] > c.ewm(span=50, adjust=False).mean().iloc[-1] for c in closes)
    above200 = sum(c.iloc[-1] > c.ewm(span=200, adjust=False).mean().iloc[-1] for c in closes)
    ui.metrics([("Advancing today", f"{advancing}/{total}"),
                ("Above EMA 50", f"{above50 / total:.0%}"),
                ("Above EMA 200", f"{above200 / total:.0%}"),
                ("Sample size", f"{total}/{len(symbols)}")])
    st.caption("Breadth is measured on this large-cap sample only, not the whole exchange.")


def render() -> None:
    st.title("Markets")
    views = {"Indices": _indices, "Sectors": _sectors, "Currencies & commodities": _macro_assets,
             "Breadth & sentiment": _breadth}
    # A radio (not tabs) so only the visible section fetches data.
    views[st.radio("Section", list(views), horizontal=True, label_visibility="collapsed")]()
