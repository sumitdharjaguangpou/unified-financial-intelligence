"""RSS news service shared by every page."""
from __future__ import annotations

import logging
from urllib.parse import urlparse

import feedparser
import streamlit as st

from core import http

logger = logging.getLogger(__name__)

FEEDS = {
    "Global": [
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
        "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
    ],
    "India": [
        "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "https://www.moneycontrol.com/rss/marketreports.xml",
    ],
    "Crypto": [
        "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "https://cointelegraph.com/rss",
    ],
}


def safe_link(url: str) -> str:
    parsed = urlparse(str(url or ""))
    return url if parsed.scheme in ("http", "https") and parsed.netloc else ""


def _parse(url: str, limit: int, source: str | None = None, **kwargs) -> list[dict]:
    feed = feedparser.parse(http.get(url, **kwargs).content)
    name = source or feed.feed.get("title", "News source")
    return [
        {
            "title": entry.get("title", "").strip(),
            "link": safe_link(entry.get("link", "")),
            "published": entry.get("published", ""),
            "source": (entry.get("source") or {}).get("title") or name,
        }
        for entry in feed.entries[:limit]
        if entry.get("title")
    ]


@st.cache_data(ttl=300, show_spinner=False)
def _region(category: str) -> list[dict]:
    articles = []
    for url in FEEDS.get(category, []):
        try:
            articles.extend(_parse(url, 15))
        except Exception as exc:  # one broken feed must not hide the others
            logger.warning("Feed failed %s: %s", url, exc)
    if not articles:
        raise LookupError(category)  # do not cache a total failure
    return articles


def get_news(category: str) -> list[dict]:
    try:
        return _region(category)
    except LookupError:
        return []


@st.cache_data(ttl=600, show_spinner=False, max_entries=100)
def _company(name: str) -> list[dict]:
    return _parse(
        "https://news.google.com/rss/search", 25, "Google News",
        params={"q": f"{name} stock", "hl": "en-IN", "gl": "IN", "ceid": "IN:en"},
    )


def company_news(name: str) -> list[dict]:
    try:
        return _company(name.strip()) if name.strip() else []
    except Exception as exc:
        logger.warning("Company news failed for %s: %s", name, exc)
        return []


def clear_cache() -> None:
    _region.clear()
    _company.clear()
