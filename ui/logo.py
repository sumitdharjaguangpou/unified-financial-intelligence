"""Company website domains for logos, so popular stocks don't depend on Yahoo."""

DOMAINS = {
    "RELIANCE": "ril.com", "TCS": "tcs.com", "INFY": "infosys.com",
    "HDFCBANK": "hdfcbank.com", "ICICIBANK": "icicibank.com", "SBIN": "sbi.co.in",
    "BHARTIARTL": "airtel.in", "ITC": "itcportal.com", "LT": "larsentoubro.com",
    "WIPRO": "wipro.com", "HCLTECH": "hcltech.com", "AXISBANK": "axisbank.com",
    "KOTAKBANK": "kotak.com", "MARUTI": "marutisuzuki.com", "ASIANPAINT": "asianpaints.com",
    "TITAN": "titancompany.in", "SUNPHARMA": "sunpharma.com", "TATASTEEL": "tatasteel.com",
    "TECHM": "techmahindra.com", "HINDUNILVR": "hul.co.in", "M&M": "mahindra.com",
    "NTPC": "ntpc.co.in", "ONGC": "ongcindia.com", "CIPLA": "cipla.com",
    "AAPL": "apple.com", "MSFT": "microsoft.com", "GOOGL": "google.com",
    "AMZN": "amazon.com", "NVDA": "nvidia.com", "META": "meta.com", "TSLA": "tesla.com",
}


def domain_for(symbol: str, info: dict) -> str | None:
    known = DOMAINS.get(symbol.removesuffix(".NS").removesuffix(".BO"))
    if known:
        return known
    website = info.get("website") or ""
    return website.split("//")[-1].split("/")[0] or None
