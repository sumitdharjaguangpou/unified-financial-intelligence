"""HTML for the dashboard. Pure functions: every dynamic value is escaped."""
from __future__ import annotations

import html

import pandas as pd

CSS = """<style>
.d-hero { background:linear-gradient(120deg,rgba(34,211,238,.20),rgba(79,140,255,.16) 45%,rgba(167,139,250,.22)); border:1px solid rgba(125,160,255,.35); box-shadow:0 0 40px rgba(79,140,255,.14); color:#fff; border-radius:18px; padding:1.2rem 1.4rem; margin-bottom:.7rem; }
.d-hero h1::after { display:none; }
.d-hero h1 { color:#fff !important; margin:0; padding:0 !important; font-size:1.5rem !important; }
.d-hero p { margin:.2rem 0 0; font-size:.82rem; color:#dbeafe; }
.d-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(165px,1fr)); gap:.6rem; margin-bottom:.5rem; }
.d-card { background:rgba(17,27,49,.72); border:1px solid rgba(125,160,255,.18); border-top:2px solid #64748b; border-radius:14px; padding:.65rem .8rem; transition:transform .15s, box-shadow .15s; min-width:0; }
.d-card:hover { transform:translateY(-2px); box-shadow:0 8px 26px rgba(34,211,238,.14); }
.d-card.up { border-top-color:#34d399; } .d-card.down { border-top-color:#fb7185; }
.d-name { font-size:.7rem; font-weight:700; letter-spacing:.05em; text-transform:uppercase; color:#94a3b8; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.d-value { font-size:1.2rem; font-weight:750; color:#f1f5ff; font-variant-numeric:tabular-nums; }
.d-chg { font-size:.8rem; font-weight:700; }
.up .d-chg, .d-pos { color:#34d399; } .down .d-chg, .d-neg { color:#fb7185; }
.d-card svg { display:block; width:100%; height:28px; margin-top:.25rem; }
.d-panels { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:.75rem; }
.d-panel { background:rgba(17,27,49,.72); border:1px solid rgba(125,160,255,.18); border-radius:14px; padding:.75rem .9rem; }
.d-title { color:#f1f5ff; font-weight:750; font-size:.92rem; margin-bottom:.35rem; }
.d-row { display:grid; grid-template-columns:minmax(0,1fr) auto 68px; gap:.6rem; align-items:center; padding:.34rem .4rem; border-radius:7px; position:relative; z-index:0; font-size:.84rem; color:#e2e8f0; font-variant-numeric:tabular-nums; }
.d-row i { position:absolute; left:0; top:2px; bottom:2px; border-radius:7px; z-index:-1; }
.d-row.up i { background:rgba(52,211,153,.17); } .d-row.down i { background:rgba(251,113,133,.17); }
.d-row b { white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.d-row span { text-align:right; } .d-row .d-chg { text-align:right; }
.d-breadth { display:flex; height:10px; border-radius:99px; overflow:hidden; background:#1e293b; margin:.2rem 0 .3rem; }
.d-legend { display:flex; justify-content:space-between; font-size:.76rem; font-weight:600; margin-bottom:.6rem; color:#cbd5e1; }
.d-empty { font-size:.82rem; color:#94a3b8; padding:.4rem; }
</style>"""


def hero(title: str, subtitle: str) -> str:
    return f'<div class="d-hero"><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>'


def sparkline(close: pd.Series, colour: str) -> str:
    values = [float(v) for v in close.dropna()]
    if len(values) < 2:
        return ""
    low, span = min(values), (max(values) - min(values)) or 1.0
    step = 100 / (len(values) - 1)
    points = " ".join(f"{i * step:.1f},{26 - (v - low) / span * 24:.1f}" for i, v in enumerate(values))
    return (f'<svg viewBox="0 0 100 28" preserveAspectRatio="none"><polyline points="{points}" fill="none" '
            f'stroke="{colour}" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg>')


def index_cards(names: dict[str, str], frames: dict[str, pd.DataFrame]) -> str:
    cards = []
    for name, symbol in names.items():
        frame = frames.get(symbol)
        label = f'<div class="d-name">{html.escape(name)}</div>'
        if frame is None or len(frame) < 2:
            cards.append(f'<div class="d-card">{label}<div class="d-value">N/A</div>'
                         '<div class="d-empty">Unavailable</div></div>')
            continue
        close = frame["Close"]
        change = (close.iloc[-1] / close.iloc[-2] - 1) * 100
        kind, colour, arrow = (("up", "#34d399", "▲") if change > 0 else
                               ("down", "#fb7185", "▼") if change < 0 else ("", "#94a3b8", "•"))
        cards.append(f'<div class="d-card {kind}">{label}<div class="d-value">{close.iloc[-1]:,.2f}</div>'
                     f'<div class="d-chg">{arrow} {change:+.2f}%</div>{sparkline(close, colour)}</div>')
    return '<div class="d-grid">' + "".join(cards) + "</div>"


def breadth(up: int, down: int, flat: int) -> str:
    total = up + down + flat or 1
    return ('<div class="d-breadth">'
            f'<span style="width:{up / total * 100:.1f}%;background:#34d399"></span>'
            f'<span style="width:{flat / total * 100:.1f}%;background:#94a3b8"></span>'
            f'<span style="width:{down / total * 100:.1f}%;background:#fb7185"></span></div>'
            f'<div class="d-legend"><span class="d-pos">{up} up</span><span>{flat} unchanged</span>'
            f'<span class="d-neg">{down} down</span></div>')


def _panel(title: str, table: pd.DataFrame, kind: str, scale: float) -> str:
    rows = []
    for symbol, price, change in table[["Symbol", "Price", "Change %"]].itertuples(index=False):
        width = min(100.0, abs(change) / scale * 100)
        tone = "d-pos" if change > 0 else "d-neg"
        rows.append(f'<div class="d-row {kind}"><i style="width:{width:.0f}%"></i>'
                    f'<b>{html.escape(str(symbol).removesuffix(".NS"))}</b><span>{price:,.2f}</span>'
                    f'<span class="d-chg {tone}">{change:+.2f}%</span></div>')
    body = "".join(rows) or '<div class="d-empty">None in this group.</div>'
    return f'<div class="d-panel"><div class="d-title">{title}</div>{body}</div>'


def movers_panels(gainers: pd.DataFrame, losers: pd.DataFrame) -> str:
    moves = [abs(v) for t in (gainers, losers) for v in t["Change %"]]
    scale = max(moves, default=1) or 1
    return ('<div class="d-panels">' + _panel("▲ Top gainers", gainers, "up", scale)
            + _panel("▼ Top losers", losers, "down", scale) + "</div>")
