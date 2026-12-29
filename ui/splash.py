"""Futuristic intro screen, shown once per browser session. Pure CSS, no JavaScript."""
import time

import streamlit as st

# No blank lines or indentation: Streamlit's markdown would break the HTML block.
_SPLASH = """<style>
.ufi-splash { position:fixed; inset:0; z-index:1000000; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:1.4rem; padding:1rem; text-align:center; background:radial-gradient(circle at 50% 42%,#10214a 0%,#070b16 62%); animation:ufi-out .5s ease 4.5s forwards; }
.ufi-splash svg { width:min(62vw,230px); height:auto; overflow:visible; }
.ufi-splash .ring { fill:none; stroke-width:2; transform-origin:100px 100px; animation:ufi-spin 2.4s linear infinite; }
.ufi-splash .r1 { stroke:#22d3ee; stroke-dasharray:150 70; }
.ufi-splash .r2 { stroke:#a78bfa; stroke-dasharray:40 30; animation-duration:4s; animation-direction:reverse; }
.ufi-splash .price { fill:none; stroke:#34d399; stroke-width:3.5; stroke-linecap:round; stroke-linejoin:round; stroke-dasharray:100; stroke-dashoffset:100; filter:drop-shadow(0 0 6px #34d399); animation:ufi-draw 1.8s ease-out .25s forwards; }
.ufi-splash .name { font-family:'Space Grotesk',system-ui,sans-serif; font-size:clamp(1.05rem,5vw,1.5rem); font-weight:700; color:#f1f5ff; }
.ufi-splash .bar { width:min(70vw,260px); height:3px; border-radius:3px; background:#1e293b; overflow:hidden; }
.ufi-splash .bar i { display:block; height:100%; background:linear-gradient(90deg,#22d3ee,#4f8cff,#a78bfa); transform-origin:left; animation:ufi-fill 4.5s cubic-bezier(.3,.6,.3,1) both; }
@keyframes ufi-spin { to { transform:rotate(360deg); } }
@keyframes ufi-draw { to { stroke-dashoffset:0; } }
@keyframes ufi-fill { from { transform:scaleX(0); } to { transform:scaleX(1); } }
@keyframes ufi-out { to { opacity:0; visibility:hidden; pointer-events:none; } }
@media (prefers-reduced-motion:reduce) { .ufi-splash { animation-delay:.6s; } .ufi-splash * { animation:none !important; } .ufi-splash .price { stroke-dashoffset:0; } }
</style>
<div class="ufi-splash">
<svg viewBox="0 0 200 200" aria-hidden="true"><circle class="ring r1" cx="100" cy="100" r="92"/><circle class="ring r2" cx="100" cy="100" r="76"/><path class="price" pathLength="100" d="M45 125 L70 108 L86 118 L108 82 L126 96 L155 65"/></svg>
<div class="name">Unified Financial Intelligence</div>
<div class="bar"><i></i></div>
</div>"""


def show() -> None:
    slot = st.empty()  # created on every run so the page layout stays stable
    started = st.session_state.setdefault("splash_started", time.time())
    # Saved lists trigger a quick rerun, so keep drawing it until the animation has ended.
    if time.time() - started < 8:
        slot.markdown(_SPLASH, unsafe_allow_html=True)
