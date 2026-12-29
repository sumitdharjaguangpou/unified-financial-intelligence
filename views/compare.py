import json

import pandas as pd
import plotly.express as px
import streamlit as st

from core import ai, data, research, risk
from core.config import benchmark_for
from core.symbols import parse_list
from ui import components as ui
from ui import state


def render() -> None:
    st.title("Compare")
    st.caption("Performance, risk, correlation and fundamentals for 2-6 stocks.")
    default = ", ".join(dict.fromkeys([state.symbol(), "TCS.NS", "HDFCBANK.NS"]))
    left, right = st.columns([3, 1])
    symbols = parse_list(left.text_input("Tickers (comma separated)", default), limit=6)
    period = right.selectbox("Period", ["6mo", "1y", "2y", "5y"], index=1)
    if len(symbols) < 2:
        st.info("Enter at least two tickers.")
        return
    bench_name, bench = benchmark_for(symbols[0])
    frames = data.get_many([*symbols, bench], period)
    found = [s for s in symbols if s in frames]
    if len(found) < len(symbols):
        st.warning("No data for: " + ", ".join(s for s in symbols if s not in frames))
    if len(found) < 2:
        return
    prices = {s: frames[s]["Close"] for s in found}
    if bench in frames:
        prices[bench_name] = frames[bench]["Close"]
    series = ui.rebased(prices)
    if not series:
        st.warning("These tickers have no overlapping dates.")
        return
    ui.line_chart(series, "Indexed (start = 100)")
    ui.data_status([frames[s] for s in found])

    rows = []
    for symbol in found:
        perf = risk.performance(prices[symbol])
        beta = risk.beta_stats(prices[symbol], frames[bench]["Close"]) if bench in frames else None
        if perf:
            rows.append({"Symbol": symbol, "Return %": perf["total_return"], "Volatility %": perf["volatility"],
                         "Sharpe": perf["sharpe"], "Sortino": perf["sortino"],
                         "Max DD %": perf["max_drawdown"], f"Beta ({bench_name})": beta and beta["beta"]})
    st.markdown("#### Risk and return")
    if rows:
        st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")

    returns = risk.aligned_returns({s: prices[s] for s in found})
    if len(returns) >= risk.MIN_RETURNS:
        st.markdown("#### Correlation of daily returns")
        fig = px.imshow(returns.corr().round(2), text_auto=True, zmin=-1, zmax=1, color_continuous_scale="RdBu_r")
        fig.update_layout(height=320 + 20 * len(found), margin=dict(l=8, r=8, t=8, b=8))
        ui.plot(fig)
        st.caption("Returns are matched by calendar date; markets in different time zones correlate less on a daily basis.")

    st.markdown("#### Fundamentals")
    info = {s: data.get_info(s) for s in found}
    table = pd.DataFrame({s: research.fundamentals(info[s]) for s in found})
    money_rows = ["Market cap", "Revenue", "Net income"]
    def cell(symbol: str, name: str, value) -> str:
        if name not in money_rows:
            return ui.number(value)
        key = "currency" if name == "Market cap" else "financialCurrency"
        return ui.money(value, info[symbol].get(key) or info[symbol].get("currency"))

    shown = pd.DataFrame(
        {s: [cell(s, i, v) for i, v in table[s].items()] for s in table},
        index=table.index,
    )
    st.dataframe(shown, width="stretch")
    st.caption("Money values are in each company's own currency.")

    key = (tuple(found), period)
    if st.button("Ask AI to compare", type="primary"):
        facts = {"risk_and_return": rows,
                 "fundamentals": {s: {"currency": info[s].get("financialCurrency"), **research.fundamentals(info[s])} for s in found}}
        try:
            with st.spinner("Comparing..."):
                text = ai.chat("Compare these companies: strengths, weaknesses, risks and data gaps. "
                               "Do not pick a winner or recommend a trade.\n\nDATA:\n" + json.dumps(facts, default=str))
            st.session_state["compare_report"] = (key, text)
        except ai.AIError as exc:
            st.error(str(exc))
    saved = st.session_state.get("compare_report")
    if saved and saved[0] == key:
        st.markdown(saved[1].replace("$", "\\$"))
