"""Transparent rule-based screens. Every screen states its exact criteria."""
from __future__ import annotations

import pandas as pd

from core.indicators import add_indicators

MIN_BARS = 70


def analyse(symbol: str, frame: pd.DataFrame, benchmark: pd.DataFrame | None = None) -> dict | None:
    if frame is None or len(frame) < MIN_BARS:
        return None
    data = add_indicators(frame)
    last, prev = data.iloc[-1], data.iloc[-2]
    close = data["Close"]
    price = float(last["Close"])
    momentum_20 = (price / close.iloc[-21] - 1) * 100
    momentum_60 = (price / close.iloc[-61] - 1) * 100
    breakout = price > data["High"].iloc[-21:-1].max()
    uptrend = price > last["EMA_20"] > last["EMA_50"]
    rsi = last["RSI"]
    relative_volume = last["Volume_Ratio"]

    score = 25 if uptrend else 10 if price > last["EMA_50"] else 0
    score += 20 if 50 <= rsi <= 68 else 8 if 45 <= rsi < 50 else 0
    score += 15 if momentum_20 > 0 else 0
    score += 15 if momentum_60 > 0 else 0
    score += 15 if relative_volume >= 1.5 else 7 if relative_volume >= 1 else 0
    score += 10 if breakout else 0

    relative = None
    if benchmark is not None and not benchmark.empty:
        joined = pd.DataFrame({"a": close, "b": benchmark["Close"]}).dropna()
        if len(joined) > 63:
            move = joined.iloc[-1] / joined.iloc[-64] - 1
            relative = float((move["a"] - move["b"]) * 100)

    return {
        "Symbol": symbol,
        "Price": price,
        "Day %": (price / float(prev["Close"]) - 1) * 100,
        "20D %": momentum_20,
        "60D %": momentum_60,
        "vs Index 3M": relative,
        "RSI": rsi,
        "ADX": last["ADX"],
        "Rel. Volume": relative_volume,
        "ATR %": last["ATR"] / price * 100,
        "Uptrend": bool(uptrend),
        "Breakout": bool(breakout),
        "EMA20 gap (ATR)": (price - last["EMA_20"]) / last["ATR"] if last["ATR"] > 0 else None,
        "Above EMA50": bool(price > last["EMA_50"]),
        "Score": int(score),
        "Data date": data.index[-1].date(),
    }


# name -> (criteria text, row filter, sort column, ascending)
SCREENS = {
    "Composite score": (
        "All symbols ranked. Score: trend 25, RSI 50-68 20, 20-day momentum 15, "
        "60-day momentum 15, relative volume 15, breakout 10.",
        lambda t: t["Score"] >= 0, "Score", False),
    "Strong momentum": (
        "20-day and 60-day returns both positive, price > EMA20 > EMA50, RSI 55-75.",
        lambda t: (t["20D %"] > 0) & (t["60D %"] > 0) & t["Uptrend"] & t["RSI"].between(55, 75),
        "60D %", False),
    "Breakout candidates": (
        "Close above the highest high of the previous 20 sessions with relative volume >= 1.2.",
        lambda t: t["Breakout"] & (t["Rel. Volume"] >= 1.2), "Rel. Volume", False),
    "Trending": (
        "ADX >= 25 and price > EMA20 > EMA50.",
        lambda t: (t["ADX"] >= 25) & t["Uptrend"], "ADX", False),
    "Unusual volume": (
        "Latest volume at least 2x the previous 20-day average.",
        lambda t: t["Rel. Volume"] >= 2, "Rel. Volume", False),
    "High relative strength": (
        "3-month return beats the market index by at least 5 percentage points.",
        lambda t: pd.to_numeric(t["vs Index 3M"], errors="coerce") >= 5, "vs Index 3M", False),
    "Oversold": ("RSI(14) <= 30.", lambda t: t["RSI"] <= 30, "RSI", True),
    "Overbought": ("RSI(14) >= 70.", lambda t: t["RSI"] >= 70, "RSI", False),
    "Swing pullbacks": (
        "Above EMA50 with positive 60-day return, price within 1 ATR of EMA20, RSI 40-60.",
        lambda t: t["Above EMA50"] & (t["60D %"] > 0) & (t["EMA20 gap (ATR)"].abs() <= 1)
        & t["RSI"].between(40, 60),
        "60D %", False),
    "Latest-session movers": (
        "Latest daily bar moved at least 2% on relative volume >= 1.5. Daily, delayed data: "
        "not an intraday feed.",
        lambda t: (t["Day %"].abs() >= 2) & (t["Rel. Volume"] >= 1.5), "Day %", False),
}


def run_screen(table: pd.DataFrame, name: str) -> pd.DataFrame:
    if table.empty:
        return table
    _, rule, column, ascending = SCREENS[name]
    return table[rule(table).fillna(False)].sort_values(column, ascending=ascending)
