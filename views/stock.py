import json
from ui import logo

import pandas as pd
import streamlit as st

from core import ai, data, news, research, risk
from core.config import RISK_FREE_RATE, benchmark_for
from core.indicators import add_indicators
from ui import components as ui
from ui import state

PERIODS = {"6 months": 126, "1 year": 252, "2 years": 504, "5 years": 1260}


def _pick() -> None:
    state.set_symbol(st.session_state["stock_pick"])


def _fmt_fundamental(name: str, value, info: dict) -> str:
    if name == "Market cap":
        return ui.money(value, info.get("currency"))
    if name in ("Revenue", "Net income"):
        # Some Indian companies (Infosys, for one) report results in US dollars.
        return ui.money(value, info.get("financialCurrency") or info.get("currency"))
    return ui.number(value)


def _overview(info, view, tech, symbol):
    ui.price_chart(view, symbol, tech["levels"])
    moves = tech["returns"]
    ui.metrics([(f"{k} return", ui.number(v, 2, "%", signed=True)) for k, v in moves.items()], per_row=5)
    if info.get("longBusinessSummary"):
        with st.expander("Business description"):
            st.write(info["longBusinessSummary"])
            st.write(f"**Industry:** {info.get('industry') or 'N/A'} · **Website:** {info.get('website') or 'N/A'}")


def _technicals(tech):
    ui.metrics([
        ("Trend (EMA 20/50)", tech["trend"]), ("Trend strength", tech["trend_strength"], None, f"ADX {ui.number(tech['adx'])}"),
        ("RSI (14)", ui.number(tech["rsi"], 1)),
        ("MACD vs signal", "Above" if tech["macd"] > tech["macd_signal"] else "Below"),
        ("Volatility 20D (ann.)", ui.number(tech["volatility_20d"], 1, "%")),
        ("Volatility 60D (ann.)", ui.number(tech["volatility_60d"], 1, "%")),
        ("ATR % of price", ui.number(tech["atr_percent"], 2, "%")),
        ("Relative volume", ui.number(tech["relative_volume"], 2, "x")),
    ])
    left, right = st.columns(2)
    with left:
        st.markdown("#### Multi-timeframe")
        st.dataframe(tech["timeframes"], hide_index=True, width="stretch")
        st.caption("Current week and month are still forming.")
    with right:
        st.markdown("#### Support and resistance")
        rows = [{"Type": kind.title(), "Level": x["level"], "Swing points": x["touches"]}
                for kind in ("resistance", "support") for x in tech["levels"][kind]]
        if rows:
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        else:
            st.info("Not enough swing points to identify levels.")
        st.caption("Clusters of past swing highs and lows within one ATR. Not predictions.")
    signal = tech["signal"]
    if signal:
        st.markdown("#### TORO AI composite reading")
        st.metric("Score (50 = neutral)", f"{signal['score']:.0f}/100", signal["reading"], delta_color="off")
        st.markdown("\n".join(f"- {r}" for r in signal["reasons"]))
        st.caption("A rule-based description of current conditions, not a probability of profit or a recommendation.")


def _risk(view, perf, beta, strength, bench_name, currency):
    if not perf:
        st.warning("At least 60 daily returns are needed for risk statistics. Choose a longer history.")
        return
    close = view["Close"]
    ui.metrics([
        ("CAGR", ui.number(perf["cagr"], 2, "%", signed=True)),
        ("Volatility (ann.)", ui.number(perf["volatility"], 1, "%")),
        ("Sharpe", ui.number(perf["sharpe"]), None, f"Risk-free rate {RISK_FREE_RATE:.0%}"),
        ("Sortino", ui.number(perf["sortino"]), None, "Penalises downside deviation only"),
        ("Max drawdown", ui.number(perf["max_drawdown"], 1, "%")),
        ("Current drawdown", ui.number(perf["current_drawdown"], 1, "%")),
        ("1-day VaR 95%", ui.number(perf["var_95"], 2, "%"), None, "Historical: 5% of days lost more than this"),
        ("1-day CVaR 95%", ui.number(perf["cvar_95"], 2, "%")),
        (f"Beta vs {bench_name}", ui.number(beta and beta["beta"])),
        ("Alpha (ann.)", ui.number(beta and beta["alpha"], 2, "%", signed=True)),
        ("Correlation", ui.number(beta and beta["correlation"])),
        ("Calmar", ui.number(perf["calmar"])),
    ])
    st.markdown(f"#### Relative strength vs {bench_name} (percentage points)")
    ui.metrics([(k, ui.number(v, 2, signed=True)) for k, v in strength.items()])
    st.markdown("#### Drawdown")
    ui.line_chart({"Drawdown %": risk.drawdown(close) * 100}, "%", 260)
    with st.expander("Statistical descriptors and scenarios"):
        returns = risk.returns_of(close)
        ui.metrics([
            ("Hurst exponent", ui.number(risk.hurst(close)), None, ">0.5 persistent, <0.5 mean-reverting; noisy"),
            ("Return entropy", ui.number(risk.entropy(returns), 0, "/100")),
            ("Z-score (50D)", ui.number(risk.z_score(close))),
            ("Omega", ui.number(perf["omega"])),
        ])
        horizon = st.select_slider("Scenario horizon (trading days)", [5, 10, 20, 30, 60], value=20)
        scenario = risk.bootstrap(close, horizon)
        if scenario:
            ui.metrics([(f"5th percentile ({currency})", ui.number(scenario["p5"])),
                        ("Median", ui.number(scenario["median"])),
                        ("95th percentile", ui.number(scenario["p95"]))], per_row=3)
            st.caption(f"{scenario['simulations']:,} resamples of past daily returns. A range of historical "
                       "scenarios, not a forecast or price target.")


def _fundamentals(symbol, info):
    if not info:
        st.warning("Company fundamentals are unavailable for this ticker.")
        return
    ui.metrics([(k, _fmt_fundamental(k, v, info)) for k, v in research.fundamentals(info).items()])
    st.caption("Provider-reported snapshot from Yahoo Finance; reporting dates vary.")
    statements = data.get_statements(symbol)
    if not statements:
        st.info("Annual statements are unavailable.")
        return
    reported = info.get("financialCurrency") or info.get("currency")
    scale, unit = (1e7, "₹ crore") if reported == "INR" else (1e6, f"{reported or 'reporting currency'} million")
    income = statements.get("Income statement")
    if income is not None:
        rows = [r for r in ("Total Revenue", "Net Income") if r in income.index]
        if rows:
            trend = income.loc[rows].T.sort_index()
            trend.index = [str(getattr(c, "year", c)) for c in trend.index]
            st.markdown("#### Revenue and net income")
            st.bar_chart(trend.apply(pd.to_numeric, errors="coerce") / scale, stack=False, height=260, y_label=unit)
    name = st.radio("Statement", list(statements), horizontal=True)
    table = statements[name].copy()
    table.columns = [str(getattr(c, "date", lambda c=c: c)()) for c in table.columns]
    table = table.apply(pd.to_numeric, errors="coerce").astype(float)
    # Per-share figures, share counts and tax rates are not amounts of money.
    amounts = ~table.index.astype(str).str.contains("EPS|Shares|Share Issued|Tax Rate")
    table.loc[amounts] = table.loc[amounts] / scale
    indian = reported == "INR"
    st.dataframe(table.style.format(lambda v: "N/A" if pd.isna(v) else
                                    (ui._indian(v, 2) if indian else f"{v:,.2f}")), width="stretch")
    st.caption(f"Annual. Amounts in {unit}; per-share figures, share counts and tax rates are unscaled.")


def _report(symbol, info, tech, perf, beta, headlines):
    st.caption("The model receives only the figures on this page plus recent headlines. Verify before relying on it.")
    focus = st.selectbox("Report", [
        "Structured research report", "Explain the financial statements",
        "Explain the technical indicators", "Key investment risks", "Summarise the news",
    ])
    if st.button("Generate", type="primary"):
        facts = research.facts_for_ai(symbol, info, tech, perf, beta, headlines, data.get_statements(symbol))
        headings = ("Use headings: Summary; Business and fundamentals; Technical picture; Risk; "
                    "News; Data gaps; Balanced conclusion." if focus.startswith("Structured") else
                    "Explain in plain language for a non-specialist.")
        try:
            with st.spinner("Writing..."):
                text = ai.chat(f"Task: {focus}. {headings}\n\nDATA:\n{json.dumps(facts, default=str)}")
            st.session_state["stock_report"] = (symbol, focus, text)
        except ai.AIError as exc:
            st.error(str(exc))
    saved = st.session_state.get("stock_report")
    if saved and saved[:2] == (symbol, focus):
        st.markdown(saved[2].replace("$", "\\$"))
        st.download_button("Download report", saved[2], f"{symbol}_report.md", "text/markdown")


def render() -> None:
    st.title("Stock Research")
    with st.form("stock_form", border=False):
        left, middle, right = st.columns([3, 1, 1], vertical_alignment="bottom")
        st.session_state.setdefault("stock_pick", state.symbol())
        left.text_input("Ticker or company name", key="stock_pick")
        period = middle.selectbox("History", list(PERIODS), index=1)
        right.form_submit_button("Load", type="primary", on_click=_pick, width="stretch")

    symbol = state.symbol()
    with st.spinner(f"Loading {symbol}..."):
        history = data.get_history(symbol, "10y")
    if history.empty:
        st.error(f"No price history for {symbol}. Indian tickers need .NS (NSE) or .BO (BSE).")
        return
    info = data.get_info(symbol)
    # Indicators use the full history (warm-up); charts and risk use the chosen window.
    enriched = add_indicators(history)
    view = enriched.tail(PERIODS[period])
    tech = research.technicals(enriched)
    bench_name, bench_symbol = benchmark_for(symbol)
    bench = data.get_history(bench_symbol, "10y")
    perf = risk.performance(view["Close"])
    beta = strength = None
    if not bench.empty:
        beta = risk.beta_stats(view["Close"], bench["Close"])
        strength = risk.relative_strength(history["Close"], bench["Close"])
    strength = strength or dict.fromkeys(("1M", "3M", "6M", "1Y"))
    currency = info.get("currency") or ""

    left, right = st.columns([4, 1], vertical_alignment="center")
    domain = logo.domain_for(symbol, info)
    if domain:
        left.image(f"https://www.google.com/s2/favicons?domain={domain}&sz=128", width=48)
    else:
        left.caption("No logo: Yahoo did not provide a website for this company.")
    left.subheader(info.get("longName") or symbol)
    left.caption(f"{symbol} · {info.get('sector') or 'Sector unavailable'} · {currency}")
    if symbol in st.session_state["watchlist"]:
        right.caption("★ In watchlist")
    else:
        right.button("☆ Add to watchlist", on_click=state.add_to_watchlist, args=(symbol,))
    snap = data.snapshot(history)
    ui.metrics([
        ("Last close", ui.number(snap["price"]), None if snap["change"] is None else f"{snap['change']:+.2f}%"),
        ("Market cap", ui.money(info.get("marketCap"), info.get("currency"))),
        ("P/E", ui.number(info.get("trailingPE"))),
        ("52-week range", f"{history['Low'].tail(252).min():,.0f} - {history['High'].tail(252).max():,.0f}"),
    ])
    ui.data_status(history)

    sections = ["Chart", "Technicals", "Risk & performance", "Fundamentals", "News", "AI report"]
    section = st.radio("Section", sections, horizontal=True, label_visibility="collapsed")
    if section == "Chart":
        _overview(info, view, tech, symbol)
    elif section == "Technicals":
        _technicals(tech)
    elif section == "Risk & performance":
        _risk(view, perf, beta, strength, bench_name, currency)
    elif section == "Fundamentals":
        _fundamentals(symbol, info)
    else:
        headlines = news.company_news(info.get("longName") or symbol.split(".")[0])
        if section == "News":
            ui.news_list(headlines)
        else:
            _report(symbol, info, tech, perf, beta, headlines)
