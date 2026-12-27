"""Ticker normalisation, company-name lookup and suggestions."""
from __future__ import annotations

import difflib
import json
import re
from functools import lru_cache
from pathlib import Path

_ALIASES = Path(__file__).resolve().parent.parent / "assets" / "symbols.json"
_VALID = re.compile(r"^[A-Z0-9^][A-Z0-9.\-=&^]{0,19}$")
# Characters that can appear in a company name or ticker.
_SEARCHABLE = re.compile(r"^[A-Z0-9 .&'()\-=^]+$")


def normalize(text: str) -> str:
    """Upper-case and collapse repeated spaces."""
    return " ".join(str(text or "").upper().split())


@lru_cache(maxsize=1)
def aliases() -> dict[str, str]:
    """Company name -> ticker, from the local file. No network request."""
    try:
        raw = json.loads(_ALIASES.read_text(encoding="utf-8"))
        return {normalize(name): normalize(ticker) for name, ticker in raw.items()}
    except (OSError, ValueError, AttributeError):
        return {}


@lru_cache(maxsize=1)
def known_tickers() -> frozenset[str]:
    return frozenset(aliases().values())


def search_stocks(query: str, limit: int = 10, fuzzy: bool = True) -> list[tuple[str, str]]:
    """Known companies matching a name or ticker: [(name, ticker), ...].

    One row per ticker. Names starting with the query come first.
    """
    query = normalize(query)
    if not query or not _SEARCHABLE.match(query):
        return []
    database = aliases()
    if query in database:
        return [(query, database[query])]

    ranked = []
    for name, ticker in database.items():
        if ticker == query:
            rank = 0
        elif name.startswith(query) or ticker.startswith(query):
            rank = 1
        elif query in name:
            rank = 2
        else:
            continue
        ranked.append((rank, name, ticker))
    matches = [(name, ticker) for _, name, ticker in sorted(ranked)]

    if not matches and fuzzy and len(query) >= 4:
        close = difflib.get_close_matches(query, list(database), n=5, cutoff=0.78)
        matches = [(name, database[name]) for name in close]

    unique: dict[str, str] = {}
    for name, ticker in matches:
        unique.setdefault(ticker, name)
    return [(name, ticker) for ticker, name in unique.items()][:limit]


def resolve(text: str) -> str:
    """Turn user input into a ticker, or "" if unsure.

    A single word that is not a known name is treated as a ticker, so an
    unknown US ticker is never swapped for a different company. Several words
    can only be a company name, and must point to exactly one ticker.
    """
    raw = normalize(text)
    if raw in aliases():
        return aliases()[raw]
    if " " not in raw:
        # "IRCTC" means IRCTC.NS when that NSE ticker is in the local list.
        if f"{raw}.NS" in known_tickers():
            return f"{raw}.NS"
        return raw if _VALID.match(raw) else ""
    matches = search_stocks(raw, limit=2, fuzzy=False)
    return matches[0][1] if len(matches) == 1 else ""


def get_suggestions(query: str, limit: int = 10) -> list[dict[str, str]]:
    """Suggestions for a search box."""
    return [{"name": name, "symbol": ticker} for name, ticker in search_stocks(query, limit)]


def parse_list(text: str, limit: int = 60) -> list[str]:
    """Comma, semicolon or newline separated input -> unique tickers."""
    found = (resolve(part) for part in re.split(r"[,;\n]", str(text or "")))
    return list(dict.fromkeys(ticker for ticker in found if ticker))[:limit]
