"""
UFI MULTI-PROVIDER EVENTS ENGINE

Primary: Finnhub
Fallback: Alpha Vantage

Normalizes both providers into a common earnings format.
"""

import logging
from io import StringIO

import pandas as pd
import requests
import streamlit as st

logger = logging.getLogger(__name__)

FINNHUB_URL = "https://finnhub.io/api/v1"
ALPHA_URL = "https://www.alphavantage.co/query"


# =====================================================
# API KEYS
# =====================================================

def get_key(name):

    try:
        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return ""


# =====================================================
# COMMON DATA FORMAT
# =====================================================

EARNINGS_COLUMNS = [
    "date",
    "symbol",
    "hour",
    "quarter",
    "year",
    "epsEstimate",
    "epsActual",
    "revenueEstimate",
    "revenueActual",
]


def normalize_finnhub(data):

    frame = pd.DataFrame(data or [])

    if frame.empty:
        return frame

    for column in EARNINGS_COLUMNS:

        if column not in frame.columns:
            frame[column] = None

    frame["date"] = pd.to_datetime(
        frame["date"],
        errors="coerce"
    )

    return frame[EARNINGS_COLUMNS]


def normalize_alpha(data):

    if data is None or data.empty:
        return pd.DataFrame()

    frame = data.copy()

    rename = {
        "reportDate": "date",
        "estimate": "epsEstimate",
        "fiscalDateEnding": "quarter",
    }

    frame.rename(columns=rename, inplace=True)

    frame["date"] = pd.to_datetime(
        frame["date"],
        errors="coerce"
    )

    frame["hour"] = None
    frame["year"] = frame["date"].dt.year

    frame["epsActual"] = None
    frame["revenueEstimate"] = None
    frame["revenueActual"] = None

    for column in EARNINGS_COLUMNS:

        if column not in frame.columns:
            frame[column] = None

    return frame[EARNINGS_COLUMNS]


# =====================================================
# FINNHUB PROVIDER
# =====================================================

def fetch_finnhub(start_date, end_date):

    api_key = get_key("FINNHUB_API_KEY")

    if not api_key:
        return None, "Finnhub API key is missing."

    try:

        response = requests.get(
            f"{FINNHUB_URL}/calendar/earnings",

            params={
                "from": str(start_date),
                "to": str(end_date),
                "international": "true",
            },

            headers={
                "X-Finnhub-Token": api_key
            },

            timeout=20
        )

        response.raise_for_status()

        result = response.json()

        if not isinstance(result, dict):
            return None, "Invalid Finnhub response."

        events = result.get("earningsCalendar", [])

        frame = normalize_finnhub(events)

        return frame, None

    except requests.HTTPError as error:

        status = error.response.status_code

        if status == 401:
            message = "Finnhub rejected the API key."

        elif status == 403:
            message = "Finnhub subscription does not permit this request."

        elif status == 429:
            message = "Finnhub API rate limit reached."

        else:
            message = f"Finnhub HTTP error: {status}"

        logger.warning(message)

        return None, message

    except Exception as error:

        logger.exception("Finnhub request failed")

        return None, f"Finnhub connection failed: {error}"


# =====================================================
# ALPHA VANTAGE PROVIDER
# =====================================================

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_alpha_vantage(_api_key, horizon):

    if not _api_key:
        return pd.DataFrame(), "Alpha Vantage API key is missing."

    try:

        response = requests.get(

            ALPHA_URL,

            params={
                "function": "EARNINGS_CALENDAR",
                "horizon": horizon,
                "apikey": _api_key,
            },

            timeout=30
        )

        response.raise_for_status()

        content = response.text.strip()

        if not content:
            return pd.DataFrame(), "Alpha Vantage returned an empty response."

        # Alpha Vantage may return JSON errors instead of CSV.
        if content.startswith("{"):

            return pd.DataFrame(), (
                "Alpha Vantage returned an API message: "
                + content[:300]
            )

        frame = pd.read_csv(StringIO(content))

        if frame.empty:
            return pd.DataFrame(), None

        if "symbol" not in frame.columns or "reportDate" not in frame.columns:

            return pd.DataFrame(), (
                "Unexpected Alpha Vantage response format."
            )

        return frame, None

    except Exception as error:

        logger.exception("Alpha Vantage request failed")

        return pd.DataFrame(), (
            f"Alpha Vantage connection failed: {error}"
        )


# =====================================================
# PROVIDER MANAGER
# =====================================================

def get_earnings_calendar(start_date, end_date):

    """
    Returns:
        dataframe
        provider_name
        error_message
    """

    start = pd.Timestamp(start_date).normalize()
    end = pd.Timestamp(end_date).normalize()

    today = pd.Timestamp.now().normalize()

    # -------------------------------------------------
    # 1. TRY FINNHUB
    # -------------------------------------------------

    finnhub_data, finnhub_error = fetch_finnhub(
        start.date(),
        end.date()
    )

    if finnhub_data is not None:

        finnhub_data = finnhub_data.dropna(
            subset=["date"]
        )

        return (
            finnhub_data,
            "Finnhub",
            None
        )

    # -------------------------------------------------
    # 2. TRY ALPHA VANTAGE
    # -------------------------------------------------

    alpha_key = get_key("ALPHA_VANTAGE_API_KEY")

    if not alpha_key:

        return (
            pd.DataFrame(),
            None,
            f"{finnhub_error} Alpha Vantage API key is also missing."
        )

    # Alpha Vantage only provides upcoming earnings.
    if start < today:

        return (
            pd.DataFrame(),
            None,
            (
                f"{finnhub_error} Alpha Vantage only supports "
                "upcoming earnings, not historical calendar dates."
            )
        )

    days_ahead = (end - today).days

    if days_ahead <= 90:
        horizon = "3month"

    elif days_ahead <= 180:
        horizon = "6month"

    elif days_ahead <= 365:
        horizon = "12month"

    else:

        return (
            pd.DataFrame(),
            None,
            (
                f"{finnhub_error} Alpha Vantage supports "
                "a maximum 12-month calendar horizon."
            )
        )

    alpha_raw, alpha_error = fetch_alpha_vantage(
        alpha_key,
        horizon
    )

    if alpha_error:

        return (
            pd.DataFrame(),
            None,
            f"{finnhub_error} Backup provider: {alpha_error}"
        )

    alpha_data = normalize_alpha(alpha_raw)

    if alpha_data.empty:

        return (
            alpha_data,
            "Alpha Vantage",
            None
        )

    # Apply requested date range.
    alpha_data = alpha_data[
        (alpha_data["date"] >= start)
        &
        (alpha_data["date"] <= end)
    ].copy()

    return (
        alpha_data,
        "Alpha Vantage",
        None
    )