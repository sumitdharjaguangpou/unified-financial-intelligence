from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from core import data, movers, news
from core.config import (CURRENCIES, DISPLAY_TIMEZONE, INDICES, MARKET_CAPS,
                         SECTORS, UNIVERSES, VOLATILITY)
from ui import cards, galaxy, state, today, why
from ui import components as ui

GLOBAL_INDICES = {name: symbol for region, group in INDICES.items() if region != "India"
                  for name, symbol in group.items()}
SNAPSHOT = {
    "India": {**INDICES["India"], "India VIX": VOLATILITY["India VIX"], "USD/INR": CURRENCIES["USD/INR"]},
    "Global": {**GLOBAL_INDICES, "CBOE VIX": VOLATILITY["CBOE VIX"]},
}
GROUPS = [*MARKET_CAPS, "US", "Watchlist"]
SECTOR_GROUPS = {"India": SECTORS["India (NSE sector indices)"],
                 "US": SECTORS["US (SPDR sector ETFs)"]}
WATCHLIST_LIMIT = 12


def _html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def _market_badges(now: datetime) -> None:
    symbols = [market[0] for market in today.MARKETS.values()]
    _html(today.badges(now, data.get_many(symbols, "5d")))
    st.caption("Status uses regular trading hours; special sessions are not covered.")


def _watchlist() -> None:
    st.subheader("My watchlist")
    symbols = st.session_state["watchlist"]
    if not symbols:
        st.info("Your watchlist is empty. Add stocks from the Watchlist page.")
        return
    shown = symbols[:WATCHLIST_LIMIT]
    with st.spinner("Loading your stocks..."):
        frames = data.get_many(shown, "1mo")
    _html(cards.index_cards({s.removesuffix(".NS"): s for s in shown}, frames))
    ui.data_status(list(frames.values()))
    if len(symbols) > len(shown):
        st.caption(f"Showing {len(shown)} of {len(symbols)}. See the Watchlist page for all.")


def _sectors() -> None:
    st.subheader("Sector performance")
    for tab, sectors in zip(st.tabs(list(SECTOR_GROUPS)), SECTOR_GROUPS.values(), strict=True):
        with tab:
            frames = data.get_many(list(sectors.values()), "5d")
            rows, latest, missing = today.sector_changes(sectors, frames)
            if not rows:
                st.warning("Sector data is unavailable right now.")
                continue
            _html(today.sector_bars(rows))
            st.caption(f"Change from the previous close, {latest:%d %b %Y}. Delayed data from Yahoo Finance.")
            if missing:
                st.caption("Unavailable: " + ", ".join(missing))


def _overview() -> None:
    every = [s for group in SNAPSHOT.values() for s in group.values()]
    with st.spinner("Loading markets..."):
        frames = data.get_many(every, "1mo")
    for tab, names in zip(st.tabs(list(SNAPSHOT)), SNAPSHOT.values(), strict=True):
        with tab:
            _html(cards.index_cards(names, frames))
    ui.data_status(list(frames.values()))
    st.caption("Card lines show the past month.")


def _universe(group: str) -> list[str]:
    if group == "Watchlist":
        return st.session_state["watchlist"]
    return UNIVERSES["US large caps" if group == "US" else MARKET_CAPS[group]]


def _open_stock() -> None:
    state.set_symbol(st.session_state["dash_open"])


def _movers() -> None:
    st.subheader("Today's movers")
    left, right = st.columns([3, 1])
    group = left.radio("Group", GROUPS, horizontal=True, key="dash_group")
    count = right.radio("Show", [5, 10], horizontal=True, key="dash_count")
    if group in MARKET_CAPS:
        st.caption(f"{group}: {MARKET_CAPS[group]} stocks, latest daily bar against the previous close.")
    elif group == "US":
        st.caption("A sample of 15 large US stocks.")
    symbols = _universe(group)
    if not symbols:
        st.info("Your watchlist is empty. Add stocks from the Watchlist page.")
        return
    with st.spinner("Ranking stocks..."):
        frames = data.get_many(symbols, "5d")
        result = movers.rank(frames, symbols, count)
    if result is None:
        st.warning("Price data is unavailable right now. Try again in a few minutes.")
        return
    _html(cards.breadth(result["advancing"], result["declining"], result["unchanged"]))
    _html(cards.movers_panels(result["gainers"], result["losers"]))
    ui.data_status([frames[s] for s in symbols if s in frames])
    if result["skipped"]:
        with st.expander(f"{len(result['skipped'])} stocks not ranked (no price for this date)"):
            st.write(", ".join(s.removesuffix(".NS") for s in result["skipped"]))

    shown = [*result["gainers"]["Symbol"], *result["losers"]["Symbol"]]
    if shown:
        left, right = st.columns([3, 1], vertical_alignment="bottom")
        left.selectbox("Research one of these", shown, index=None, key="dash_open",
                       on_change=_open_stock, placeholder="Choose a stock")
        if "stock" in state.PAGES:
            right.page_link(state.PAGES["stock"], label="Open Stock Research →")


def _news() -> None:
    st.subheader("Headlines")
    for tab, region in zip(st.tabs(["India", "International"]), ("India", "Global"), strict=True):
        with tab:
            ui.news_list(news.get_news(region), 8)


def render() -> None:
    ui.render_logo()
    now = datetime.now(ZoneInfo(DISPLAY_TIMEZONE))
    _html(cards.CSS)
    _html(today.CSS)
    _html(cards.hero("Market Dashboard", f"{now:%A, %d %B %Y · %H:%M %Z}"))
    _market_badges(now)
    _watchlist()
    _overview()
    _sectors()
    _movers()
     galaxy.section()
     why.section()
    _news()
