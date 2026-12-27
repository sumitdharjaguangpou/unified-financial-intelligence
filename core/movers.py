"""Daily gainers and losers from daily price bars."""
from __future__ import annotations

import pandas as pd

COLUMNS = ["Symbol", "Price", "Change %"]


def rank(frames: dict[str, pd.DataFrame], symbols: list[str], count: int = 5) -> dict | None:
    """Rank `symbols` by change from the previous close.

    Only stocks whose latest bar is on the newest date are compared, so one
    day's move is never mixed with another's. The rest are listed as skipped.
    Returns None when nothing can be ranked.
    """
    usable = {s: frames[s] for s in symbols
              if s in frames and frames[s] is not None and len(frames[s]) >= 2}
    if not usable:
        return None
    day = max(frame.index[-1] for frame in usable.values())
    rows = []
    for symbol, frame in usable.items():
        if frame.index[-1] != day:
            continue
        previous, last = frame["Close"].iloc[-2], frame["Close"].iloc[-1]
        rows.append({"Symbol": symbol, "Price": float(last),
                     "Change %": float((last / previous - 1) * 100)})
    table = pd.DataFrame(rows, columns=COLUMNS)
    up, down = table[table["Change %"] > 0], table[table["Change %"] < 0]
    ranked = set(table["Symbol"])
    return {
        "gainers": up.nlargest(count, "Change %").reset_index(drop=True),
        "losers": down.nsmallest(count, "Change %").reset_index(drop=True),
        "advancing": len(up),
        "declining": len(down),
        "unchanged": len(table) - len(up) - len(down),
        "date": day,
        "skipped": [s for s in symbols if s not in ranked],
    }
