"""Facts for one company: the only thing the AI report is allowed to see."""
from __future__ import annotations

import pandas as pd

from core import risk
from core.indicators import multi_timeframe, period_returns, support_resistance, trend_label, trend_strength
from core.signals import score_latest


def _ratio_percent(value):
    return None if value is None else value * 100


def fundamentals(info: dict) -> dict:
    """Provider-reported snapshot, with units made explicit.

    Dividend yield is derived from the annual dividend and price when both exist,
    because yfinance has changed the unit of `dividendYield` between releases.
    """
    price = info.get("currentPrice") or info.get("previousClose")
    rate = info.get("dividendRate")
    dividend = rate / price * 100 if rate and price else info.get("dividendYield")
    return {
        "Market cap": info.get("marketCap"),
        "Trailing P/E": info.get("trailingPE"),
        "Forward P/E": info.get("forwardPE"),
        "Price / book": info.get("priceToBook"),
        "EPS (trailing)": info.get("trailingEps"),
        "Dividend yield %": dividend,
        "Return on equity %": _ratio_percent(info.get("returnOnEquity")),
        "Operating margin %": _ratio_percent(info.get("operatingMargins")),
        "Profit margin %": _ratio_percent(info.get("profitMargins")),
        "Revenue growth %": _ratio_percent(info.get("revenueGrowth")),
        "Revenue": info.get("totalRevenue"),
        "Net income": info.get("netIncomeToCommon"),
        "Debt / equity %": info.get("debtToEquity"),
        "Current ratio": info.get("currentRatio"),
    }


def technicals(data: pd.DataFrame) -> dict:
    """`data` must already carry indicators."""
    last = data.iloc[-1]
    close = data["Close"]
    returns = risk.returns_of(close)

    def hv(window):
        return float(returns.tail(window).std() * (252**0.5) * 100) if len(returns) >= window else None

    return {
        "trend": trend_label(last["Close"], last["EMA_20"], last["EMA_50"]),
        "trend_strength": trend_strength(last["ADX"]),
        "adx": last["ADX"], "rsi": last["RSI"], "macd": last["MACD"], "macd_signal": last["Signal_Line"],
        "ema20": last["EMA_20"], "ema50": last["EMA_50"], "ema200": last["EMA_200"],
        "atr_percent": last["ATR"] / last["Close"] * 100, "relative_volume": last["Volume_Ratio"],
        "volatility_20d": hv(20), "volatility_60d": hv(60),
        "returns": period_returns(close),
        "levels": support_resistance(data),
        "timeframes": multi_timeframe(data),
        "signal": score_latest(data),
    }


def facts_for_ai(symbol: str, info: dict, tech: dict, perf: dict | None, beta: dict | None,
                 headlines: list[dict], statements: dict) -> dict:
    def clean(value):
        if isinstance(value, dict):
            return {str(k): clean(v) for k, v in value.items()}
        if isinstance(value, list):
            return [clean(v) for v in value]
        if value is None or (not isinstance(value, str) and pd.isna(value)):
            return None
        return round(float(value), 3) if not isinstance(value, (str, int, bool)) else value

    income = statements.get("Income statement")
    rows = {}
    if income is not None:
        for name in ("Total Revenue", "Operating Income", "Net Income"):
            if name in income.index:
                rows[name] = {str(c)[:10]: v for c, v in income.loc[name].items()}
    return clean({
        "ticker": symbol, "company": info.get("longName"), "sector": info.get("sector"),
        "currency": info.get("currency"), "fundamentals": fundamentals(info),
        "annual_statements": rows,
        "technical": {k: v for k, v in tech.items() if k not in ("timeframes", "signal", "levels")},
        "timeframes": tech["timeframes"].to_dict("records"),
        "levels": tech["levels"],
        "historical_risk": perf, "versus_benchmark": beta,
        "headlines": [{"title": h["title"], "published": h["published"]} for h in headlines[:8]],
        "institutional_ownership": "not available",
    })
