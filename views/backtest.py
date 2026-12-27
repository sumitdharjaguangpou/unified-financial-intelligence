import streamlit as st

from core import backtest, data
from ui import components as ui
from ui import state


def render() -> None:
    st.title("Backtest")
    symbol = state.symbol()
    st.caption(f"Long-only daily simulation for **{symbol}** (change it in the sidebar).")
    with st.form("backtest"):
        a, b, c = st.columns(3)
        strategy = a.selectbox("Strategy", list(backtest.STRATEGIES))
        period = b.selectbox("History", ["1y", "2y", "5y", "10y"], index=2)
        capital = c.number_input("Starting capital", 1_000, 100_000_000, 100_000, 1_000)
        a, b, c = st.columns(3)
        position = a.slider("Position size (% of equity)", 10, 100, 100, 10)
        commission = b.number_input("Commission per side (%)", 0.0, 1.0, 0.05, 0.01)
        slippage = c.number_input("Slippage per side (%)", 0.0, 1.0, 0.10, 0.05)
        a, b = st.columns(2)
        stop = a.slider("Stop (ATR multiples, 0 = off)", 0.0, 5.0, 1.5, 0.5)
        target = b.slider("Target (ATR multiples, 0 = off)", 0.0, 10.0, 3.0, 0.5)
        run = st.form_submit_button("Run backtest", type="primary")
    if run:
        settings = backtest.Settings(capital, position / 100, commission / 100, slippage / 100, stop, target)
        with st.spinner("Simulating..."):
            result = backtest.run(data.get_history(symbol, period), strategy, settings)
        if result is None:
            st.session_state.pop("backtest", None)
            st.error("At least 120 daily bars are needed. Check the ticker or choose a longer history.")
            return
        st.session_state["backtest"] = (symbol, strategy, period, result)

    saved = st.session_state.get("backtest")
    if not saved or saved[0] != symbol:
        st.info(backtest.STRATEGIES[strategy][1])
        return
    _, used, period_used, result = saved
    st.subheader(f"{used} · {symbol} · {period_used}")
    stats, hold = result["stats"] or {}, result["hold_stats"] or {}
    ui.metrics([
        ("Strategy return", ui.number(result["total_return"], 1, "%", signed=True)),
        ("Buy & hold return", ui.number(result["hold_return"], 1, "%", signed=True)),
        ("Max drawdown", ui.number(stats.get("max_drawdown"), 1, "%")),
        ("Buy & hold drawdown", ui.number(hold.get("max_drawdown"), 1, "%")),
        ("Sharpe", ui.number(stats.get("sharpe"))),
        ("Sortino", ui.number(stats.get("sortino"))),
        ("Win rate (closed)", ui.number(result["win_rate"], 0, "%")),
        ("Profit factor", ui.number(result["profit_factor"])),
        ("Closed trades", str(len(result["trades"]))),
        ("Time in market", ui.number(result["exposure"], 0, "%")),
    ])
    if result["open_position"]:
        st.caption("A position is still open; it is marked at the last close and not counted as a trade.")
    ui.line_chart({"Strategy": result["equity"], "Buy & hold": result["buy_and_hold"]}, "Equity")
    if not result["trades"].empty:
        st.dataframe(result["trades"].round({"Entry": 2, "Exit": 2, "Return %": 2, "P&L": 2}), hide_index=True, width="stretch")
        st.download_button("Download trades", result["trades"].to_csv(index=False).encode(), "trades.csv", "text/csv")
    st.caption("Signals fill at the next open. Ignores taxes, liquidity and dividends timing. Trying many settings "
               "on one history overfits; past performance does not predict future results.")
