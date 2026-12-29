"""
UFI PROVIDER MANAGER

Primary provider:
Yahoo Finance

Fallback provider:
TejHQ

TejHQ supports Indian daily historical data only.
"""

import logging

import pandas as pd

from core import data_providers

logger = logging.getLogger(__name__)


def get_fallback_history(
    symbol,
    period="1y"
):

    """
    Retrieve historical data from TejHQ.

    Returns an empty DataFrame when unavailable.
    """

    if not symbol:
        return pd.DataFrame()

    # TejHQ currently supports NSE and BSE.
    symbol = symbol.upper().strip()

    if not (
        symbol.endswith(".NS")
        or symbol.endswith(".BO")
    ):

        logger.info(
            "TejHQ fallback skipped for unsupported symbol: %s",
            symbol
        )

        return pd.DataFrame()

    try:

        logger.warning(
            "Switching to TejHQ fallback for %s",
            symbol
        )

        frame = data_providers.fetch_adjusted_history(
            symbol,
            period
        )

        if frame is None or frame.empty:

            logger.warning(
                "TejHQ returned no usable data for %s",
                symbol
            )

            return pd.DataFrame()

        frame.attrs["provider"] = "TejHQ"

        return frame

    except Exception:

        logger.exception(
            "TejHQ fallback failed for %s",
            symbol
        )

        return pd.DataFrame()


def get_history_with_fallback(
    yahoo_function,
    symbol,
    period="1y"
):

    """
    Try Yahoo Finance first.

    If Yahoo fails, use TejHQ.
    """

    try:

        yahoo_data = yahoo_function(
            symbol,
            period
        )

        if (
            isinstance(yahoo_data, pd.DataFrame)
            and not yahoo_data.empty
        ):

            yahoo_data.attrs["provider"] = (
                yahoo_data.attrs.get(
                    "provider",
                    "Yahoo Finance"
                )
            )

            return yahoo_data

        logger.warning(
            "Yahoo Finance returned empty data for %s",
            symbol
        )

    except Exception:

        logger.exception(
            "Yahoo Finance failed for %s",
            symbol
        )

    # Fallback.
    return get_fallback_history(
        symbol,
        period
    )