
"""
UFI CENTRAL DATA ENGINE
Phase 1: Reliability & Request Management

Responsibilities:
- Centralised Yahoo Finance communication
- Historical stock data
- Batch stock downloads
- Company information
- Financial statements
- Request coordination
- Rate-limit protection
- Failure cooldown
- Data validation
- Streamlit caching

Public functions preserved:
get_history()
get_many()
get_info()
get_statements()
snapshot()
clear_cache()
"""

from __future__ import annotations

import logging
import threading
import time

from datetime import datetime, timezone

import pandas as pd
import streamlit as st
import yfinance as yf


# ============================================================
# LOGGING
# ============================================================

logger = logging.getLogger(__name__)

logger.setLevel(logging.INFO)


# ============================================================
# CONFIGURATION
# ============================================================

HISTORY_TTL = 300
INFO_TTL = 3600

MAX_HISTORY_ENTRIES = 200
MAX_BATCH_ENTRIES = 60

OHLCV = [
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
]

# Minimum interval between Yahoo requests.
REQUEST_INTERVAL = 1.2

# Suppress repeated failed requests temporarily.
FAILURE_COOLDOWN = 45

# Longer cooldown when Yahoo explicitly rate-limits us.
RATE_LIMIT_COOLDOWN = 120

# Retry transient server/network failures.
MAX_RETRIES = 2


# ============================================================
# EXCEPTIONS
# ============================================================

class NoData(Exception):
    """Provider returned no usable financial data."""


class ProviderUnavailable(Exception):
    """Yahoo Finance is temporarily unavailable."""


class RateLimited(Exception):
    """Yahoo Finance is rate limiting requests."""


# ============================================================
# REQUEST MANAGER
# ============================================================

_request_lock = threading.Lock()

_failure_lock = threading.Lock()

_last_request_time = 0.0

_failure_until: dict[str, float] = {}


def _failure_key(operation: str, symbol: str) -> str:
    return f"{operation}:{symbol}"


def _check_cooldown(operation: str, symbol: str):

    key = _failure_key(operation, symbol)

    with _failure_lock:

        until = _failure_until.get(key, 0)

        remaining = until - time.monotonic()

        if remaining > 0:

            raise ProviderUnavailable(
                f"Temporary cooldown active for {symbol}. "
                f"Retry in {remaining:.0f} seconds."
            )


def _record_failure(
    operation: str,
    symbol: str,
    rate_limited: bool = False,
):

    key = _failure_key(operation, symbol)

    duration = (
        RATE_LIMIT_COOLDOWN
        if rate_limited
        else FAILURE_COOLDOWN
    )

    with _failure_lock:

        _failure_until[key] = (
            time.monotonic() + duration
        )


def _clear_failure(operation: str, symbol: str):

    key = _failure_key(operation, symbol)

    with _failure_lock:

        _failure_until.pop(key, None)


def _is_rate_limit(exc: Exception) -> bool:

    message = str(exc).lower()

    indicators = [
        "429",
        "too many requests",
        "rate limit",
        "rate-limited",
    ]

    return any(
        item in message
        for item in indicators
    )


def _is_auth_error(exc: Exception) -> bool:

    message = str(exc).lower()

    return (
        "401" in message
        or "unauthorized" in message
        or "invalid crumb" in message
    )


def _is_transient_error(exc: Exception) -> bool:

    message = str(exc).lower()

    indicators = [
        "timeout",
        "timed out",
        "connection",
        "temporarily unavailable",
        "502",
        "503",
        "504",
        "500",
    ]

    return any(
        item in message
        for item in indicators
    )


def _yahoo_request(
    operation: str,
    symbol: str,
    request_function,
):

    """
    Coordinate requests to Yahoo Finance.

    - Prevent simultaneous uncontrolled requests.
    - Maintain a minimum request interval.
    - Retry selected temporary failures.
    - Apply cooldown after authentication/rate-limit failures.
    """

    global _last_request_time

    _check_cooldown(operation, symbol)

    for attempt in range(MAX_RETRIES):

        try:

            with _request_lock:

                elapsed = (
                    time.monotonic()
                    - _last_request_time
                )

                wait = REQUEST_INTERVAL - elapsed

                if wait > 0:
                    time.sleep(wait)

                result = request_function()

                _last_request_time = time.monotonic()

            _clear_failure(operation, symbol)

            return result

        except Exception as exc:

            _last_request_time = time.monotonic()

            if _is_rate_limit(exc):

                _record_failure(
                    operation,
                    symbol,
                    rate_limited=True,
                )

                raise RateLimited(str(exc)) from exc

            if _is_auth_error(exc):

                _record_failure(
                    operation,
                    symbol,
                    rate_limited=True,
                )

                raise ProviderUnavailable(
                    f"Yahoo authentication failed: {exc}"
                ) from exc

            if _is_transient_error(exc):

                if attempt < MAX_RETRIES - 1:

                    delay = 2 ** (attempt + 1)

                    logger.warning(
                        "Temporary Yahoo error for %s. "
                        "Retrying in %s seconds.",
                        symbol,
                        delay,
                    )

                    time.sleep(delay)

                    continue

            _record_failure(operation, symbol)

            raise ProviderUnavailable(str(exc)) from exc

    raise ProviderUnavailable(
        f"Yahoo request failed for {symbol}"
    )


# ============================================================
# DATA CLEANING
# ============================================================

def clean_ohlcv(
    frame: pd.DataFrame | None,
    daily: bool = True,
) -> pd.DataFrame:

    """Validate and normalise OHLCV data."""

    if frame is None or frame.empty:

        return pd.DataFrame()

    if not set(OHLCV).issubset(frame.columns):

        return pd.DataFrame()

    data = frame[OHLCV].copy()

    data = data.apply(
        pd.to_numeric,
        errors="coerce",
    )

    data = data.dropna(
        subset=["Close"]
    )

    data = data[
        data["Close"] > 0
    ]

    if data.empty:

        return pd.DataFrame()

    index = pd.DatetimeIndex(data.index)

    if index.tz is not None:

        index = index.tz_localize(None)

    data.index = (
        index.normalize()
        if daily
        else index
    )

    data = data[
        ~data.index.duplicated(
            keep="last"
        )
    ]

    return data.sort_index()


def _stamp(data: pd.DataFrame) -> pd.DataFrame:

    data.attrs["fetched_at"] = (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
    )

    return data


# ============================================================
# HISTORICAL STOCK DATA
# ============================================================

@st.cache_data(
    ttl=HISTORY_TTL,
    show_spinner=False,
    max_entries=MAX_HISTORY_ENTRIES,
)
def _history(
    symbol: str,
    period: str,
) -> pd.DataFrame:

    frame = _yahoo_request(
        "history",
        symbol,
        lambda: yf.Ticker(symbol).history(
            period=period,
            interval="1d",
            auto_adjust=True,
            timeout=15,
        ),
    )

    data = clean_ohlcv(frame)

    if data.empty:

        raise NoData(symbol)

    return _stamp(data)


def get_history(
    symbol: str,
    period: str = "1y"
) -> pd.DataFrame:

    """Daily adjusted OHLCV with automatic provider fallback."""

    if not symbol:
        return pd.DataFrame()

    from core.provider_manager import (
        get_history_with_fallback
    )

    symbol = symbol.strip()

    try:

        return get_history_with_fallback(
            _history,
            symbol,
            period
        )

    except Exception as exc:

        logger.warning(
            "All historical data providers failed for %s: %s",
            symbol,
            exc
        )

        return pd.DataFrame()

# ============================================================
# BATCH STOCK DATA
# ============================================================

@st.cache_data(
    ttl=HISTORY_TTL,
    show_spinner=False,
    max_entries=MAX_BATCH_ENTRIES,
)
def _batch(
    symbols: tuple[str, ...],
    period: str,
) -> dict[str, pd.DataFrame]:

    symbol_key = ",".join(symbols)

    raw = _yahoo_request(
        "batch",
        symbol_key,
        lambda: yf.download(
            list(symbols),
            period=period,
            interval="1d",
            auto_adjust=True,
            group_by="ticker",
            progress=False,
            threads=False,
            timeout=20,
        ),
    )

    result = {}

    if raw is not None and not raw.empty:

        for symbol in symbols:

            try:

                if isinstance(
                    raw.columns,
                    pd.MultiIndex,
                ):

                    if symbol not in raw.columns.get_level_values(0):

                        continue

                    frame = raw[symbol]

                else:

                    if len(symbols) > 1:

                        continue

                    frame = raw

                data = clean_ohlcv(frame)

                if not data.empty:

                    result[symbol] = _stamp(data)

            except Exception as exc:

                logger.warning(
                    "Batch processing failed for %s: %s",
                    symbol,
                    exc,
                )

    if not result:

        raise NoData(symbol_key)

    return result


def get_many(
    symbols: list[str],
    period: str = "1y",
) -> dict[str, pd.DataFrame]:

    """Retrieve multiple stocks in a controlled batch."""

    wanted = tuple(
        sorted({
            symbol.strip()
            for symbol in symbols
            if symbol and symbol.strip()
        })
    )

    if not wanted:

        return {}

    symbol_key = ",".join(wanted)

    try:

        _check_cooldown(
            "batch",
            symbol_key,
        )

        return _batch(
            wanted,
            period,
        )

    except Exception as exc:

        if isinstance(exc, NoData):

            _record_failure(
                "batch",
                symbol_key,
            )

        logger.warning(
            "Batch download failed (%d symbols): %s",
            len(wanted),
            exc,
        )

        return {}


# ============================================================
# COMPANY INFORMATION
# ============================================================

@st.cache_data(
    ttl=INFO_TTL,
    show_spinner=False,
    max_entries=MAX_HISTORY_ENTRIES,
)
def _info(symbol: str) -> dict:

    info = _yahoo_request(
        "info",
        symbol,
        lambda: yf.Ticker(symbol).info,
    )

    if (
        not isinstance(info, dict)
        or not info.get("quoteType")
    ):

        raise NoData(symbol)

    return info


def get_info(symbol: str) -> dict:

    """Retrieve company information."""

    if not symbol:

        return {}

    symbol = symbol.strip()

    try:

        _check_cooldown(
            "info",
            symbol,
        )

        return _info(symbol)

    except Exception as exc:

        if isinstance(exc, NoData):

            _record_failure(
                "info",
                symbol,
            )

        logger.warning(
            "Company info unavailable for %s: %s",
            symbol,
            exc,
        )

        return {}


# ============================================================
# FINANCIAL STATEMENTS
# ============================================================

@st.cache_data(
    ttl=INFO_TTL,
    show_spinner=False,
    max_entries=60,
)
def _statements(symbol: str) -> dict[str, pd.DataFrame]:

    def fetch_statements():

        ticker = yf.Ticker(symbol)

        return {
            "Income statement": ticker.income_stmt,
            "Balance sheet": ticker.balance_sheet,
            "Cash flow": ticker.cashflow,
        }

    found = _yahoo_request(
        "statements",
        symbol,
        fetch_statements,
    )

    found = {
        name: frame
        for name, frame in found.items()
        if (
            isinstance(frame, pd.DataFrame)
            and not frame.empty
        )
    }

    if not found:

        raise NoData(symbol)

    return found


def get_statements(
    symbol: str,
) -> dict[str, pd.DataFrame]:

    """Retrieve annual company financial statements."""

    if not symbol:

        return {}

    symbol = symbol.strip()

    try:

        _check_cooldown(
            "statements",
            symbol,
        )

        return _statements(symbol)

    except Exception as exc:

        if isinstance(exc, NoData):

            _record_failure(
                "statements",
                symbol,
            )

        logger.warning(
            "Statements unavailable for %s: %s",
            symbol,
            exc,
        )

        return {}


# ============================================================
# STOCK SNAPSHOT
# ============================================================

def snapshot(
    frame: pd.DataFrame,
) -> dict | None:

    """Calculate latest price and percentage change."""

    if frame is None or frame.empty:

        return None

    if "Close" not in frame.columns:

        return None

    close = frame["Close"].dropna()

    if close.empty:

        return None

    last = float(close.iloc[-1])

    change = None

    if len(close) > 1:

        previous = float(close.iloc[-2])

        if previous > 0:

            change = (
                (last / previous) - 1
            ) * 100

    return {
        "price": last,
        "change": change,
        "date": close.index[-1],
    }


# ============================================================
# CACHE MANAGEMENT
# ============================================================

def clear_cache():

    """Clear cached financial information."""

    cached_functions = [
        _history,
        _batch,
        _info,
        _statements,
    ]

    for cached in cached_functions:

        cached.clear()

    with _failure_lock:

        _failure_until.clear()

    logger.info(
        "UFI data cache and failure cooldown cleared."
    )


# ============================================================
# HEALTH STATUS
# ============================================================

def get_data_engine_status() -> dict:

    """
    Return basic diagnostic information.

    Useful for future UFI system monitoring.
    """

    with _failure_lock:

        active_failures = sum(
            1
            for expiry in _failure_until.values()
            if expiry > time.monotonic()
        )

    return {
        "provider": "Yahoo Finance",
        "status": (
            "DEGRADED"
            if active_failures
            else "READY"
        ),
        "active_cooldowns": active_failures,
        "request_interval": REQUEST_INTERVAL,
        "history_cache_ttl": HISTORY_TTL,
        "info_cache_ttl": INFO_TTL,
    }
