class Config:

    # Dane
    RSI_PERIOD      = 14
    ATR_PERIOD      = 14
    EMA_FAST        = 5
    EMA_SLOW        = 13
    MIN_BARS        = 50
    MAX_BARS        = 100

    # RSI — pullback w trendzie
    RSI_PULLBACK_LO = 40
    RSI_PULLBACK_HI = 60

    # RSI — tryb range
    RSI_RANGE_SELL  = 65
    RSI_RANGE_BUY   = 35

    # Wykrywanie trybu rynku
    RANGE_RATIO_TREND   = 5.0
    EMA_STR_TREND       = 0.0005

    # Range — minimalny rozmiar
    RANGE_MIN_ATR   = 2.0

    # Filtry jakości
    OVEREXTENDED_MAX_EU = 2.5
    OVEREXTENDED_MAX_US = 1.7
    MIN_TP_SPREAD_MULT  = 1.5

    SPREAD_ATR_MAX_EU = 1.2   # luźniejszy próg dla EU
    SPREAD_ATR_MAX_US = 0.5  # obecny

    # RRR — zmniejszone
    TARGET_RRR      = 1.2
    MIN_RRR         = 0.8

    # SL bufory — zmniejszone, resztą zarządza monitor
    SL_BUFFER_TREND = 0.15
    SL_BUFFER_RANGE = 0.10

    MIN_AVAILABLE_CAPITAL = 1000

    # Nowe stałe dla StrategyEU trend-following
    OVEREXTENDED_DAILY_MAX = 3.0   # max ATR Daily od EMA50 (unikamy wejścia na szczycie)
    PULLBACK_ZONE_ATR      = 0.5   # strefa pullbacku H1: cena w granicach 0.5 ATR od EMA21
    RSI_ENTRY_MAX_BUY      = 60    # RSI M5 max dla BUY (nie gonić overbought)
    RSI_ENTRY_MIN_SELL     = 40    # RSI M5 min dla SELL (nie gonić oversold)
    TARGET_RRR_EU          = 2.0   # docelowe RRR (TP = 2x SL)

    MAX_BARS_SINCE_IMPULSE = 4      # max 4 bary H1 od ostatniego impulsu
    DAY_POS_MAX_LONG       = 0.82   # nie kupuj w top 18% dnia
    DAY_POS_MIN_SHORT      = 0.18   # nie sprzedawaj w bottom 18% dnia
    CONSOL_COLD_MAX        = 0.85   # próg "zimnej" konsolidacji vs ATR