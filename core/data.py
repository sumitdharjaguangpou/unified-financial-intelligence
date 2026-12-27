"""The only module that talks to Yahoo Finance.

Failed or empty downloads raise inside the cached functions, so they are never
cached; the public functions turn them into empty results.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd
import streamlit as st
import yfinance as yf

logger = logging.getLogger(__name__)

HISTORY_TTL = 300
INFO_TTL = 3600
OHLCV = ["Open", "High", "Low", "Close", "Volume"]


class NoData(Exception):
    """The provider returned nothing usable."""


def clean_ohlcv(frame: pd.DataFrame | None, daily: bool = True) -> pd.DataFrame:
    """Validate and normalise an OHLCV frame. Empty frame if unusable."""
    if frame is None or frame.empty or not set(OHLCV).issubset(frame.columns):
        return pd.DataFrame()
    data = frame[OHLCV].apply(pd.to_numeric, errors="coerce")
    data = data.dropna(subset=["Close"])
    data = data[data["Close"] > 0]
    if data.empty:
        return pd.DataFrame()
    index = pd.DatetimeIndex(data.index)
    if index.tz is not None:
        # Keep the exchange's own calendar date so markets can be aligned.
        index = index.tz_localize(None)
    data.index = index.normalize() if daily else index
    return data[~data.index.duplicated(keep="last")].sort_index()


def _stamp(data: pd.DataFrame) -> pd.DataFrame:
    data.attrs["fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return data


@st.cache_data(ttl=HISTORY_TTL, show_spinner=False, max_entries=200)
def _history(symbol: str, period: str) -> pd.DataFrame:
    frame = yf.Ticker(symbol).history(period=period, interval="1d", auto_adjust=True)
    data = clean_ohlcv(frame)
    if data.empty:
        raise NoData(symbol)
    return _stamp(data)


def get_history(symbol: str, period: str = "1y") -> pd.DataFrame:
    """Daily adjusted OHLCV; empty DataFrame when unavailable."""
    if not symbol:
        return pd.DataFrame()
    try:
        return _history(symbol, period)
    except Exception as exc:  # provider raises many undocumented types
        logger.warning("History unavailable for %s (%s): %s", symbol, period, exc)
        return pd.DataFrame()


@st.cache_data(ttl=HISTORY_TTL, show_spinner=False, max_entries=60)
def _batch(symbols: tuple[str, ...], period: str) -> dict[str, pd.DataFrame]:
    raw = yf.download(
        list(symbols), period=period, interval="1d", auto_adjust=True,
        group_by="ticker", progress=False, threads=True,
    )
    result: dict[str, pd.DataFrame] = {}
    if raw is not None and not raw.empty:
        for symbol in symbols:
            if isinstance(raw.columns, pd.MultiIndex):
                if symbol not in raw.columns.get_level_values(0):
                    continue
                frame = raw[symbol]
            else:
                frame = raw
            data = clean_ohlcv(frame)
            if not data.empty:
                result[symbol] = _stamp(data)
    if not result:
        raise NoData(", ".join(symbols))
    return result


def get_many(symbols: list[str], period: str = "1y") -> dict[str, pd.DataFrame]:
    """One batched request for many tickers. Missing tickers are simply absent."""
    wanted = tuple(sorted({s for s in symbols if s}))
    if not wanted:
        return {}
    try:
        return _batch(wanted, period)
    except Exception as exc:
        logger.warning("Batch download failed (%d symbols): %s", len(wanted), exc)
        return {}


@st.cache_data(ttl=INFO_TTL, show_spinner=False, max_entries=200)
def _info(symbol: str) -> dict:
    info = yf.Ticker(symbol).info
    if not isinstance(info, dict) or not info.get("quoteType"):
        raise NoData(symbol)
    return info


def get_info(symbol: str) -> dict:
    """Company metadata; empty dict when unavailable."""
    if not symbol:
        return {}
    try:
        return _info(symbol)
    except Exception as exc:
        logger.warning("Company info unavailable for %s: %s", symbol, exc)
        return {}


@st.cache_data(ttl=INFO_TTL, show_spinner=False, max_entries=60)
def _statements(symbol: str) -> dict[str, pd.DataFrame]:
    ticker = yf.Ticker(symbol)
    found = {
        "Income statement": ticker.income_stmt,
        "Balance sheet": ticker.balance_sheet,
        "Cash flow": ticker.cashflow,
    }
    found = {k: v for k, v in found.items() if isinstance(v, pd.DataFrame) and not v.empty}
    if not found:
        raise NoData(symbol)
    return found


def get_statements(symbol: str) -> dict[str, pd.DataFrame]:
    """Annual financial statements keyed by name; empty dict when unavailable."""
    try:
        return _statements(symbol)
    except Exception as exc:
        logger.warning("Statements unavailable for %s: %s", symbol, exc)
        return {}


def snapshot(frame: pd.DataFrame) -> dict | None:
    """Last close, change against the previous bar and the bar date."""
    if frame is None or frame.empty:
        return None
    close = frame["Close"]
    last = float(close.iloc[-1])
    change = (last / float(close.iloc[-2]) - 1) * 100 if len(close) > 1 else None
    return {"price": last, "change": change, "date": close.index[-1]}


def clear_cache() -> None:
    for cached in (_history, _batch, _info, _statements):
        cached.clear()
