"""3D market galaxy: stocks that move together sit close to each other."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data
from core.config import NIFTY_50

MIN_DAYS = 60


def build_map(frames: dict[str, pd.DataFrame]) -> dict | None:
    """Place stocks in 3D from the correlation of their daily returns."""
    closes = pd.DataFrame({s: f["Close"] for s, f in frames.items() if f is not None and not f.empty})
    if closes.empty:
        return None
    closes = closes.sort_index()
    latest = closes.index[-1]
    closes = closes.loc[:, closes.notna().mean() >= 0.9]
    closes = closes.loc[:, closes.loc[latest].notna()]
    returns = closes.pct_change(fill_method=None).dropna()
    returns = returns.loc[:, returns.std() > 0]
    if returns.shape[0] < MIN_DAYS or returns.shape[1] < 5:
        return None
    symbols = list(returns.columns)
    corr = returns.corr().to_numpy()
    # Classical multidimensional scaling of the correlation distance.
    squared = 2 * (1 - corr)
    n = len(symbols)
    centre = np.eye(n) - np.ones((n, n)) / n
    values, vectors = np.linalg.eigh(-0.5 * centre @ squared @ centre)
    order = np.argsort(values)[::-1]
    values, vectors = np.clip(values[order], 0, None), vectors[:, order]
    today_change = returns.loc[latest] if latest in returns.index else None
    if today_change is None:
        return None
    return {
        "symbols": symbols,
        "points": vectors[:, :3] * np.sqrt(values[:3]),
        "corr": pd.DataFrame(corr, index=symbols, columns=symbols),
        "change": today_change * 100,
        "kept": float(values[:3].sum() / values.sum()) if values.sum() else 0.0,
        "date": latest,
        "days": len(returns),
    }


def links(corr: pd.DataFrame, minimum: float = 0.5) -> list[tuple[str, str]]:
    """Join each stock to the one it moves with most, if the link is strong enough."""
    pairs = set()
    for symbol in corr.columns:
        others = corr[symbol].drop(symbol)
        if others.max() >= minimum:
            pairs.add(tuple(sorted((symbol, others.idxmax()))))
    return sorted(pairs)


def figure(result: dict, chosen: str | None = None) -> go.Figure:
    symbols, points = result["symbols"], result["points"]
    names = [s.removesuffix(".NS") for s in symbols]
    where = {s: points[i] for i, s in enumerate(symbols)}
    line = {axis: [] for axis in "xyz"}
    for a, b in links(result["corr"]):
        for i, axis in enumerate("xyz"):
            line[axis] += [where[a][i], where[b][i], None]
    change = result["change"][symbols]
    limit = max(float(change.abs().quantile(0.9)), 0.5)
    x, y, z = points[:, 0], points[:, 1], points[:, 2]
    fig = go.Figure()
    fig.add_trace(go.Scatter3d(**line, mode="lines", hoverinfo="skip",
                               line=dict(color="rgba(79,140,255,.35)", width=2)))
    fig.add_trace(go.Scatter3d(x=x, y=y, z=z, mode="markers", hoverinfo="skip",
                               marker=dict(size=16, color=list(change), cmin=-limit, cmax=limit, opacity=.18,
                                           colorscale=[[0, "#fb7185"], [.5, "#64748b"], [1, "#34d399"]])))
    fig.add_trace(go.Scatter3d(
        x=x, y=y, z=z, mode="markers+text", text=names, textposition="top center",
        textfont=dict(size=9, color="#cbd5e1"),
        customdata=list(change), hovertemplate="<b>%{text}</b><br>%{customdata:+.2f}%<extra></extra>",
        marker=dict(size=[12 if s == chosen else 6 for s in symbols], color=list(change),
                    cmin=-limit, cmax=limit, colorscale=[[0, "#fb7185"], [.5, "#94a3b8"], [1, "#34d399"]],
                    colorbar=dict(title=dict(text="Day %"), thickness=10, len=.6))))
    hidden = dict(visible=False, showbackground=False)
    fig.update_layout(height=600, showlegend=False, margin=dict(l=0, r=0, t=0, b=0),
                      paper_bgcolor="#070b16", font=dict(color="#cbd5e1"), uirevision="galaxy",
                      scene=dict(xaxis=hidden, yaxis=hidden, zaxis=hidden, bgcolor="#070b16"))
    return fig


def section() -> None:
    st.subheader("Market galaxy")
    if not st.toggle("Show the 3D map of NIFTY 50", key="galaxy_on"):
        st.caption("Stocks that move together sit close to each other. Off by default to keep the page fast.")
        return
    with st.spinner("Mapping the market..."):
        result = build_map(data.get_many(NIFTY_50, "6mo"))
    if result is None:
        st.warning("Not enough price data to draw the map right now.")
        return
    chosen = st.selectbox("Highlight a stock", result["symbols"], index=None, key="galaxy_stock",
                          format_func=lambda s: s.removesuffix(".NS"), placeholder="Choose a stock")
    st.plotly_chart(figure(result, chosen), width="stretch", theme=None, config={"displaylogo": False})
    if chosen:
        close = result["corr"][chosen].drop(chosen).nlargest(5)
        st.markdown("**Moves most like it:** " + " · ".join(
            f"{s.removesuffix('.NS')} ({value:.2f})" for s, value in close.items()))
        st.caption("Correlation of daily returns: 1.00 means they moved exactly in step.")
    st.caption(f"Drag to rotate, pinch or scroll to zoom. {result['days']} days of returns to "
               f"{result['date']:%d %b %Y}; colour is that day's change. A 3D map is approximate "
               f"(it keeps about {result['kept']:.0%} of the differences between stocks) and is not a forecast.")
