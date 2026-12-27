"""Single implementation of every technical indicator used in the app."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _wilder(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = _wilder(delta.clip(lower=0), period)
    loss = _wilder((-delta).clip(lower=0), period)
    value = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    return value.mask((loss == 0) & (gain > 0), 100.0)


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    previous = close.shift()
    return pd.concat([high - low, (high - previous).abs(), (low - previous).abs()], axis=1).max(axis=1)


def adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.DataFrame:
    """Wilder's ADX with +DI and -DI."""
    up = high.diff()
    down = -low.diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0)
    minus_dm = down.where((down > up) & (down > 0), 0.0)
    atr = _wilder(true_range(high, low, close), period).replace(0, np.nan)
    plus_di = 100 * _wilder(plus_dm, period) / atr
    minus_di = 100 * _wilder(minus_dm, period) / atr
    total = plus_di + minus_di
    dx = (100 * (plus_di - minus_di).abs() / total.replace(0, np.nan)).mask(total == 0, 0.0)
    return pd.DataFrame({"ADX": _wilder(dx, period), "DI_Plus": plus_di, "DI_Minus": minus_di})


def add_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with indicators. Values stay NaN until enough bars exist."""
    if frame is None or frame.empty:
        return pd.DataFrame()
    df = frame.copy()
    close, high, low, volume = df["Close"], df["High"], df["Low"], df["Volume"]
    for span in (9, 20, 50, 200):
        df[f"EMA_{span}"] = close.ewm(span=span, adjust=False, min_periods=span).mean()
    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    df["MACD"] = macd.where(np.arange(len(df)) >= 25)
    df["Signal_Line"] = df["MACD"].ewm(span=9, adjust=False, min_periods=9).mean()
    df["RSI"] = rsi(close)
    df["ATR"] = _wilder(true_range(high, low, close), 14)
    df[["ADX", "DI_Plus", "DI_Minus"]] = adx(high, low, close)
    # Relative volume compares today with the *previous* 20 sessions.
    average = volume.shift().rolling(20).mean()
    df["Volume_Ratio"] = volume / average.replace(0, np.nan)
    mid, std = close.rolling(20).mean(), close.rolling(20).std()
    df["BB_Upper"], df["BB_Lower"] = mid + 2 * std, mid - 2 * std
    return df


def support_resistance(frame: pd.DataFrame, window: int = 5, lookback: int = 252) -> dict:
    """Cluster swing highs/lows into price levels around the last close.

    A swing point is the extreme of `window` bars either side. Levels within one
    ATR of each other are merged; `touches` counts the swing points merged.
    """
    empty = {"support": [], "resistance": []}
    data = frame.tail(lookback)
    if len(data) < 2 * window + 20:
        return empty
    span = 2 * window + 1
    highs = data["High"][data["High"] == data["High"].rolling(span, center=True).max()]
    lows = data["Low"][data["Low"] == data["Low"].rolling(span, center=True).min()]
    points = sorted([*highs.tolist(), *lows.tolist()])
    if not points:
        return empty
    last = float(data["Close"].iloc[-1])
    tolerance = float(true_range(data["High"], data["Low"], data["Close"]).tail(14).mean())
    clusters: list[list[float]] = [[points[0]]]
    for price in points[1:]:
        if price - clusters[-1][0] <= tolerance:
            clusters[-1].append(price)
        else:
            clusters.append([price])
    levels = [{"level": float(np.mean(c)), "touches": len(c)} for c in clusters]
    return {
        "support": sorted((x for x in levels if x["level"] < last), key=lambda x: -x["level"])[:3],
        "resistance": sorted((x for x in levels if x["level"] > last), key=lambda x: x["level"])[:3],
    }


def trend_label(last: float, fast: float, slow: float) -> str:
    if any(pd.isna(v) for v in (last, fast, slow)):
        return "Insufficient data"
    if last > fast > slow:
        return "Uptrend"
    if last < fast < slow:
        return "Downtrend"
    return "Mixed"


def trend_strength(adx_value: float) -> str:
    if pd.isna(adx_value):
        return "Insufficient data"
    if adx_value >= 40:
        return "Very strong"
    if adx_value >= 25:
        return "Strong"
    if adx_value >= 20:
        return "Developing"
    return "Weak / range"


def multi_timeframe(frame: pd.DataFrame) -> pd.DataFrame:
    """Trend and momentum on daily, weekly and monthly bars (EMA 10/20 + RSI).
    The current week and month are still forming."""
    rows = []
    rules = {"Daily": None, "Weekly": "W-FRI", "Monthly": "ME"}
    for label, rule in rules.items():
        bars = frame if rule is None else frame.resample(rule).agg({"Close": "last"}).dropna()
        close = bars["Close"]
        if len(close) < 24:
            rows.append({"Timeframe": label, "Trend": "Insufficient data", "RSI": None, "Bars": len(close)})
            continue
        fast = close.ewm(span=10, adjust=False).mean().iloc[-1]
        slow = close.ewm(span=20, adjust=False).mean().iloc[-1]
        value = rsi(close).iloc[-1]
        rows.append({
            "Timeframe": label,
            "Trend": trend_label(close.iloc[-1], fast, slow),
            "RSI": None if pd.isna(value) else round(float(value), 1),
            "Bars": len(close),
        })
    return pd.DataFrame(rows)


def period_returns(close: pd.Series) -> dict[str, float | None]:
    spans = {"1W": 5, "1M": 21, "3M": 63, "6M": 126, "1Y": 252}
    return {
        k: float((close.iloc[-1] / close.iloc[-n - 1] - 1) * 100) if len(close) > n else None
        for k, n in spans.items()
    }
