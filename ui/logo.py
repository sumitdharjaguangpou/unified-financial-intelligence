"""Company website domains for logos, so popular stocks don't depend on Yahoo."""
import html

DOMAINS = {
    "RELIANCE": "ril.com", "TCS": "tcs.com", "INFY": "infosys.com",
    "HDFCBANK": "hdfcbank.com", "ICICIBANK": "icicibank.com", "SBIN": "sbi.co.in",
    "HDFC": "hdfc.com", "prismoyou": "prismoyo.com", "BAJAJ-AUTO": "bajajauto.com",
    "BHARTIARTL": "airtel.in", "ITC": "itcportal.com", "LT": "larsentoubro.com",
    "WIPRO": "wipro.com", "HCLTECH": "hcltech.com", "AXISBANK": "axisbank.com",
    "KOTAKBANK": "kotak.com", "MARUTI": "marutisuzuki.com", "ASIANPAINT": "asianpaints.com",
    "TITAN": "titancompany.in", "SUNPHARMA": "sunpharma.com", "TATASTEEL": "tatasteel.com",
    "TECHM": "techmahindra.com", "HINDUNILVR": "hul.co.in", "M&M": "mahindra.com",
    "NTPC": "ntpc.co.in", "ONGC": "ongcindia.com", "CIPLA": "cipla.com",
    "AAPL": "apple.com", "MSFT": "microsoft.com", "GOOGL": "google.com",
    "AMZN": "amazon.com", "NVDA": "nvidia.com", "META": "meta.com", "TSLA": "tesla.com",
    "BRK-B": "berkshirehathaway.com", "JPM": "jpmorganchase.com", "JNJ": "jnj.com",
    "V": "visa.com", "PG": "pg.com", "MA": "mastercard.com", "UNH": "uhc.com", "HD": "homedepot.com",
    "DIS": "disney.com", "BAC": "bankofamerica.com", "XOM": "exxonmobil.com", "KO": "coca-colacompany.com", "PFE": "pfizer.com",
}


def domain_for(symbol: str, info: dict) -> str | None:
    known = DOMAINS.get(symbol.removesuffix(".NS").removesuffix(".BO"))
    if known:
        return known
    website = info.get("website") or ""
    return website.split("//")[-1].split("/")[0] or None


def header(info: dict, name: str) -> str:
    """Company name with its logo, as safe HTML."""
    symbol = info.get("symbol") or ""
    domain = domain_for(symbol, info)
    image = (f'<img src="https://www.google.com/s2/favicons?domain={html.escape(domain, quote=True)}&sz=64" '
             'alt="" width="28" height="28" style="border-radius:6px">') if domain else ""
    return (f'<div style="display:flex;align-items:center;gap:.6rem;margin:.4rem 0">{image}'
            f'<strong style="font-size:1.1rem">{html.escape(name)}</strong></div>')
