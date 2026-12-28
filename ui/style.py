"""The app's design system: a dark "research terminal" look.

To recolour the app, change the variables in :root (and the matching values in
.streamlit/config.toml).
"""
import streamlit as st

_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap');
:root {
  --bg:#070b16; --surface:#0f172a; --surface-alt:#131c33; --glass:rgba(17,27,49,.72);
  --border:rgba(125,160,255,.18); --border-strong:rgba(125,160,255,.38);
  --text-strong:#f1f5ff; --text:#cbd5e1; --text-muted:#94a3b8;
  --blue-500:#4f8cff; --cyan:#22d3ee; --violet:#a78bfa;
  --up:#34d399; --down:#fb7185;
  --gradient:linear-gradient(90deg,#22d3ee,#4f8cff 50%,#a78bfa);
  --glow:0 0 0 1px rgba(34,211,238,.25), 0 8px 28px rgba(34,211,238,.12);
}
/* Page: deep navy with two soft light sources and a faint grid */
.stApp {
  background:
    radial-gradient(900px 500px at 88% -8%, rgba(79,140,255,.16), transparent 60%),
    radial-gradient(700px 450px at 0% 100%, rgba(167,139,250,.11), transparent 60%),
    linear-gradient(rgba(125,160,255,.035) 1px, transparent 1px) 0 0/44px 44px,
    linear-gradient(90deg, rgba(125,160,255,.035) 1px, transparent 1px) 0 0/44px 44px,
    var(--bg);
}
.stApp, .stApp p, .stApp label, .stApp input, .stApp button { font-family:'Inter',system-ui,sans-serif; }
[data-testid="stHeader"] { background:transparent; }
[data-testid="stMainBlockContainer"] { padding:2.6rem 2rem 2rem; max-width:1500px; }

/* Headings */
h1, h2, h3, h4 { font-family:'Space Grotesk','Inter',system-ui,sans-serif !important; letter-spacing:-.01em; color:var(--text-strong); }
h1 { font-size:1.75rem !important; font-weight:700 !important; padding-bottom:.55rem !important; position:relative; }
h1::after { content:""; position:absolute; left:0; bottom:0; width:64px; height:3px; border-radius:3px; background:var(--gradient); }
h2 { font-size:1.25rem !important; } h3 { font-size:1.08rem !important; } h4 { font-size:.95rem !important; }

/* Sidebar */
[data-testid="stSidebar"] { background:linear-gradient(180deg,#0b1224,#080d1a); border-right:1px solid var(--border); }
[data-testid="stSidebarNav"] a { border-radius:10px; margin:1px .5rem; border:1px solid transparent; transition:background .15s, border-color .15s; }
[data-testid="stSidebarNav"] a:hover { background:rgba(79,140,255,.12); border-color:var(--border); }
[data-testid="stSidebarNav"] a[aria-current="page"] { background:linear-gradient(90deg,rgba(34,211,238,.18),rgba(167,139,250,.10)); border-color:var(--border-strong); box-shadow:inset 3px 0 0 var(--cyan); }

/* Number cards */
[data-testid="stMetric"] { background:var(--glass); backdrop-filter:blur(10px); border:1px solid var(--border); border-radius:14px; padding:.65rem .85rem; transition:border-color .15s, box-shadow .15s, transform .15s; }
[data-testid="stMetric"]:hover { border-color:var(--border-strong); box-shadow:var(--glow); transform:translateY(-2px); }
[data-testid="stMetricLabel"] p { font-size:.7rem; color:var(--text-muted); text-transform:uppercase; letter-spacing:.08em; }
[data-testid="stMetricValue"] { font-family:'Space Grotesk','Inter',sans-serif; font-size:1.28rem; color:var(--text-strong); font-variant-numeric:tabular-nums; }

/* Buttons */
.stButton button, .stDownloadButton button, .stFormSubmitButton button { border-radius:10px; border:1px solid var(--border-strong); background:var(--surface-alt); transition:box-shadow .15s, border-color .15s; }
.stButton button:hover, .stDownloadButton button:hover, .stFormSubmitButton button:hover { border-color:var(--cyan); box-shadow:var(--glow); }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] { background:var(--gradient); color:#06101f; border:0; font-weight:700; }
.stButton button[kind="primary"] p, .stFormSubmitButton button[kind="primaryFormSubmit"] p { color:#06101f; }

/* Inputs, tabs, tables, panels */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] { border-radius:10px; }
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within { box-shadow:var(--glow); }
[data-baseweb="tab-list"] { gap:.35rem; }
[data-baseweb="tab"] { border-radius:10px 10px 0 0; padding:.35rem .9rem; }
[data-baseweb="tab"][aria-selected="true"] { background:rgba(79,140,255,.14); }
[data-testid="stDataFrame"], [data-testid="stExpander"] details, [data-testid="stForm"] { border:1px solid var(--border); border-radius:14px; }
[data-testid="stDataFrame"] { overflow:hidden; }
[data-testid="stPlotlyChart"] { border:1px solid var(--border); border-radius:14px; background:var(--glass); padding:.3rem; }

/* News */
.news-card { border:1px solid var(--border); border-radius:12px; padding:.65rem .9rem; margin-bottom:.5rem; background:var(--glass); transition:border-color .15s, transform .15s; }
.news-card:hover { border-color:var(--cyan); transform:translateX(3px); }
.news-card a, .news-card .headline { font-weight:600; font-size:.9rem; color:var(--text-strong) !important; text-decoration:none; }
.news-card a:hover { color:var(--cyan) !important; }
.nc-meta { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; font-size:.72rem; color:var(--text-muted); margin-top:.3rem; }

/* Economy and AI pages */
.gfi-section { display:flex; justify-content:space-between; align-items:baseline; border-bottom:1px solid var(--border); margin:.9rem 0 .4rem; padding-bottom:.25rem; }
.gfi-section .label { font-size:.74rem; font-weight:700; text-transform:uppercase; letter-spacing:.09em; color:var(--cyan); }
.gfi-section .hint { font-size:.72rem; color:var(--text-muted); }
.gfi-header { display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap; }
.gfi-header .brand { display:flex; gap:.7rem; align-items:center; }
.gfi-header .mark { background:var(--gradient); color:#06101f; font-weight:800; border-radius:10px; padding:.45rem .6rem; box-shadow:var(--glow); }
.gfi-header .title { margin:0; font-weight:700; font-size:1.25rem; color:var(--text-strong); }
.gfi-header .subtitle, .gfi-header .date { margin:0; font-size:.75rem; color:var(--text-muted); }
.gfi-header .clock { text-align:right; }
.gfi-insight { border:1px solid var(--border); border-left:3px solid var(--cyan); border-radius:12px; padding:.75rem .95rem; background:var(--glass); }
.gfi-insight-body { white-space:pre-wrap; font-size:.88rem; color:var(--text); }
.gfi-insight-meta { font-size:.72rem; color:var(--text-muted); margin-top:.5rem; }

::-webkit-scrollbar { width:9px; height:9px; }
::-webkit-scrollbar-thumb { background:rgba(125,160,255,.28); border-radius:9px; }

/* Phones. The .stApp prefix lets these win over page CSS added later (ui/today.py). */
@media (max-width:700px) {
  .stApp [data-testid="stMainBlockContainer"] { padding:3.5rem .8rem calc(1.5rem + env(safe-area-inset-bottom, 0px)); }
  h1 { font-size:1.45rem !important; }
  [data-testid="stMetric"] { padding:.5rem .6rem; }
  [data-testid="stMetricValue"] { font-size:1.05rem; }

  /* Tabs swipe sideways instead of squashing */
  [data-baseweb="tab-list"] { overflow-x:auto; scrollbar-width:none; }
  [data-baseweb="tab"] { flex:0 0 auto; min-height:44px; }

  /* Finger-sized controls; 16px text stops iOS zooming into fields */
  .stApp .stButton button, .stApp .stDownloadButton button, .stApp .stFormSubmitButton button { min-height:44px; }
  [data-testid="stRadio"] [role="radiogroup"] { flex-wrap:wrap; row-gap:.2rem; }
  [data-testid="stRadio"] [role="radiogroup"] label { min-height:36px; align-items:center; }
  .stApp input, .stApp textarea { font-size:16px; }

  /* Readable text on the compact dashboard */
  .stApp .d-name, .stApp .d-chg, .stApp .d-legend, .stApp .t-badge { font-size:.75rem; }
  .stApp .d-row, .stApp .t-row { font-size:.82rem; }
  .stApp .t-row { grid-template-columns:minmax(0,96px) minmax(0,1fr) 58px; gap:.4rem; }
}
/* Number cards two per row (Streamlit stacks columns below 640px) */
@media (max-width:640px) {
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) { gap:.5rem; }
  [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > [data-testid="stColumn"] {
    min-width:calc(50% - .25rem) !important; flex:1 1 calc(50% - .25rem) !important;
  }
}
/* Touch screens: no hover lift, which sticks after a tap */
@media (hover:none) {
  [data-testid="stMetric"]:hover, .news-card:hover { transform:none; }
}
@media (prefers-reduced-motion:reduce) { * { transition:none !important; } }
</style>"""


def apply() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
