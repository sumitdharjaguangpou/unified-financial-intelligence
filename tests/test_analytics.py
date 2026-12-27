import numpy as np
import pandas as pd
import pytest
from conftest import make_ohlcv

from core import backtest, portfolio, risk, scanner
from core.indicators import add_indicators, adx, multi_timeframe, rsi, support_resistance
from core.signals import score_latest
from core.symbols import parse_list, resolve


def test_rsi_bounds_and_direction():
    up = pd.Series(np.arange(1.0, 101.0))
    assert rsi(up).iloc[-1] > 99
    assert rsi(up[::-1].reset_index(drop=True)).iloc[-1] < 1


@pytest.mark.parametrize("drift", [0.01, -0.01])
def test_adx_reads_strong_trends_in_both_directions(drift):
    data = add_indicators(make_ohlcv(drift=drift, noise=0.002))
    assert data["ADX"].iloc[-1] > 40
    assert (data["DI_Plus"].iloc[-1] > data["DI_Minus"].iloc[-1]) == (drift > 0)
    assert list(adx(data["High"], data["Low"], data["Close"]).columns) == ["ADX", "DI_Plus", "DI_Minus"]


def test_timeframes_levels_and_score(ohlcv):
    data = add_indicators(ohlcv)
    assert len(multi_timeframe(data)) == 3
    levels = support_resistance(data)
    last = data["Close"].iloc[-1]
    assert all(x["level"] <= last for x in levels["support"])
    assert all(x["level"] >= last for x in levels["resistance"])
    assert 0 <= score_latest(data)["score"] <= 100


def test_performance_matches_hand_calculation(ohlcv):
    close = ohlcv["Close"]
    stats = risk.performance(close, 0.0)
    returns = close.pct_change().dropna()
    assert stats["total_return"] == pytest.approx((close.iloc[-1] / close.iloc[0] - 1) * 100)
    assert stats["volatility"] == pytest.approx(returns.std() * np.sqrt(252) * 100)
    assert stats["sharpe"] == pytest.approx(returns.mean() / returns.std() * np.sqrt(252))
    assert stats["max_drawdown"] == pytest.approx(-(close / close.cummax() - 1).min() * 100)  # positive magnitude


def test_short_history_gives_no_statistics():
    assert risk.performance(make_ohlcv(30)["Close"]) is None


def test_beta_of_an_asset_against_itself_is_one(ohlcv):
    stats = risk.beta_stats(ohlcv["Close"], ohlcv["Close"])
    assert stats["beta"] == pytest.approx(1)
    assert stats["correlation"] == pytest.approx(1)


def test_entropy_range(ohlcv):
    assert 0 <= risk.entropy(risk.returns_of(ohlcv["Close"])) <= 100


@pytest.mark.parametrize("strategy", list(backtest.STRATEGIES))
def test_backtest_runs_and_costs_reduce_equity(strategy):
    data = make_ohlcv(600, seed=4)
    free = backtest.run(data, strategy, backtest.Settings(100_000, commission=0, slippage=0))
    costly = backtest.run(data, strategy, backtest.Settings(100_000, commission=0.01, slippage=0.01))
    assert len(free["equity"]) == len(free["buy_and_hold"]) > 100
    if free["trades"].shape[0]:
        assert costly["final_equity"] < free["final_equity"]


def test_backtest_has_no_lookahead():
    data = make_ohlcv(600, seed=7)
    settings = backtest.Settings(100_000)
    full = backtest.run(data, "EMA 20/50 crossover", settings)["equity"]
    cut = backtest.run(data.iloc[:500], "EMA 20/50 crossover", settings)["equity"]
    pd.testing.assert_series_equal(full.loc[cut.index], cut)


def test_backtest_needs_history():
    assert backtest.run(make_ohlcv(50), "TORO composite", backtest.Settings(1000)) is None


def test_screens(ohlcv):
    table = pd.DataFrame([scanner.analyse(s, make_ohlcv(seed=i), ohlcv) for i, s in enumerate("ABCD")])
    for name in scanner.SCREENS:
        assert set(scanner.run_screen(table, name)["Symbol"]) <= set("ABCD")
    assert scanner.analyse("X", make_ohlcv(20), ohlcv) is None


def test_symbols():
    assert resolve("tata motors") == "TMPV.NS"
    assert resolve(" aapl ") == "AAPL"
    assert resolve("<script>") == ""
    assert parse_list("AAPL, aapl\nMSFT") == ["AAPL", "MSFT"]


def test_portfolio_merges_values_and_excludes(ohlcv):
    raw = pd.DataFrame({"Symbol": ["AAPL", "AAPL", "MSFT", "BAD"], "Quantity": [1, 3, 2, -1],
                        "Avg cost": [100, 200, 50, 1]})
    holdings, problems = portfolio.clean_holdings(raw)
    assert holdings.set_index("Symbol").loc["AAPL", "Avg cost"] == 175
    assert len(problems) == 1
    prices = {"AAPL": ohlcv, "MSFT": ohlcv}
    info = {"AAPL": {"currency": "USD"}, "MSFT": {"currency": "EUR"}}
    table, excluded = portfolio.value(holdings, prices, info, {}, "USD")
    assert list(table["Symbol"]) == ["AAPL"] and len(excluded) == 1
    assert table["Weight %"].sum() == pytest.approx(100)
    assert portfolio.concentration(table["Weight %"])["effective_holdings"] == pytest.approx(1)
