"""Dashboard section: "Why is it moving?"

Python calculates every number. The AI only explains them, using the listed headlines.
"""
from __future__ import annotations

import html
import json
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from core import ai, data, news
from core.config import UNIVERSES
from ui import components as ui
from ui import today
from ui import logo

INDIA_SECTORS = {"Technology": "^CNXIT", "Healthcare": "^CNXPHARMA", "Energy": "^CNXENERGY",
                 "Consumer Defensive": "^CNXFMCG", "Real Estate": "^CNXREALTY"}
US_SECTORS = {"Technology": "XLK", "Healthcare": "XLV", "Energy": "XLE", "Financial Services": "XLF",
              "Consumer Defensive": "XLP", "Consumer Cyclical": "XLY", "Industrials": "XLI",
              "Basic Materials": "XLB", "Real Estate": "XLRE", "Utilities": "XLU",
              "Communication Services": "XLC"}


def sector_index(symbol: str, info: dict) -> str | None:
    """The sector index to compare with, or None when there is no close match."""
    sector, industry = info.get("sector", ""), info.get("industry", "")
    if not symbol.endswith((".NS", ".BO")):
        return US_SECTORS.get(sector)
    if sector == "Financial Services":
        return "^NSEBANK" if "Bank" in industry else None
    if sector == "Consumer Cyclical":
        return "^CNXAUTO" if "Auto" in industry else None
    if sector == "Basic Materials":
        return "^CNXMETAL" if any(w in industry for w in ("Steel", "Metal", "Aluminum", "Copper")) else None
    return INDIA_SECTORS.get(sector)


def _change_on(frame: pd.DataFrame | None, day: date) -> float | None:
    """Percent change for that exact day, or None."""
    if frame is None:
        return None
    close = frame["Close"].dropna() if not frame.empty else frame
    if len(close) < 2 or close.index[-1].date() != day:
        return None
    return round(float(close.iloc[-1] / close.iloc[-2] - 1) * 100, 2)


def facts(stock: pd.DataFrame, market: pd.DataFrame, sector: pd.DataFrame | None) -> dict | None:
    if stock is None or stock.empty:
        return None
    frame = stock.dropna(subset=["Close"])
    if len(frame) < 2:
        return None
    day = frame.index[-1].date()
    volume = frame["Volume"]
    usual = volume.iloc[-21:-1].mean() if len(volume) >= 21 else None
    close = frame["Close"]
    return {
        "date": day,
        "price": round(float(close.iloc[-1]), 2),
        "change": _change_on(frame, day),
        "five_day": round(float(close.iloc[-1] / close.iloc[-6] - 1) * 100, 2) if len(close) >= 6 else None,
        "volume_ratio": round(float(volume.iloc[-1] / usual), 2) if usual else None,
        "market_change": _change_on(market, day),
        "sector_change": _change_on(sector, day),
    }


def recent_headlines(articles: list[dict], day: date, limit: int = 8) -> list[dict]:
    """Keep headlines dated from two days before the price date to one day after."""
    kept = []
    for article in articles:
        try:
            published = parsedate_to_datetime(article.get("published", ""))
            published = published.astimezone(ZoneInfo("Asia/Kolkata")).date()
        except (TypeError, ValueError):
            continue
        if day - timedelta(days=2) <= published <= day + timedelta(days=1):
            kept.append(article)
    return kept[:limit]


def build_prompt(name: str, values: dict, headlines: list[dict], partial_day: bool) -> str:
    supplied = {
        "company": name, "price_date": str(values["date"]), "day_change_percent": values["change"],
        "five_day_change_percent": values["five_day"], "volume_vs_20_day_average": values["volume_ratio"],
        "market_index_change_percent": values["market_change"],
        "sector_index_change_percent": values["sector_change"],
        "trading_day_still_open": partial_day,
        "headlines": [f"[{i}] {a['title']}" for i, a in enumerate(headlines, 1)],
    }
    return (
        "Explain why this share price may have moved, in plain text of at most 130 words.\n"
        "Use three short parts: What happened; Market or company-specific; Possible reasons.\n"
        "Cite headlines by their number. A headline is only a possible reason, not proof. "
        "If none clearly relates, write: No clear reason in these headlines. "
        "Null values are unavailable.\n" + json.dumps(supplied, ensure_ascii=False)
    )


def _percent(value: float | None) -> str:
    return "N/A" if value is None else f"{value:+.2f}%"


def section() -> None:
    st.subheader("Why is it moving?")
    listed = [s for group in UNIVERSES.values() for s in group]
    options = list(dict.fromkeys([*st.session_state["watchlist"], *listed]))
    symbol = st.selectbox("Stock", options, index=None, key="why_symbol",
                          format_func=lambda s: s.removesuffix(".NS"),
                          placeholder="Type or choose a stock")
    if not symbol:
        st.caption("Pick a gainer or loser to compare it with its market, sector, volume and news.")
        return
    indian = symbol.endswith((".NS", ".BO"))
    with st.spinner("Checking price, sector and news..."):
        info = data.get_info(symbol)
        name = info.get("longName") or symbol.split(".")[0]
        sector_symbol = sector_index(symbol, info)
        market = data.get_history("^NSEI" if indian else "^GSPC", "3mo")
        sector = data.get_history(sector_symbol, "3mo") if sector_symbol else None
        values = facts(data.get_history(symbol, "3mo"), market, sector)
        if values is None:
            st.warning("Price data is unavailable for this stock right now.")
            return
        headlines = recent_headlines(news.company_news(name), values["date"])
    st.markdown(logo.header(info, name), unsafe_allow_html=True)
    ratio = values["volume_ratio"]
    ui.metrics([
        (f"{symbol.removesuffix('.NS')} today", _percent(values["change"])),
        ("Volume vs usual", "N/A" if ratio is None else f"{ratio:.2f}x"),
        ("NIFTY 50" if indian else "S&P 500", _percent(values["market_change"])),
        ("Its sector", _percent(values["sector_change"])),
    ])
    _, zone, opens, closes = today.MARKETS["India (NSE)" if indian else "US (NYSE)"]
    now = datetime.now(ZoneInfo(zone))
    partial = values["date"] == now.date() and opens <= now.time() < closes
    st.caption(f"Price date {values['date']:%d %b %Y}. Delayed data from Yahoo Finance."
               + (" The market is still open, so volume is incomplete." if partial else ""))

    if headlines:
        ui.news_list([{**a, "title": f"[{i}] {a['title']}"} for i, a in enumerate(headlines, 1)])
    else:
        st.info("No recent headlines were found for this stock.")

    key = f"why:{symbol}:{values['date']}"
    if st.button("Explain with AI", type="primary", key="why_button"):
        try:
            with st.spinner("Writing explanation..."):
                st.session_state[key] = ai.chat(build_prompt(name, values, headlines, partial), max_tokens=900)
        except ai.AIError as exc:
            st.error(str(exc))
    if key in st.session_state:
        st.markdown(f'<div class="gfi-insight"><div class="gfi-insight-body">{html.escape(st.session_state[key])}</div>'
                    '<div class="gfi-insight-meta">AI summary. Possible reasons, not proof. Not advice.</div></div>',
                    unsafe_allow_html=True)
