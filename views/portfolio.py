import pandas as pd
import plotly.express as px
import streamlit as st

from core import data, portfolio, risk
from core.config import benchmark_for
from ui import components as ui


def _import() -> None:
    upload = st.session_state["pf_file"]
    if upload is None:
        return
    try:
        table = pd.read_csv(upload)
    except (ValueError, UnicodeDecodeError) as exc:
        st.session_state["pf_problems"] = [f"Could not read the CSV: {exc}"]
        return
    cleaned, problems = portfolio.clean_holdings(table)
    st.session_state["pf_problems"] = problems
    if not cleaned.empty:
        st.session_state["holdings"] = cleaned
        st.session_state["pf_version"] = st.session_state.get("pf_version", 0) + 1


def _from_watchlist() -> None:
    current = st.session_state["holdings"]
    new = [s for s in st.session_state["watchlist"] if s not in set(current["Symbol"])]
    rows = pd.DataFrame({"Symbol": new, "Quantity": float("nan"), "Avg cost": float("nan")})
    st.session_state["holdings"] = pd.concat([current, rows], ignore_index=True)
    st.session_state["pf_version"] = st.session_state.get("pf_version", 0) + 1


def _pie(table: pd.DataFrame, column: str) -> None:
    fig = px.pie(table, values="Value", names=column, hole=0.55, color_discrete_sequence=ui.PALETTE)
    fig.update_layout(height=300, margin=dict(l=8, r=8, t=30, b=8), title=f"By {column.lower()}")
    ui.plot(fig)


def _editor() -> pd.DataFrame:
    st.file_uploader("Import CSV (Symbol, Quantity, Avg cost)", type="csv", key="pf_file", on_change=_import)
    if st.session_state["watchlist"]:
        st.button("Add watchlist tickers as rows", on_click=_from_watchlist)
    # The editor keeps its own edits, so its input must stay unchanged between reruns.
    version = st.session_state.get("pf_version", 0)
    base_key = f"pf_base_{version}"
    if base_key not in st.session_state or f"pf_editor_{version}" not in st.session_state:
        st.session_state[base_key] = st.session_state["holdings"].reset_index(drop=True)
    edited = st.data_editor(
        st.session_state[base_key], num_rows="dynamic", hide_index=True, width="stretch", key=f"pf_editor_{version}",
        column_config={"Symbol": st.column_config.TextColumn(required=True),
                       "Quantity": st.column_config.NumberColumn(min_value=0.0),
                       "Avg cost": st.column_config.NumberColumn(min_value=0.0, help="Per share, in listing currency")},
    )
    st.session_state["holdings"] = edited
    return edited


def render() -> None:
    st.title("Portfolio")
    st.caption("Saved in this browser on this device. Export a CSV as a backup or to move it.")
    edited = _editor()
    holdings, problems = portfolio.clean_holdings(edited)
    for message in [*problems, *st.session_state.pop("pf_problems", [])]:
        st.warning(message)
    if holdings.empty:
        st.info("Add a ticker, quantity and average cost to begin.")
        return
    st.download_button("Export CSV", holdings.to_csv(index=False).encode(), "portfolio.csv", "text/csv")

    base = st.radio("Value in", ["INR", "USD"], horizontal=True)
    symbols = holdings["Symbol"].tolist()
    with st.spinner("Valuing holdings..."):
        prices = data.get_many(symbols, "1y")
        info = {s: data.get_info(s) for s in symbols}
        currencies = {portfolio.currency_of(s, info[s]) for s in symbols} - {base, None}
        fx = {}
        for currency in currencies:
            quote = data.get_history(f"{currency.upper()}{base}=X", "5d")
            if not quote.empty:
                # "GBp" is London pence: one hundredth of a pound.
                fx[currency] = float(quote["Close"].iloc[-1]) / (100 if currency == "GBp" else 1)
    valued, excluded = portfolio.value(holdings, prices, info, fx, base)
    if excluded:
        st.warning("Excluded from totals (not estimated): " + "; ".join(excluded))
    if valued.empty:
        return

    value, cost = valued["Value"].sum(), valued["Cost"].sum()
    mix = portfolio.concentration(valued["Weight %"])
    ui.metrics([
        (f"Value ({base})", ui.money(value, base)), (f"Cost ({base})", ui.money(cost, base)),
        ("Unrealised P&L", ui.money(value - cost, base), f"{(value / cost - 1) * 100:+.2f}%" if cost else None),
        ("Effective holdings", ui.number(mix["effective_holdings"], 1), None, "1 / sum of squared weights"),
    ])
    st.caption("Cost is converted at today's exchange rate, so P&L excludes currency gains or losses since purchase.")
    st.dataframe(valued.round(2), hide_index=True, width="stretch")
    ui.data_status(list(prices.values()))
    a, b, c = st.columns(3)
    with a:
        _pie(valued, "Symbol")
    with b:
        _pie(valued, "Sector")
    with c:
        _pie(valued, "Currency")
    if mix["largest"] > 25:
        st.warning(f"Concentration: the largest holding is {mix['largest']:.0f}% of the portfolio.")
    sectors = valued.groupby("Sector")["Weight %"].sum()
    if len(valued) > 1 and sectors.max() > 40:
        st.warning(f"Concentration: {sectors.idxmax()} is {sectors.max():.0f}% of the portfolio.")

    st.subheader("Performance and risk")
    history = portfolio.current_weight_series(valued, prices)
    if len(history) <= risk.MIN_RETURNS:
        st.info("Not enough common price history for risk statistics.")
        return
    bench_name, bench_symbol = benchmark_for(valued.sort_values("Value")["Symbol"].iloc[-1])
    bench = data.get_history(bench_symbol, "1y")
    series = {"Portfolio": history}
    equal = valued.assign(**{"Weight %": 100 / len(valued)})
    if len(valued) > 1:
        series["Equal weight"] = portfolio.current_weight_series(equal, prices)
    if not bench.empty:
        series[bench_name] = bench["Close"]
    ui.line_chart(ui.rebased(series), "Indexed (start = 100)")
    st.caption("Hypothetical: today's weights applied to the past year, in local-currency returns. Not your actual track record.")
    rows = []
    for name, values in series.items():
        stats = risk.performance(values)
        if stats:
            rows.append({"Name": name, "Return %": stats["total_return"], "Volatility %": stats["volatility"],
                         "Sharpe": stats["sharpe"], "Sortino": stats["sortino"], "Max DD %": stats["max_drawdown"],
                         "VaR 95% (1d)": stats["var_95"]})
    st.dataframe(pd.DataFrame(rows).round(2), hide_index=True, width="stretch")
    beta = None if bench.empty else risk.beta_stats(history, bench["Close"])
    if beta:
        ui.metrics([(f"Beta vs {bench_name}", ui.number(beta["beta"])),
                    ("Correlation", ui.number(beta["correlation"]))])
    if len(valued) > 1:
        returns = risk.aligned_returns({s: prices[s]["Close"] for s in valued["Symbol"]})
        if len(returns) >= risk.MIN_RETURNS:
            fig = px.imshow(returns.corr().round(2), text_auto=True, zmin=-1, zmax=1, color_continuous_scale="RdBu_r")
            fig.update_layout(height=380, margin=dict(l=8, r=8, t=30, b=8), title="Correlation between holdings")
            ui.plot(fig)
