"""Formatting, charts, news lists and data-status captions."""
from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from core.config import DISPLAY_TIMEZONE

UP, DOWN, ACCENT = "#34d399", "#fb7185", "#4f8cff"
PALETTE = ["#4f8cff", "#fbbf24", "#34d399", "#a78bfa", "#fb7185", "#22d3ee", "#f472b6", "#94a3b8"]


def render_logo():
    """Futuristic UFI logo - appears on every page"""
    st.markdown("""
    <style>
    .ufi-top-logo {
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 1.5rem;
        padding-bottom: 0.9rem;
        border-bottom: 1px solid rgba(148, 163, 184, 0.22);
    }
    .ufi-top-logo .text {
        font-weight: 750;
        font-size: 1.35rem;
        letter-spacing: -0.03em;
        color: #e2e8f0;
        line-height: 1.1;
    }
    .ufi-top-logo .sub {
        font-size: 0.72rem;
        color: #94a3b8;
        letter-spacing: 0.04em;
        margin-top: 2px;
    }
    </style>

    <div class="ufi-top-logo">
      <svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="48" height="48" rx="12" fill="#0B1B33"/>
        <circle cx="24" cy="24" r="18" stroke="#00F0FF" stroke-width="1.5" opacity="0.8"/>
        <circle cx="24" cy="24" r="14" stroke="#00F0FF" stroke-width="1" stroke-dasharray="4 3" opacity="0.55"/>
        <path d="M16 14 V28 C16 32 19 34 24 34 C29 34 32 32 32 28 V14" 
              stroke="#00F0FF" stroke-width="2.8" stroke-linecap="round" fill="none"/>
        <circle cx="16" cy="14" r="2.2" fill="#00F0FF"/>
        <circle cx="32" cy="14" r="2.2" fill="#00F0FF"/>
        <circle cx="24" cy="34" r="2.5" fill="#00F0FF"/>
        <path d="M12 24 H8 M40 24 H36" stroke="#00F0FF" stroke-width="1.5" opacity="0.6"/>
        <path d="M24 8 V4 M24 44 V40" stroke="#00F0FF" stroke-width="1.5" opacity="0.6"/>
      </svg>
      <div>
        <div class="text">UFI</div>
        <div class="sub">Unified Financial Intelligence</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

def number(value, digits: int = 2, suffix: str = "", signed: bool = False) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:{'+' if signed else ''},.{digits}f}{suffix}"


def money(value) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    for limit, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(value) >= limit:
            return f"{value / limit:,.2f}{suffix}"
    return f"{value:,.0f}"


def metrics(items: list[tuple], per_row: int = 4) -> None:
    """Rows of compact metric cards. Each item is (label, value[, delta[, help]])."""
    for start in range(0, len(items), per_row):
        columns = st.columns(per_row)
        for column, item in zip(columns, items[start:start + per_row], strict=False):
            label, value, delta, note = (*item, None, None)[:4]
            column.metric(label, value, delta, help=note)


def quote_grid(names: dict[str, str], frames: dict[str, pd.DataFrame], per_row: int = 5) -> None:
    """Metric cards for {display name: ticker}; missing tickers say so."""
    items = []
    for name, symbol in names.items():
        frame = frames.get(symbol)
        if frame is None or frame.empty:
            items.append((name, "Unavailable"))
            continue
        close = frame["Close"]
        change = (close.iloc[-1] / close.iloc[-2] - 1) * 100 if len(close) > 1 else None
        items.append((name, number(close.iloc[-1]),
                      None if change is None else f"{change:+.2f}%",
                      f"Last daily bar: {close.index[-1]:%d %b %Y}"))
    metrics(items, per_row)


def data_status(frames, source: str = "Yahoo Finance") -> None:
    """State where the numbers came from and how old they are."""
    if isinstance(frames, pd.DataFrame):
        frames = [frames]
    frames = [f for f in frames if f is not None and not f.empty]
    if not frames:
        st.caption(f"⚠️ Unavailable: {source} returned no data.")
        return
    bar = max(f.index[-1] for f in frames)
    stamps = [f.attrs.get("fetched_at") for f in frames if f.attrs.get("fetched_at")]
    fetched = ""
    if stamps:
        local = datetime.fromisoformat(min(stamps)).astimezone(ZoneInfo(DISPLAY_TIMEZONE))
        fetched = f" · fetched {local:%H:%M %Z}, cached up to 5 min"
    st.caption(f"Delayed daily data from {source} · latest bar {bar:%d %b %Y}{fetched}")


def _layout(fig: go.Figure, height: int, **extra) -> go.Figure:
    fig.update_layout(template="plotly_dark", height=height, margin=dict(l=8, r=8, t=28, b=8),
                      legend=dict(orientation="h", y=1.08), hovermode="x unified", **extra)
    return fig


def plot(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False})


def price_chart(data: pd.DataFrame, symbol: str, levels: dict | None = None) -> None:
    """Candles + EMAs, volume and RSI from an indicator-enriched frame."""
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.66, 0.16, 0.18])
    fig.add_trace(go.Candlestick(x=data.index, open=data["Open"], high=data["High"], low=data["Low"],
                                 close=data["Close"], name=symbol, increasing_line_color=UP,
                                 decreasing_line_color=DOWN), 1, 1)
    for column, color in zip(("EMA_20", "EMA_50", "EMA_200"), PALETTE, strict=False):
        if column in data and data[column].notna().any():
            fig.add_trace(go.Scatter(x=data.index, y=data[column], name=column.replace("_", " "),
                                     line=dict(width=1.2, color=color)), 1, 1)
    for kind, color in (("support", UP), ("resistance", DOWN)):
        for item in (levels or {}).get(kind, []):
            fig.add_hline(y=item["level"], line_dash="dot", line_color=color, line_width=1, row=1, col=1)
    fig.add_trace(go.Bar(x=data.index, y=data["Volume"], name="Volume", marker_color="#94a3b8",
                         showlegend=False), 2, 1)
    fig.add_trace(go.Scatter(x=data.index, y=data["RSI"], name="RSI", line=dict(color=ACCENT, width=1.2),
                             showlegend=False), 3, 1)
    for level in (30, 70):
        fig.add_hline(y=level, line_color="#475569", line_width=1, row=3, col=1)
    fig.update_yaxes(title_text="Vol", row=2, col=1)
    fig.update_yaxes(title_text="RSI", range=[0, 100], row=3, col=1)
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    plot(_layout(fig, 600, xaxis_rangeslider_visible=False))


def line_chart(series: dict[str, pd.Series], y_title: str, height: int = 380) -> None:
    fig = go.Figure()
    for i, (name, values) in enumerate(series.items()):
        fig.add_trace(go.Scatter(x=values.index, y=values, name=name,
                                 line=dict(width=1.6, color=PALETTE[i % len(PALETTE)])))
    plot(_layout(fig, height, yaxis_title=y_title))


def rebased(prices: dict[str, pd.Series]) -> dict[str, pd.Series]:
    """Index every series to 100 on their first common date."""
    table = pd.DataFrame(prices).dropna()
    if table.empty:
        return {}
    return {c: table[c] / table[c].iloc[0] * 100 for c in table.columns}


def change_bar(table: pd.DataFrame, label: str, value: str) -> None:
    ordered = table.sort_values(value)
    fig = go.Figure(go.Bar(
        x=ordered[value], y=ordered[label], orientation="h",
        marker_color=[UP if v >= 0 else DOWN for v in ordered[value]],
        text=[f"{v:+.2f}%" for v in ordered[value]], textposition="auto",
    ))
    plot(_layout(fig, max(260, 28 * len(ordered)), xaxis_title=value))


def news_list(articles: list[dict], limit: int = 25) -> None:
    if not articles:
        st.info("No headlines are available right now.")
        return
    cards = []
    for a in articles[:limit]:
        title = html.escape(a.get("title", "Untitled"))
        link = html.escape(a.get("link", ""), quote=True)
        head = (f'<a href="{link}" target="_blank" rel="noopener noreferrer">{title}</a>'
                if link else f'<span class="headline">{title}</span>')
        meta = " · ".join(html.escape(x) for x in (a.get("source", ""), a.get("published", "")) if x)
        cards.append(f'<div class="news-card">{head}<div class="nc-meta">{meta}</div></div>')
    st.markdown("".join(cards), unsafe_allow_html=True)
