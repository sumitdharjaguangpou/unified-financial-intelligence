"""Keep the watchlist and portfolio in each visitor's own browser (localStorage).

No login or database: every person and device has a separate copy.
"""
import json

import pandas as pd
import streamlit as st

from core.portfolio import COLUMNS

_JS = """
const KEY = "ufi-saved-v1";
export default function ({ data, setTriggerValue }) {
  try {
    if (data.save === null) {
      setTriggerValue("loaded", localStorage.getItem(KEY) || "{}");
    } else {
      localStorage.setItem(KEY, data.save);
    }
  } catch (error) {
    console.warn("Browser storage is unavailable", error);
  }
}
"""

_component = st.components.v2.component("ufi_storage", js=_JS)


def _restore() -> None:
    """Runs once, when the browser sends back what it had saved."""
    if st.session_state.get("storage_ready"):
        return
    try:
        saved = json.loads(st.session_state["ufi_storage"]["loaded"])
        watchlist = [s for s in saved.get("watchlist", []) if isinstance(s, str)]
        holdings = pd.DataFrame(saved.get("holdings", []), columns=COLUMNS)
        for column in COLUMNS[1:]:
            holdings[column] = pd.to_numeric(holdings[column], errors="coerce").astype(float)
    except (ValueError, TypeError, KeyError, AttributeError):
        st.session_state["storage_ready"] = True  # unreadable data: start fresh
        return
    # Keep anything added in the moment before the saved data arrived.
    st.session_state["watchlist"] = list(dict.fromkeys([*watchlist, *st.session_state["watchlist"]]))
    if st.session_state["holdings"].empty and not holdings.empty:
        st.session_state["holdings"] = holdings
        st.session_state["pf_version"] = st.session_state.get("pf_version", 0) + 1
    st.session_state["storage_ready"] = True


def sync() -> None:
    """Call at the end of every run, after the page has made its changes."""
    save = None  # nothing is written until the saved copy has been read
    if st.session_state.get("storage_ready"):
        save = json.dumps({
            "watchlist": st.session_state["watchlist"],
            "holdings": json.loads(st.session_state["holdings"].to_json(orient="records")),
        })
    _component(key="ufi_storage", data={"save": save}, on_loaded_change=_restore)
