"""TORO AI rule-based composite score, using the shared indicators and regime.

0-100: 50 is neutral, >= 65 is a bullish rule reading, <= 35 bearish. It is a
description of current conditions, not a probability of profit.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from core.regime import market_regime_engine

BUY_LEVEL, SELL_LEVEL = 65, 35

# TORO AI's regime multipliers for (trend, momentum, mean reversion, volume, volatility).
_WEIGHTS = {
    "TRENDING_BULL": (1.4, 1.3, 0.5, 1.2, 0.8),
    "TRENDING_BEAR": (1.3, 1.2, 0.6, 1.1, 0.9),
    "SIDEWAYS": (0.6, 0.7, 1.5, 1.0, 1.2),
    "HIGH_VOLATILITY": (0.5, 0.6, 1.2, 1.3, 1.5),
    "ACCUMULATION": (1.2, 1.1, 0.8, 1.4, 0.7),
}
_REGIME_BIAS = {"TRENDING_BULL": 5, "TRENDING_BEAR": -5, "HIGH_VOLATILITY": -8, "ACCUMULATION": 3}


def score_latest(data: pd.DataFrame) -> dict | None:
    """Score the last row of an indicator-enriched frame (needs 50+ bars)."""
    if len(data) < 50:
        return None
    last = data.iloc[-1]
    if any(pd.isna(last.get(c)) for c in ("EMA_20", "EMA_50", "MACD", "ATR", "Close")):
        return None
    regime = market_regime_engine.detect(data).get("regime", "NEUTRAL")
    trend, momentum, reversion, volume, volatility = _WEIGHTS.get(regime, (1.0,) * 5)

    score = 50.0
    reasons = [f"Regime: {regime.replace('_', ' ').title()}"]

    def add(points: float, text: str) -> None:
        nonlocal score
        score += points
        reasons.append(f"{text} ({points:+.0f})")

    window = data["Close"].tail(20)
    z = (last["Close"] - window.mean()) / window.std() if window.std() > 0 else 0.0
    if z < -2:
        add(20 * reversion, f"Stretched below 20-day mean, z={z:.2f}")
    elif z < -1:
        add(10 * reversion, f"Below 20-day mean, z={z:.2f}")
    elif z > 2:
        add(-20 * reversion, f"Stretched above 20-day mean, z={z:.2f}")

    spread = (last["EMA_20"] - last["EMA_50"]) / last["EMA_50"]
    if abs(spread) > 0.02:
        add(np.sign(spread) * 15 * trend, "EMA 20 vs EMA 50 trend")

    if abs(last["MACD"]) / last["Close"] > 0.01:
        add(np.sign(last["MACD"]) * 12 * momentum, "MACD momentum")

    if last.get("Volume_Ratio", np.nan) > 1.5:
        add((10 if score > 50 else -10) * volume, "Heavy volume confirms direction")

    if last["ATR"] / last["Close"] > 0.03:
        add(-5 * volatility, "High daily range")

    if regime in _REGIME_BIAS:
        add(_REGIME_BIAS[regime], "Regime adjustment")
    elif regime == "SIDEWAYS" and abs(z) > 1:
        add(5, "Range-bound mean reversion")

    value = float(np.clip((score - 50) * 0.7 + 50, 5, 95))
    reading = "Bullish" if value >= BUY_LEVEL else "Bearish" if value <= SELL_LEVEL else "Neutral"
    return {"score": round(value, 1), "reading": reading, "regime": regime, "reasons": reasons}


def signal_series(data: pd.DataFrame) -> pd.Series:
    """+1 / -1 / 0 per bar, each computed only from data up to that bar."""
    values = np.zeros(len(data), dtype=int)
    for i in range(49, len(data)):
        result = score_latest(data.iloc[: i + 1])
        if result:
            values[i] = 1 if result["score"] >= BUY_LEVEL else -1 if result["score"] <= SELL_LEVEL else 0
    return pd.Series(values, index=data.index)
