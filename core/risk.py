"""Historical risk and performance statistics. Descriptive, never predictive.

Every function returns None (not zero) when there is not enough data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from core.config import RISK_FREE_RATE, TRADING_DAYS

MIN_RETURNS = 60


def returns_of(close: pd.Series) -> pd.Series:
    return close.pct_change().replace([np.inf, -np.inf], np.nan).dropna()


def drawdown(close: pd.Series) -> pd.Series:
    return close / close.cummax() - 1


def performance(close: pd.Series, rf: float = RISK_FREE_RATE) -> dict | None:
    """Return / risk summary of a daily price or equity series."""
    close = close.dropna()
    r = returns_of(close)
    if len(r) < MIN_RETURNS:
        return None
    years = len(r) / TRADING_DAYS
    total = close.iloc[-1] / close.iloc[0] - 1
    cagr = (1 + total) ** (1 / years) - 1 if total > -1 else -1.0
    vol = r.std() * np.sqrt(TRADING_DAYS)
    excess = r.mean() * TRADING_DAYS - rf
    shortfall = np.minimum(r - rf / TRADING_DAYS, 0)
    downside = np.sqrt((shortfall**2).mean()) * np.sqrt(TRADING_DAYS)
    dd = drawdown(close)
    cut = np.percentile(r, 5)
    losses = -r[r < 0].sum()
    return {
        "total_return": total * 100,
        "cagr": cagr * 100,
        "volatility": vol * 100,
        "sharpe": excess / vol if vol > 0 else None,
        "sortino": excess / downside if downside > 0 else None,
        "max_drawdown": -dd.min() * 100,
        "current_drawdown": -dd.iloc[-1] * 100,
        "calmar": cagr / -dd.min() if dd.min() < 0 else None,
        "var_95": -cut * 100,
        "cvar_95": -r[r <= cut].mean() * 100,
        "omega": r[r > 0].sum() / losses if losses > 0 else None,
        "ulcer": np.sqrt((dd**2).mean()) * 100,
        "observations": len(r),
    }


def aligned_returns(prices: dict[str, pd.Series]) -> pd.DataFrame:
    """Daily returns on the dates every series traded."""
    table = pd.DataFrame(prices).dropna()
    return table.pct_change().dropna()


def beta_stats(asset: pd.Series, benchmark: pd.Series) -> dict | None:
    r = aligned_returns({"a": asset, "b": benchmark})
    if len(r) < MIN_RETURNS or r["b"].var() == 0:
        return None
    beta = r["a"].cov(r["b"]) / r["b"].var()
    alpha = (r["a"].mean() - beta * r["b"].mean()) * TRADING_DAYS
    return {"beta": beta, "alpha": alpha * 100, "correlation": r["a"].corr(r["b"]), "observations": len(r)}


def relative_strength(asset: pd.Series, benchmark: pd.Series) -> dict[str, float | None]:
    """Asset return minus benchmark return, in percentage points."""
    table = pd.DataFrame({"a": asset, "b": benchmark}).dropna()
    result = {}
    for label, n in {"1M": 21, "3M": 63, "6M": 126, "1Y": 252}.items():
        if len(table) > n:
            move = (table.iloc[-1] / table.iloc[-n - 1] - 1) * 100
            result[label] = float(move["a"] - move["b"])
        else:
            result[label] = None
    return result


def hurst(close: pd.Series, max_lag: int = 20) -> float | None:
    """Scaling exponent of log-price differences: >0.5 persistent, <0.5 mean reverting."""
    values = np.log(close.dropna().to_numpy(dtype=float))
    if len(values) < 100:
        return None
    lags = np.arange(2, max_lag)
    spread = np.array([np.std(values[lag:] - values[:-lag]) for lag in lags])
    if np.any(spread <= 0):
        return None
    return float(np.clip(np.polyfit(np.log(lags), np.log(spread), 1)[0], 0, 1))


def entropy(returns: pd.Series, bins: int = 10) -> float | None:
    """Shannon entropy of the return histogram, scaled 0-100."""
    r = returns.dropna()
    if len(r) < MIN_RETURNS:
        return None
    counts, _ = np.histogram(r, bins=bins)
    p = counts[counts > 0] / counts.sum()
    return float(-(p * np.log2(p)).sum() / np.log2(bins) * 100)


def z_score(close: pd.Series, window: int = 50) -> float | None:
    if len(close) < window:
        return None
    recent = close.tail(window)
    std = recent.std()
    return float((recent.iloc[-1] - recent.mean()) / std) if std > 0 else None


def bootstrap(close: pd.Series, horizon: int = 20, simulations: int = 3000, seed: int = 42) -> dict | None:
    """Resample past daily returns. A range of historical scenarios, not a forecast."""
    r = returns_of(close)
    if len(r) < MIN_RETURNS:
        return None
    rng = np.random.default_rng(seed)
    final = close.iloc[-1] * np.prod(1 + rng.choice(r.to_numpy(), size=(simulations, horizon)), axis=1)
    low, median, high = np.percentile(final, [5, 50, 95])
    return {"p5": low, "median": median, "p95": high, "horizon": horizon, "simulations": simulations}
