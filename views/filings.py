import logging

import pandas as pd
import streamlit as st

from core import http
from ui import state

logger = logging.getLogger(__name__)

CATEGORIES = {
    "All": [], "Financial results": ["result", "financial"], "Board meetings": ["meeting"],
    "Dividend": ["dividend"], "Stock split": ["split", "sub-division"],
    "Acquisitions": ["acqui", "merger"], "Fund raising": ["fund rais", "capital"],
    "Management changes": ["appoint", "resign", "director"],
}
LINKS = {
    "Shareholding patterns": [
        ("NSE", "https://www.nseindia.com/companies-listing/corporate-filings-shareholding-pattern"),
        ("BSE", "https://www.bseindia.com/corporates/Sharehold_Searchnew.aspx")],
    "Bulk & block deals": [
        ("NSE large deals", "https://www.nseindia.com/market-data/large-deals"),
        ("BSE bulk & block", "https://www.bseindia.com/markets/equity/EQReports/BulknBlockDeals.aspx")],
    "FII / DII activity": [
        ("NSE market reports", "https://www.nseindia.com/reports/foreign-investment-limits"),
        ("SEBI", "https://www.sebi.gov.in/curation/equity_cash_market.html")],
    "Insider disclosures & corporate actions": [
        ("NSE filings", "https://www.nseindia.com/companies-listing/corporate-filings-application"),
        ("NSE corporate actions", "https://www.nseindia.com/companies-listing/corporate-actions"),
        ("BSE announcements", "https://www.bseindia.com/corporates.html")],
}


@st.cache_data(ttl=600, show_spinner=False)
def _announcements(symbol: str) -> list[dict]:
    """NSE needs a cookie from its home page first. Raises on failure."""
    client = http.requests.Session()
    client.headers.update({"User-Agent": http.USER_AGENT, "Accept": "application/json, text/plain, */*",
                           "Referer": "https://www.nseindia.com/"})
    client.get("https://www.nseindia.com/", timeout=10)
    response = client.get("https://www.nseindia.com/api/corporate-announcements",
                          params={"index": "equities", "symbol": symbol}, timeout=20)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError("unexpected response format")
    return payload


def _attachment(value) -> str:
    if not value:
        return ""
    value = str(value)
    return value if value.startswith("https://") else "https://nsearchives.nseindia.com/" + value.lstrip("/")


def render() -> None:
    st.title("Filings & Institutions")
    announcements_tab, institutions_tab = st.tabs(["NSE announcements", "Institutional research"])
    with announcements_tab:
        default = state.symbol().removesuffix(".NS") if state.symbol().endswith(".NS") else ""
        left, right = st.columns(2)
        symbol = left.text_input("NSE symbol", default, placeholder="RELIANCE").strip().upper().removesuffix(".NS")
        category = right.selectbox("Category", list(CATEGORIES))
        if st.button("Fetch announcements", type="primary") and symbol:
            try:
                with st.spinner("Contacting NSE..."):
                    st.session_state["filings"] = (symbol, _announcements(symbol))
            except Exception as exc:
                logger.warning("NSE announcements failed for %s: %s", symbol, exc)
                st.session_state.pop("filings", None)
                st.error("NSE could not be reached. It often blocks cloud servers; use the official page below.")
        saved = st.session_state.get("filings")
        if saved and saved[0] == symbol:
            words = CATEGORIES[category]
            items = [a for a in saved[1] if not words or any(
                w in f"{a.get('desc', '')} {a.get('subject', '')} {a.get('attchmntText', '')}".lower() for w in words)]
            if items:
                table = pd.DataFrame([{
                    "Date": a.get("an_dt") or a.get("dt"), "Subject": a.get("desc") or a.get("subject"),
                    "Details": a.get("attchmntText"), "Document": _attachment(a.get("attchmntFile")),
                } for a in items[:100]])
                st.dataframe(table, hide_index=True, width="stretch",
                             column_config={"Document": st.column_config.LinkColumn(display_text="Open")})
            else:
                st.info("No matching announcements were returned.")
        st.markdown("[Official NSE announcements page](https://www.nseindia.com/companies-listing/corporate-filings-announcements)")
    with institutions_tab:
        st.info("Verified FII/DII, promoter and ownership data is not ingested: there is no reliable free API. "
                "Nothing here is estimated. Use the official sources.")
        for title, links in LINKS.items():
            st.markdown(f"**{title}:** " + " · ".join(f"[{n}]({u})" for n, u in links))
