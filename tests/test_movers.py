"""Gainers and losers ranking."""
import pandas as pd
import pytest

from core import movers
from core.config import NIFTY_50


def bars(previous, last, end="2026-12-24"):
    return pd.DataFrame({"Close": [previous, last]}, index=pd.bdate_range(end=end, periods=2))


def test_ranks_gainers_and_losers():
    frames = {"A": bars(100, 110), "B": bars(100, 105), "C": bars(100, 90), "D": bars(100, 100)}
    result = movers.rank(frames, list("ABCD"), count=5)
    assert list(result["gainers"]["Symbol"]) == ["A", "B"]
    assert list(result["losers"]["Symbol"]) == ["C"]
    assert result["gainers"]["Change %"].iloc[0] == pytest.approx(10)
    assert (result["advancing"], result["declining"], result["unchanged"]) == (2, 1, 1)


def test_stale_and_missing_stocks_are_not_ranked():
    frames = {"A": bars(100, 110), "OLD": bars(100, 150, end="2026-12-18")}
    result = movers.rank(frames, ["A", "OLD", "GONE"])
    assert list(result["gainers"]["Symbol"]) == ["A"]
    assert result["skipped"] == ["OLD", "GONE"]


def test_no_data_gives_none():
    assert movers.rank({}, ["A"]) is None


def test_nifty_list_has_fifty_distinct_names():
    assert len(set(NIFTY_50)) == 50
