"""One compact stylesheet for the whole terminal."""
import streamlit as st

_CSS = """<style>
:root { --surface:#fff; --surface-alt:#f8fafc; --border:#e2e8f0; --border-strong:#cbd5e1;
  --text-strong:#0f172a; --text:#334155; --text-muted:#526077; --blue-500:#2563eb;
  --up:#047857; --down:#b91c1c; }
[data-testid="stMainBlockContainer"] { padding: 2.6rem 2rem 2rem; max-width: 1500px; }
h1 { font-size:1.55rem !important; font-weight:750 !important; padding-bottom:.2rem !important; }
h2 { font-size:1.2rem !important; } h3 { font-size:1.05rem !important; } h4 { font-size:.95rem !important; }
[data-testid="stSidebar"] { border-right:1px solid var(--border); }
[data-testid="stMetric"] { background:var(--surface); border:1px solid var(--border); border-radius:8px; padding:.5rem .75rem; }
[data-testid="stMetricLabel"] p { font-size:.72rem; color:var(--text-muted); text-transform:uppercase; letter-spacing:.04em; }
[data-testid="stMetricValue"] { font-size:1.2rem; font-variant-numeric:tabular-nums; }
.news-card { border:1px solid var(--border); border-radius:8px; padding:.55rem .8rem; margin-bottom:.45rem; background:var(--surface); }
.news-card a, .news-card .headline { font-weight:600; font-size:.9rem; color:var(--text-strong); text-decoration:none; }
.news-card a:hover { color:var(--blue-500); }
.nc-meta { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; font-size:.72rem; color:var(--text-muted); margin-top:.3rem; }
.gfi-section { display:flex; justify-content:space-between; align-items:baseline; border-bottom:1px solid var(--border); margin:.9rem 0 .4rem; padding-bottom:.25rem; }
.gfi-section .label { font-size:.74rem; font-weight:700; text-transform:uppercase; letter-spacing:.07em; color:var(--text-strong); }
.gfi-section .hint { font-size:.72rem; color:var(--text-muted); }
.gfi-header { display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap; }
.gfi-header .brand { display:flex; gap:.7rem; align-items:center; }
.gfi-header .mark { background:#0b1b33; color:#fff; font-weight:800; border-radius:8px; padding:.45rem .6rem; }
.gfi-header .title { margin:0; font-weight:750; font-size:1.2rem; }
.gfi-header .subtitle, .gfi-header .date { margin:0; font-size:.75rem; color:var(--text-muted); }
.gfi-header .clock { text-align:right; }
.gfi-insight { border:1px solid var(--border); border-radius:8px; padding:.7rem .9rem; }
.gfi-insight-body { white-space:pre-wrap; font-size:.88rem; }
.gfi-insight-meta { font-size:.72rem; color:var(--text-muted); margin-top:.5rem; }
@media (max-width:700px) {
  [data-testid="stMainBlockContainer"] { padding:3rem .8rem 1.5rem; }
  [data-testid="stMetricValue"] { font-size:1.05rem; }
}
</style>"""


def apply() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
