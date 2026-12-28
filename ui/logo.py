"""Company logo beside its name, with initials when no website is known."""
from __future__ import annotations

import html
from urllib.parse import quote, urlparse


def header(info: dict, name: str) -> str:
    website = str(info.get("website") or "")
    domain = (urlparse(website if "//" in website else "//" + website).hostname or "").removeprefix("www.")
    box = ("width:40px;height:40px;border-radius:10px;flex:none;display:flex;"
           "align-items:center;justify-content:center;")
    if "." in domain:
        icon = (f'<span style="{box}background:#fff"><img alt="" width="30" height="30" '
                f'src="https://www.google.com/s2/favicons?domain={quote(domain)}&amp;sz=128"></span>')
    else:
        initials = "".join(word[0] for word in name.split()[:2]).upper() or "?"
        icon = (f'<span style="{box}background:#1e293b;color:#e2e8f0;font-weight:700">'
                f'{html.escape(initials)}</span>')
    return (f'<div style="display:flex;align-items:center;gap:10px;margin:.2rem 0 .5rem">{icon}'
            f'<span style="font-weight:700;font-size:1.15rem;color:#f1f5ff">{html.escape(name)}</span></div>')
