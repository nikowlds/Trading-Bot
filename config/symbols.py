# Zestaw 1 — Niemieckie A (RSI=50-65, SL=1.0, TP=1.5, atr=0.0012)
GROUP_A = {
"BAYN", "MUV2", "GLE", "MCFR", "ALVD", "SHL", "ACAP", "MRKD"
}

# Zestaw 2 — Niemieckie B (RSI=50-65, SL=1.0, TP=1.5, atr=0.0009)
GROUP_B = {
"ADSGN","MTXDE","BNP","STLAM","MLFR","SANFR","ZAL","ORAP","RMS","AIRFR","DBK","CBK","IFX","LHA","ENRUS","SIE","SRT","COND"
}

# Zestaw 3 — Francuskie (RSI=45-68, SL=1.0, TP=2.0, atr=0.0012)
GROUP_C = {
"CSP","SUP","VOW3","BNR","EOAN","VNA","BASD","QIA0"
}

SZPONT = {    'ASML','SAPD','BMW','DBK','DB1','SIE','VOW3','P911',
    'BNP','SAN','OR','SU','RI','HO','ENGI','EL','KER','DSY','ORA','GLE','LR','AI',
    'ENEL','ENI','ISP','UCG','STMMI',
    'ITX','BBVAES',
    'NOKIA','TELIA','ERICB','VOLVB','VOLVA','SAND','NDASEK',
    'NESN','NOVN','UBSG','ABBN','SLHN','LONN','LOGN',
    'INGA','UNA.AS',
    'BP.','BARC','HSBA','HSBC','LLOY','ULVR','GSK','BT.A','RIOGB','BNZL',
    'ATT.L','CURY.L','DOCS.L','MRO.L','PSN.L','SRE.L','VODL',
    'FLOW.AS','APAM.AS'}
# Wykluczone — avg PF < 1.5
# RHM, RWE — Niemiecki 2
# KER, RNOFR, TTEF — Francuskif

EU_SYMBOLS = GROUP_A | GROUP_B | GROUP_C | SZPONT

# ── US ─────────────────────────────────────────────────────────────
TRADEABLE_USA_CFD = [
        # Zestaw 1 — sprawdzone
    "NCLH", "BBWI", "ALK", "ETSY", "CMI", "RBLX",
    "ADI", "SMCI", "CHTR", "APD", "AXP", "BLK", "BIIB", "MMM", "LOW",
    # Zestaw 2 — sprawdzone
    "HOOD", "ORCL", "ETN", "CSCO", "C", "BAC", "UBER", "USB",
    "ACHR", "RIVN", "IONQ", "RCL",

    # Tech / Półprzewodniki
    "NVDA", "AMD", "INTC", "QCOM", "MU", "AMAT", "KLAC", "LRCX",
    "MRVL", "ON", "TXN", "AVGO",

    # Mega-cap tech
    "AAPL", "MSFT", "GOOGL", "META", "AMZN", "TSLA", "CRM", "NOW",

    # Finanse
    "JPM", "MS", "WFC", "SCHW", "COF", "PYPL", "V", "MA",

    # Zdrowie / Biotech
    "JNJ", "PFE", "MRNA", "LLY", "ABBV", "AMGN", "GILD", "VRTX",
    "ISRG", "UNH", "CVS",

    # Energia
    "XOM", "CVX", "COP", "SLB", "OXY", "HAL", "MPC", "PSX",

    # Consumer / Retail
    "WMT", "TGT", "COST", "HD", "MCD", "SBUX", "NKE", "AMZN",
    "DKNG", "ABNB",

    # Przemysł / Lotnictwo
    "BA", "CAT", "DE", "GE", "RTX", "LMT", "NOC", "UPS", "FDX",

    # Media / Rozrywka
    "NFLX", "DIS", "SPOT", "SNAP", "PINS", "TTD", "ROKU",

    # EV / Zielona energia
    "LCID", "NIO", "XPEV", "FSLR", "ENPH",

    # Inne / Wzrostowe
    "SQ", "COIN", "MSTR", "PLTR", "SNOW", "DDOG", "ZS", "CRWD",
    "NET", "MDB",  
    
    #Opłacalne niby
    'MU', 'AMAT', 'LRCX'
]
