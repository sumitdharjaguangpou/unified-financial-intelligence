"""Portfolio valuation, allocation and risk. Holdings live in the user's session."""
from __future__ import annotations

import numpy as np
import pandas as pd

from core.symbols import resolve

COLUMNS = ["Symbol", "Quantity", "Avg cost"]


def clean_holdings(table: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Validate editor / CSV input. Duplicate tickers are merged at weighted cost."""
    problems: list[str] = []
    if table is None or table.empty:
        return pd.DataFrame(columns=COLUMNS), problems
    lookup = {str(c).strip().lower(): c for c in table.columns}
    missing = [c for c in COLUMNS if c.lower() not in lookup]
    if missing:
        return pd.DataFrame(columns=COLUMNS), [f"Missing column(s): {', '.join(missing)}"]
    rows = []
    for _, row in table.iterrows():
        raw = row[lookup["symbol"]]
        if pd.isna(raw) or not str(raw).strip():
            continue
        symbol = resolve(raw)
        quantity = pd.to_numeric(row[lookup["quantity"]], errors="coerce")
        cost = pd.to_numeric(row[lookup["avg cost"]], errors="coerce")
        if not symbol or pd.isna(quantity) or pd.isna(cost) or quantity <= 0 or cost < 0:
            problems.append(f"Skipped invalid row: {raw}")
            continue
        rows.append({"Symbol": symbol, "Quantity": float(quantity), "Cost": float(quantity * cost)})
    if not rows:
        return pd.DataFrame(columns=COLUMNS), problems
    merged = pd.DataFrame(rows).groupby("Symbol", as_index=False).sum()
    merged["Avg cost"] = merged["Cost"] / merged["Quantity"]
    return merged[COLUMNS], problems


def value(holdings: pd.DataFrame, prices: dict[str, pd.DataFrame], info: dict[str, dict],
          fx: dict[str, float], base: str) -> tuple[pd.DataFrame, list[str]]:
    """Value holdings in the base currency. Rows lacking price or FX are excluded
    and reported rather than estimated."""
    rows, excluded = [], []
    for _, h in holdings.iterrows():
        symbol = h["Symbol"]
        frame = prices.get(symbol)
        currency = currency_of(symbol, info.get(symbol, {}))
        rate = 1.0 if currency == base else fx.get(currency or "")
        if frame is None or frame.empty:
            excluded.append(f"{symbol}: no price")
            continue
        if not rate:
            excluded.append(f"{symbol}: no {currency or 'unknown'}→{base} rate")
            continue
        price = float(frame["Close"].iloc[-1])
        market = price * h["Quantity"] * rate
        cost = h["Avg cost"] * h["Quantity"] * rate
        rows.append({
            "Symbol": symbol, "Sector": info.get(symbol, {}).get("sector") or "Unclassified",
            "Currency": currency, "Quantity": h["Quantity"], "Avg cost": h["Avg cost"], "Price": price,
            "Value": market, "Cost": cost, "P&L": market - cost,
            "P&L %": (market / cost - 1) * 100 if cost > 0 else None,
        })
    table = pd.DataFrame(rows)
    if not table.empty:
        table["Weight %"] = table["Value"] / table["Value"].sum() * 100
    return table, excluded


def currency_of(symbol: str, info: dict) -> str | None:
    currency = info.get("currency")
    if currency:
        return currency  # note: London pence is "GBp" and needs its own rate
    if symbol.endswith((".NS", ".BO")):
        return "INR"
    return None


def concentration(weights_percent: pd.Series) -> dict:
    w = weights_percent.to_numpy() / 100
    hhi = float(np.sum(w**2))
    return {"hhi": hhi, "effective_holdings": 1 / hhi if hhi else 0, "largest": float(w.max() * 100)}


def current_weight_series(valued: pd.DataFrame, prices: dict[str, pd.DataFrame]) -> pd.Series:
    """Hypothetical history of today's weights, rebalanced daily. Local-currency
    returns: exchange-rate moves are not included."""
    closes = pd.DataFrame({s: prices[s]["Close"] for s in valued["Symbol"]}).dropna()
    if len(closes) < 2:
        return pd.Series(dtype=float)
    weights = valued.set_index("Symbol")["Weight %"] / 100
    daily = (closes.pct_change().fillna(0) * weights[closes.columns]).sum(axis=1)
    return (1 + daily).cumprod() * 100
