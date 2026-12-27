"""Long-only daily backtest without look-ahead.

A signal seen at the close of one bar is filled at the next bar's open.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from core import risk
from core.indicators import add_indicators
from core.signals import signal_series


def toro_signals(data: pd.DataFrame) -> pd.Series:
    return signal_series(data)


def ema_cross_signals(data: pd.DataFrame) -> pd.Series:
    above = (data["EMA_20"] > data["EMA_50"]).astype(int)
    return above.diff().fillna(0).astype(int).where(data["EMA_50"].shift().notna(), 0)


def rsi_reversion_signals(data: pd.DataFrame) -> pd.Series:
    values = np.where(data["RSI"] < 30, 1, np.where(data["RSI"] > 55, -1, 0))
    return pd.Series(values, index=data.index)


STRATEGIES = {
    "TORO composite": (toro_signals, "Enter when the TORO score is >= 65, exit when <= 35."),
    "EMA 20/50 crossover": (ema_cross_signals, "Enter when EMA20 crosses above EMA50, exit on the cross below."),
    "RSI mean reversion": (rsi_reversion_signals, "Enter when RSI < 30, exit when RSI > 55."),
}


@dataclass
class Settings:
    capital: float = 100_000
    position: float = 1.0        # fraction of equity per trade
    commission: float = 0.0005   # per side
    slippage: float = 0.001      # per side
    stop_atr: float = 1.5        # 0 disables
    target_atr: float = 3.0      # 0 disables


def run(frame: pd.DataFrame, strategy: str, settings: Settings) -> dict | None:
    if frame is None or len(frame) < 120:
        return None
    data = add_indicators(frame)
    signals = STRATEGIES[strategy][0](data)
    start = 50
    cash, shares = settings.capital, 0.0
    entry: dict = {}
    trades, equity, held = [], [], []

    def close_trade(date, raw_price: float, reason: str) -> None:
        nonlocal cash, shares
        price = raw_price * (1 - settings.slippage)
        proceeds = shares * price * (1 - settings.commission)
        cash += proceeds
        trades.append({
            "Entry date": entry["date"], "Exit date": date,
            "Entry": entry["price"], "Exit": price,
            "Return %": (proceeds / entry["cost"] - 1) * 100,
            "P&L": proceeds - entry["cost"], "Exit reason": reason,
        })
        shares = 0.0

    for i in range(start, len(data)):
        bar, date = data.iloc[i], data.index[i]
        previous_signal = signals.iloc[i - 1]
        if shares and previous_signal == -1:
            close_trade(date, bar["Open"], "Signal")
        elif not shares and previous_signal == 1 and i > start:
            price = bar["Open"] * (1 + settings.slippage)
            budget = cash * settings.position
            shares = budget / (price * (1 + settings.commission))
            cash -= budget
            atr = data["ATR"].iloc[i - 1]
            entry = {
                "date": date, "price": price, "cost": budget,
                "stop": price - settings.stop_atr * atr if settings.stop_atr else None,
                "target": price + settings.target_atr * atr if settings.target_atr else None,
            }
        if shares:
            # If stop and target are both touched in one bar, assume the stop came first.
            if entry["stop"] and bar["Low"] <= entry["stop"]:
                close_trade(date, min(bar["Open"], entry["stop"]), "Stop")
            elif entry["target"] and bar["High"] >= entry["target"]:
                close_trade(date, max(bar["Open"], entry["target"]), "Target")
        equity.append(cash + shares * bar["Close"])
        held.append(bool(shares))

    curve = pd.Series(equity, index=data.index[start:])
    hold = settings.capital * data["Close"].iloc[start:] / data["Close"].iloc[start]
    table = pd.DataFrame(trades)
    wins = table[table["P&L"] > 0]["P&L"].sum() if trades else 0.0
    losses = -table[table["P&L"] <= 0]["P&L"].sum() if trades else 0.0
    return {
        "equity": curve,
        "buy_and_hold": hold,
        "trades": table,
        "open_position": bool(shares),
        "final_equity": float(curve.iloc[-1]),
        "total_return": (curve.iloc[-1] / settings.capital - 1) * 100,
        "hold_return": (hold.iloc[-1] / settings.capital - 1) * 100,
        "win_rate": float((table["P&L"] > 0).mean() * 100) if trades else None,
        "profit_factor": wins / losses if losses > 0 else None,
        "exposure": float(np.mean(held) * 100),
        "stats": risk.performance(curve),
        "hold_stats": risk.performance(hold),
    }
