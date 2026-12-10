# indicators/trend.py
import pandas as pd
from data.market_data import ResolutionType


def get_trend(market, symbol) -> str:
    """
    Trend na H1 — EMA50 vs EMA200.
    Zwraca 'up', 'down' lub 'neutral'.
    Przy okazji zwraca df H1 żeby strategy.py mogło policzyć ATR bez drugiego requestu.
    """
    df = market.history(symbol, max_bars=200, resolution=ResolutionType.HOUR)
    if df.empty or len(df) < 200:
        return "neutral", None

    close = df["close"]
    ema50  = close.ewm(span=50,  adjust=False).mean()
    ema200 = close.ewm(span=200, adjust=False).mean()
    diff = (ema50.iloc[-1] - ema200.iloc[-1]) / ema200.iloc[-1]

    if diff > 0.002:
        return "up", df
    elif diff < -0.002:
        return "down", df
    return "neutral", None

def bars_since_last_impulse(df_h1, atr_h1, threshold=1.5):
    if df_h1 is None or len(df_h1) < 10:
        return 999

    # Netto 3-barowe: od low[i-2] do high[i] lub odwrotnie
    net_up   = df_h1["high"].rolling(3).max() - df_h1["low"].shift(2)
    net_down = df_h1["high"].shift(2) - df_h1["low"].rolling(3).min()
    impulse  = pd.concat([net_up, net_down], axis=1).max(axis=1)

    strong = impulse[impulse > threshold * atr_h1]

    if strong.empty:
        return 999

    last_strong_label = strong.index[-1]
    iloc_pos = df_h1.index.get_loc(last_strong_label)

    if isinstance(iloc_pos, slice):
        iloc_pos = iloc_pos.stop - 1

    return len(df_h1) - 1 - iloc_pos