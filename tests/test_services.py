"""Data, AI and news services with the network replaced."""
import pandas as pd
import pytest
import requests
from conftest import make_ohlcv

from core import ai, data, news


def test_clean_ohlcv_rejects_bad_rows():
    frame = make_ohlcv(5)
    frame.iloc[1, frame.columns.get_loc("Close")] = float("nan")
    frame.iloc[2, frame.columns.get_loc("Close")] = -1
    assert len(data.clean_ohlcv(frame)) == 3
    assert data.clean_ohlcv(pd.DataFrame({"Close": [1]})).empty


def test_provider_outage_returns_empty_not_fabricated(monkeypatch):
    def down(*args, **kwargs):
        raise ConnectionError("outage")

    monkeypatch.setattr(data.yf, "Ticker", down)
    monkeypatch.setattr(data.yf, "download", down)
    data.clear_cache()
    assert data.get_history("ZZZ1").empty
    assert data.get_many(["ZZZ1", "ZZZ2"]) == {}
    assert data.get_info("ZZZ1") == {}
    assert data.get_statements("ZZZ1") == {}
    assert data.snapshot(pd.DataFrame()) is None


class Reply:
    text = "body"

    def __init__(self, status, payload=None):
        self.status_code, self.payload = status, payload

    def json(self):
        return self.payload


def fake_groq(monkeypatch, reply, key="test-key"):
    monkeypatch.setattr(ai, "secret", lambda name, default="": key if name == "GROQ_API_KEY" else default)

    class Session:
        def post(self, *args, **kwargs):
            if isinstance(reply, Exception):
                raise reply
            return reply

    monkeypatch.setattr(ai.http, "session", Session)


def test_ai_success(monkeypatch):
    fake_groq(monkeypatch, Reply(200, {"choices": [{"message": {"content": "ok"}}]}))
    assert ai.chat("hi") == "ok"


@pytest.mark.parametrize("reply, message", [
    (Reply(401), "rejected"), (Reply(429), "rate limit"), (Reply(500), "HTTP 500"),
    (Reply(200, {}), "unreadable"), (requests.ConnectionError(), "reach"),
])
def test_ai_failures_give_safe_messages(monkeypatch, reply, message):
    fake_groq(monkeypatch, reply)
    with pytest.raises(ai.AIError, match=message):
        ai.chat("hi")


def test_ai_without_key(monkeypatch):
    fake_groq(monkeypatch, Reply(200), key="")
    with pytest.raises(ai.AIError, match="not configured"):
        ai.chat("hi")


def test_unsafe_links_are_dropped():
    assert news.safe_link("javascript:alert(1)") == ""
    assert news.safe_link("https://example.com/x") == "https://example.com/x"
