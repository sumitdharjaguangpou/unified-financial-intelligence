"""Dashboard extras: market open/closed badges and sector performance bars."""
from __future__ import annotations

import html
from datetime import datetime, time
from zoneinfo import ZoneInfo

import pandas as pd

# name: (index used to confirm trading, time zone, opens, closes)
MARKETS = {
    "India (NSE)": ("^NSEI", "Asia/Kolkata", time(9, 15), time(15, 30)),
    "US (NYSE)": ("^GSPC", "America/New_York", time(9, 30), time(16, 0)),
}




CSS = """<style>
.t-badges { display:flex; flex-wrap:wrap; gap:.5rem; margin-bottom:.7rem; }
.t-badge { display:flex; gap:.45rem; align-items:center; border:1px solid rgba(125,160,255,.25); background:rgba(17,27,49,.72); border-radius:99px; padding:.3rem .8rem; font-size:.78rem; color:#cbd5e1; }
.t-dot { width:8px; height:8px; border-radius:50%; background:#94a3b8; }
.t-open .t-dot { background:#34d399; box-shadow:0 0 8px #34d399; }
.t-check .t-dot { background:#fbbf24; }
.t-panel { border:1px solid rgba(125,160,255,.18); background:rgba(17,27,49,.72); border-radius:14px; padding:.7rem .9rem; margin-bottom:.4rem; }
.t-row { display:grid; grid-template-columns:110px minmax(0,1fr) 64px; gap:.6rem; align-items:center; padding:.22rem 0; font-size:.82rem; color:#e2e8f0; }
.t-track { position:relative; height:12px; background:#131c33; border-radius:99px; }
.t-track::after { content:""; position:absolute; left:50%; top:-2px; bottom:-2px; width:1px; background:#64748b; }
.t-bar { position:absolute; top:0; bottom:0; }
.t-up { left:50%; background:#34d399; border-radius:0 99px 99px 0; }
.t-down { right:50%; background:#fb7185; border-radius:99px 0 0 99px; }
.t-val { text-align:right; font-weight:700; font-variant-numeric:tabular-nums; }

/* Compact dashboard: keep this block last */
[data-testid="stMainBlockContainer"] { padding-top:2.2rem; }
[data-testid="stImage"] img { max-height:44px; width:auto !important; object-fit:contain; }
.d-hero { display:flex; flex-wrap:wrap; align-items:baseline; justify-content:space-between; gap:.3rem 1rem; padding:.5rem .9rem; border-radius:12px; margin-bottom:.45rem; }
.d-hero h1 { font-size:1.1rem !important; }
.d-hero p { margin:0; font-size:.72rem; }
h3 { font-size:.95rem !important; padding:.2rem 0 !important; }
.d-grid { grid-template-columns:repeat(auto-fill,minmax(122px,1fr)); gap:.4rem; }
.d-card { padding:.35rem .55rem; border-radius:10px; }
.d-name { font-size:.6rem; }
.d-value { font-size:.92rem; }
.d-chg { font-size:.7rem; }
.d-card svg { height:16px; margin-top:.1rem; }
.d-panels { gap:.5rem; }
.d-panel { padding:.5rem .65rem; border-radius:10px; }
.d-title { font-size:.8rem; margin-bottom:.2rem; }
.d-row { padding:.16rem .35rem; font-size:.75rem; }
.d-breadth { height:6px; }
.d-legend { font-size:.68rem; margin-bottom:.4rem; }
.t-badge { padding:.18rem .6rem; font-size:.7rem; }
.t-panel { padding:.45rem .65rem; }
.t-row { padding:.08rem 0; font-size:.73rem; }
.t-track { height:8px; }
</style>"""


def market_status(now: datetime, zone: str, opens: time, closes: time,
                  frame: pd.DataFrame | None) -> tuple[str, str]:
    """Return (kind, text). Holidays are inferred from the absence of today's price."""
    local = now.astimezone(ZoneInfo(zone))
    if local.weekday() >= 5:
        return "closed", "Closed (weekend)"
    if not opens <= local.time() < closes:
        return "closed", "Closed"
    if frame is None or frame.empty or frame.index[-1].date() != local.date():
        return "check", "No price for today (holiday or delayed data)"
    return "open", "Open"


def badges(now: datetime, frames: dict[str, pd.DataFrame]) -> str:
    parts = []
    for name, (symbol, zone, opens, closes) in MARKETS.items():
        kind, text = market_status(now, zone, opens, closes, frames.get(symbol))
        parts.append(f'<div class="t-badge t-{kind}"><span class="t-dot"></span>'
                     f'<b>{html.escape(name)}</b>{html.escape(text)}</div>')
    return '<div class="t-badges">' + "".join(parts) + "</div>"


def sector_changes(sectors: dict[str, str], frames: dict[str, pd.DataFrame]):
    """Day change per sector, best first, using only sectors priced on the latest date.

    Returns (rows, latest date or None, names left out).
    """
    usable = {}
    for name, symbol in sectors.items():
        frame = frames.get(symbol)
        if frame is not None and len(frame.dropna(subset=["Close"])) >= 2:
            usable[name] = frame.dropna(subset=["Close"])["Close"]
    if not usable:
        return [], None, list(sectors)
    latest = max(close.index[-1].date() for close in usable.values())
    rows = [(name, float(close.iloc[-1] / close.iloc[-2] - 1) * 100)
            for name, close in usable.items() if close.index[-1].date() == latest]
    shown = {name for name, _ in rows}
    return sorted(rows, key=lambda r: r[1], reverse=True), latest, [n for n in sectors if n not in shown]


def sector_bars(rows: list[tuple[str, float]]) -> str:
    scale = max((abs(change) for _, change in rows), default=1) or 1
    out = []
    for name, change in rows:
        side, colour = ("t-up", "#34d399") if change >= 0 else ("t-down", "#fb7185")
        out.append(f'<div class="t-row"><span>{html.escape(name)}</span><div class="t-track">'
                   f'<span class="t-bar {side}" style="width:{abs(change) / scale * 50:.1f}%"></span></div>'
                   f'<span class="t-val" style="color:{colour}">{change:+.2f}%</span></div>')
    return '<div class="t-panel">' + "".join(out) + "</div>"