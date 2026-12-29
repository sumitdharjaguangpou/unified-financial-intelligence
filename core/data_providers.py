"""
UFI - ALTERNATIVE DATA PROVIDERS

TejHQ integration for Indian equities.

Supports:
- NSE
- BSE
- Adjusted daily historical prices
"""

import logging
import requests
import streamlit as st
import pandas as pd

from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

BASE_URL = "https://api.tejhq.dev/v1"


def get_api_key():

    try:
        return st.secrets.get("TEJHQ_API_KEY", "")

    except Exception:
        return ""


def normalise_symbol(symbol):

    symbol = symbol.upper().strip()

    if symbol.endswith(".NS"):
        return symbol[:-3], "nse"

    if symbol.endswith(".BO"):
        return symbol[:-3], "bse"

    return symbol, "nse"


def fetch_adjusted_history(symbol, period="1y"):

    api_key = get_api_key()

    if not api_key:
        logger.warning("TejHQ API key unavailable.")
        return pd.DataFrame()

    symbol, exchange = normalise_symbol(symbol)

    period_days = {
        "1mo": 30,
        "3mo": 90,
        "6mo": 180,
        "1y": 365,
        "2y": 730,
        "5y": 1825,
        "10y": 3650,
        "max": 6000,
    }

    days = period_days.get(period, 365)

    end_date = datetime.now().date()

    start_date = end_date - timedelta(days=days)

    url = (
        f"{BASE_URL}/adjusted/"
        f"{exchange}/{symbol}"
    )

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    params = {
        "from": start_date.isoformat(),
        "to": end_date.isoformat()
    }

    try:

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        payload = response.json()

        rows = (
            payload.get("data", [])
            if isinstance(payload, dict)
            else payload
        )

        if not isinstance(rows, list) or not rows:

            return pd.DataFrame()

        frame = pd.DataFrame(rows)

        frame.columns = [
            str(col).lower()
            for col in frame.columns
        ]

        required = {
            "date",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "adj_factor_cumulative",
            "adj_close",
        }

        if not required.issubset(frame.columns):

            logger.warning(
                "Unexpected TejHQ schema: %s",
                list(frame.columns)
            )

            return pd.DataFrame()

        frame["date"] = pd.to_datetime(
            frame["date"],
            errors="coerce"
        )

        frame = frame.dropna(
            subset=["date"]
        )

        numeric_columns = [
            "open",
            "high",
            "low",
            "close",
            "volume",
            "adj_factor_cumulative",
            "adj_close",
        ]

        for col in numeric_columns:

            frame[col] = pd.to_numeric(
                frame[col],
                errors="coerce"
            )

        frame = frame.dropna(
            subset=["open", "high", "low", "close",
                    "volume", "adj_factor_cumulative",
                    "adj_close"]
        )

        if frame.empty:
            return pd.DataFrame()

        # Adjust OHLC using the cumulative adjustment factor.
        frame["Open"] = (
            frame["open"] *
            frame["adj_factor_cumulative"]
        )

        frame["High"] = (
            frame["high"] *
            frame["adj_factor_cumulative"]
        )

        frame["Low"] = (
            frame["low"] *
            frame["adj_factor_cumulative"]
        )

        frame["Close"] = frame["adj_close"]

        # Volume remains unadjusted.
        frame["Volume"] = frame["volume"]

        frame = frame.set_index("date")

        result = frame[
            ["Open", "High", "Low", "Close", "Volume"]
        ].copy()

        result.index = pd.DatetimeIndex(
            result.index
        ).normalize()

        result = result[
            ~result.index.duplicated(keep="last")
        ].sort_index()

        result.attrs["provider"] = "TejHQ"

        result.attrs["adjustment"] = "back_adjusted"

        result.attrs["fetched_at"] = (
            datetime.utcnow().isoformat()
        )

        return result

    except requests.RequestException as exc:

        logger.error(
            "TejHQ API request failed for %s: %s",
            symbol,
            exc
        )

        return pd.DataFrame()

    except Exception:

        logger.exception(
            "TejHQ processing failed for %s",
            symbol
        )

        return pd.DataFrame()