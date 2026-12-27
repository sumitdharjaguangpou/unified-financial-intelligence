"""Dashboard HTML."""
import pandas as pd
from conftest import make_ohlcv

from core.config import NIFTY_50, NIFTY_MIDCAP_50, NIFTY_SMALLCAP_50
from ui import cards


def test_market_cap_lists_do_not_overlap():
    lists = [NIFTY_50, NIFTY_MIDCAP_50, NIFTY_SMALLCAP_50]
    assert [len(set(x)) for x in lists] == [50, 50, 50]
    assert len(set().union(*lists)) == 150


def test_cards_escape_names_and_show_missing_data():
    html = cards.index_cards({"<b>X</b>": "A", "Y": "B"}, {"A": make_ohlcv(20)})
    assert "<b>X</b>" not in html and "&lt;b&gt;X" in html
    assert "Unavailable" in html and "<polyline" in html


def test_movers_panels_handle_an_empty_side():
    gainers = pd.DataFrame({"Symbol": ["M&M.NS"], "Price": [1234.5], "Change %": [2.0]})
    html = cards.movers_panels(gainers, gainers.iloc[0:0])
    assert "M&amp;M" in html and "+2.00%" in html and "None in this group." in html
