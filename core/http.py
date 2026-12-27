"""One requests session with timeouts, retries and rate-limit back-off."""
from __future__ import annotations

from functools import lru_cache

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


@lru_cache(maxsize=1)
def session() -> requests.Session:
    retry = Retry(
        total=2,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "POST"}),
        respect_retry_after_header=False,  # never freeze the UI for minutes
        raise_on_status=False,
    )
    client = requests.Session()
    client.headers["User-Agent"] = USER_AGENT
    client.mount("https://", HTTPAdapter(max_retries=retry))
    return client


def get(url: str, *, timeout: float = 15, **kwargs) -> requests.Response:
    response = session().get(url, timeout=timeout, **kwargs)
    response.raise_for_status()
    return response
