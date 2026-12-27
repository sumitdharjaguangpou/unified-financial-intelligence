"""Static configuration shared by every page."""

DEFAULT_SYMBOL = "RELIANCE.NS"
DISPLAY_TIMEZONE = "Asia/Kolkata"
RISK_FREE_RATE = 0.06  # annual; used for every Sharpe / Sortino figure
TRADING_DAYS = 252

INDICES = {
    "India": {"NIFTY 50": "^NSEI", "SENSEX": "^BSESN", "BANK NIFTY": "^NSEBANK"},
    "North America": {"S&P 500": "^GSPC", "NASDAQ": "^IXIC", "DOW JONES": "^DJI"},
    "Europe": {"FTSE 100": "^FTSE", "DAX 40": "^GDAXI", "CAC 40": "^FCHI"},
    "Asia-Pacific": {"NIKKEI 225": "^N225", "HANG SENG": "^HSI"},
}
ALL_INDICES = {name: sym for group in INDICES.values() for name, sym in group.items()}

SECTORS = {
    "US (SPDR sector ETFs)": {
        "Technology": "XLK", "Financials": "XLF", "Healthcare": "XLV", "Energy": "XLE",
        "Consumer Discretionary": "XLY", "Consumer Staples": "XLP", "Industrials": "XLI",
        "Materials": "XLB", "Real Estate": "XLRE", "Utilities": "XLU",
        "Communication Services": "XLC",
    },
    "India (NSE sector indices)": {
        "Bank": "^NSEBANK", "IT": "^CNXIT", "Pharma": "^CNXPHARMA", "Auto": "^CNXAUTO",
        "FMCG": "^CNXFMCG", "Metal": "^CNXMETAL", "Energy": "^CNXENERGY",
        "Realty": "^CNXREALTY", "PSU Bank": "^CNXPSUBANK", "Infrastructure": "^CNXINFRA",
    },
    "Regional ETFs (US-listed proxies)": {
        "S&P 500": "SPY", "NASDAQ 100": "QQQ", "Russell 2000": "IWM", "India": "INDA",
        "Europe": "VGK", "Developed ex-US": "EFA", "Japan": "EWJ", "China": "FXI",
        "Taiwan": "EWT",
    },
}

CURRENCIES = {
    "USD/INR": "INR=X", "EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X", "US Dollar Index": "DX-Y.NYB",
}
COMMODITIES = {
    "Gold": "GC=F", "Silver": "SI=F", "WTI Crude": "CL=F", "Brent Crude": "BZ=F",
    "Natural Gas": "NG=F", "Copper": "HG=F",
}
VOLATILITY = {"CBOE VIX": "^VIX", "India VIX": "^INDIAVIX"}

# NIFTY 50 members in effect from 30 Sep 2026. NSE revises the list twice a year:
# check niftyindices.com and update it here.
NIFTY_50 = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS", "BSE.NS",
    "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS", "EICHERMOT.NS", "ETERNAL.NS", "GRASIM.NS",
    "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS",
    "INFY.NS", "INDIGO.NS", "ITC.NS", "JIOFIN.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "M&M.NS", "MARUTI.NS", "MAXHEALTH.NS", "NESTLEIND.NS", "NTPC.NS", "ONGC.NS",
    "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SHRIRAMFIN.NS", "SBIN.NS", "SUNPHARMA.NS",
    "TCS.NS", "TATACONSUM.NS", "TMPV.NS", "TATASTEEL.NS", "TECHM.NS", "TITAN.NS", "TRENT.NS",
    "ULTRACEMCO.NS",
]

# Mid cap: NIFTY Midcap 50, as listed on tickertape.in in Dec 2026. Check niftyindices.com.
NIFTY_MIDCAP_50 = [
    "APLAPOLLO.NS", "ASHOKLEY.NS", "AUBANK.NS", "AUROPHARMA.NS", "BHARATFORG.NS", "BHEL.NS",
    "DABUR.NS", "DIXON.NS", "FEDERALBNK.NS", "FORTIS.NS", "GVT&D.NS", "GLENMARK.NS",
    "GMRAIRPORT.NS", "GODREJPROP.NS", "HAVELLS.NS", "HEROMOTOCO.NS", "HINDPETRO.NS",
    "ICICIGI.NS", "IDFCFIRSTB.NS", "INDHOTEL.NS", "INDUSINDBK.NS", "INDUSTOWER.NS",
    "JSWENERGY.NS", "LAURUSLABS.NS", "LUPIN.NS", "MARICO.NS", "UNITDSPR.NS", "MCX.NS",
    "MFSL.NS", "NATIONALUM.NS", "NAUKRI.NS", "NHPC.NS", "NMDC.NS", "OIL.NS", "PERSISTENT.NS",
    "PHOENIXLTD.NS", "PRESTIGE.NS", "RECLTD.NS", "SRF.NS", "SUZLON.NS", "TIINDIA.NS", "UPL.NS",
    "YESBANK.NS", "NYKAA.NS", "POLICYBZR.NS", "PAYTM.NS", "MANKIND.NS", "WAAREEENER.NS",
    "SWIGGY.NS", "VMM.NS",
]

# Small cap: NIFTY Smallcap 50, same source and date.
NIFTY_SMALLCAP_50 = [
    "AEGISLOG.NS", "AFFLE.NS", "ARE&M.NS", "AMBER.NS", "APOLLOTYRE.NS", "BANDHANBNK.NS",
    "CDSL.NS", "CROMPTON.NS", "CUB.NS", "GESHIP.NS", "HFCL.NS", "HSCL.NS", "IGL.NS", "IIFL.NS",
    "INOXWIND.NS", "KARURVYSYA.NS", "KIRLOSENG.NS", "KPITTECH.NS", "LALPATHLAB.NS",
    "POONAWALLA.NS", "MANAPPURAM.NS", "NATCOPHARM.NS", "NAVINFLUOR.NS", "NBCC.NS",
    "NEULANDLAB.NS", "PGEL.NS", "PNBHOUSING.NS", "RBLBANK.NS", "REDINGTON.NS", "SYNGENE.NS",
    "TATACHEM.NS", "TATAELXSI.NS", "TDPOWERSYS.NS", "WELCORP.NS", "WOCKPHARMA.NS", "CAMS.NS",
    "ANGELONE.NS", "GLAND.NS", "MTARTECH.NS", "SONACOMS.NS", "ACUTAAS.NS", "ANANDRATHI.NS",
    "DELHIVERY.NS", "PPLPHARMA.NS", "KAYNES.NS", "KFINTECH.NS", "TATATECH.NS", "SAILIFE.NS",
    "ONESOURCE.NS", "ATHERENERG.NS",
]

UNIVERSES = {
    "NIFTY 50": NIFTY_50,
    "NIFTY Midcap 50": NIFTY_MIDCAP_50,
    "NIFTY Smallcap 50": NIFTY_SMALLCAP_50,
    "India large caps": [
        "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "AXISBANK.NS",
        "KOTAKBANK.NS", "INFY.NS", "TCS.NS", "WIPRO.NS", "HCLTECH.NS", "LT.NS",
        "BHARTIARTL.NS", "ITC.NS", "MARUTI.NS", "TMPV.NS", "SUNPHARMA.NS",
        "TATASTEEL.NS", "BAJFINANCE.NS", "NTPC.NS", "ONGC.NS",
    ],
    "US large caps": [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO",
        "JPM", "LLY", "WMT", "COST", "AMD", "NFLX", "ORCL",
    ],
}


# Groups offered by the dashboard's gainers and losers.
MARKET_CAPS = {
    "Large cap": "NIFTY 50",
    "Mid cap": "NIFTY Midcap 50",
    "Small cap": "NIFTY Smallcap 50",
}


def benchmark_for(symbol: str) -> tuple[str, str]:
    """Default benchmark (name, ticker) for a listing."""
    if symbol.endswith((".NS", ".BO")):
        return "NIFTY 50", "^NSEI"
    return "S&P 500", "^GSPC"
