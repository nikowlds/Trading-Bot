from indicators.swing import find_swing_highs, find_swing_lows


def is_uptrend_structure(high, low, lookback=3):
    """
    Potwierdzona struktura wzrostowa: HH i HL.
    Wymagane min 2 swingi każdego rodzaju.
    """
    swing_h = find_swing_highs(high, lookback)
    swing_l = find_swing_lows(low, lookback)
    if len(swing_h) < 2 or len(swing_l) < 2:
        return False
    higher_high = float(high.iloc[swing_h[-1]]) > float(high.iloc[swing_h[-2]])
    higher_low  = float(low.iloc[swing_l[-1]])  > float(low.iloc[swing_l[-2]])
    return higher_high and higher_low


def is_downtrend_structure(high, low, lookback=3):
    """
    Potwierdzona struktura spadkowa: LL i LH.
    """
    swing_h = find_swing_highs(high, lookback)
    swing_l = find_swing_lows(low, lookback)
    if len(swing_h) < 2 or len(swing_l) < 2:
        return False
    lower_high = float(high.iloc[swing_h[-1]]) < float(high.iloc[swing_h[-2]])
    lower_low  = float(low.iloc[swing_l[-1]])  < float(low.iloc[swing_l[-2]])
    return lower_high and lower_low


def is_breakout_up(high, close, lookback=3):
    """
    Breakout: aktualna cena wybija powyżej poprzedniego swing high.
    Sygnał główny — wejście z pędem.
    """
    swing_h = find_swing_highs(high, lookback)
    if len(swing_h) < 2:
        return False, None
    prev_hh = float(high.iloc[swing_h[-2]])  # poprzedni szczyt
    current  = float(close.iloc[-1])
    broke    = current > prev_hh
    return broke, prev_hh


def is_breakout_down(low, close, lookback=3):
    """
    Breakout: aktualna cena wybija poniżej poprzedniego swing low.
    Sygnał główny — wejście z pędem.
    """
    swing_l = find_swing_lows(low, lookback)
    if len(swing_l) < 2:
        return False, None
    prev_ll  = float(low.iloc[swing_l[-2]])  # poprzednie dno
    current  = float(close.iloc[-1])
    broke    = current < prev_ll
    return broke, prev_ll


def is_pullback_up(high, low, close, rsi, rsi_lo=40, rsi_hi=60, lookback=3):
    """
    Pullback w uptrendzie po wcześniejszym wybiciu:
    - struktura HH/HL potwierdzona
    - RSI wrócił do strefy neutralnej (nie wykupiony)
    - cena powyżej ostatniego HL (nie zniosła struktury)
    """
    if not is_uptrend_structure(high, low, lookback):
        return False
    swing_l = find_swing_lows(low, lookback)
    if not swing_l:
        return False
    last_hl = float(low.iloc[swing_l[-1]])
    current = float(close.iloc[-1])
    rsi_ok  = rsi_lo < rsi < rsi_hi
    above_hl = current > last_hl
    return rsi_ok and above_hl


def is_pullback_down(high, low, close, rsi, rsi_lo=40, rsi_hi=60, lookback=3):
    """
    Pullback w downtrendzie po wcześniejszym wybiciu:
    - struktura LL/LH potwierdzona
    - RSI wrócił do strefy neutralnej
    - cena poniżej ostatniego LH
    """
    if not is_downtrend_structure(high, low, lookback):
        return False
    swing_h = find_swing_highs(high, lookback)
    if not swing_h:
        return False
    last_lh = float(high.iloc[swing_h[-1]])
    current = float(close.iloc[-1])
    rsi_ok   = rsi_lo < rsi < rsi_hi
    below_lh = current < last_lh
    return rsi_ok and below_lh

def is_pullback_exhausted_down(high, low, close, atr):
    """
    Pullback w dół dobiegł końca gdy:
    - ostatni bar ma mały korpus względem ATR (niezdecydowanie)
    - LUB ostatni bar to świeca z długim górnym cieniem (odrzucenie wzrostu)
    - LUB cena zamknęła się poniżej otwarcia po próbie ruchu w górę
    """
    o = float(close.iloc[-2])  # open przybliżony jako poprzednie close (OHLC bars)
    c = float(close.iloc[-1])
    h = float(high.iloc[-1])
    l = float(low.iloc[-1])

    body        = abs(c - o)
    upper_wick  = h - max(c, o)
    candle_size = h - l

    # Mały korpus = niezdecydowanie
    small_body = body < 0.3 * atr

    # Długi górny cień = odrzucenie wzrostu (bearish dla SELL)
    rejection_up = upper_wick > 0.5 * candle_size and upper_wick > 0.2 * atr

    return small_body or rejection_up

def is_pullback_exhausted_up(high, low, close, atr):
    """
    Pullback w górę dobiegł końca gdy:
    - ostatni bar ma mały korpus względem ATR (niezdecydowanie)
    - LUB ostatni bar to świeca z długim dolnym cieniem (odrzucenie spadków)
    - LUB cena zamknęła się powyżej otwarcia po próbie ruchu w dół
    """
    o = float(close.iloc[-2])  # open przybliżony jako poprzednie close
    c = float(close.iloc[-1])
    h = float(high.iloc[-1])
    l = float(low.iloc[-1])

    body        = abs(c - o)
    lower_wick  = min(c, o) - l
    candle_size = h - l

    # Mały korpus = niezdecydowanie
    small_body = body < 0.3 * atr

    # Długi dolny cień = odrzucenie spadków (bullish dla BUY)
    rejection_down = lower_wick > 0.5 * candle_size and lower_wick > 0.2 * atr

    # Zamknięcie powyżej otwarcia = próba odwrócenia w górę
    bullish_close = c > o

    return small_body or rejection_down or bullish_close