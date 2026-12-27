import streamlit as st

from core import data, news
from ui import components as ui
from ui import state


def render() -> None:
    st.title("News")
    section = st.radio("Source", ["Global", "India", "Company", "Crypto"], horizontal=True,
                       label_visibility="collapsed")
    if section == "Company":
        symbol = state.symbol()
        default = data.get_info(symbol).get("longName") or symbol.split(".")[0]
        name = st.text_input("Company name", value=default)
        articles = news.company_news(name)
    else:
        articles = news.get_news(section)
    query = st.text_input("Filter headlines").strip().lower()
    if query:
        articles = [a for a in articles if query in a["title"].lower()]
    st.button("Refresh", on_click=news.clear_cache)
    ui.news_list(articles, 40)
