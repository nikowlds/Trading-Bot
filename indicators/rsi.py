def compute_rsi(prices, period=14):
    delta = prices.diff()
    up   = delta.clip(lower=0)
    down = (-delta).clip(lower=0)
    roll_up   = up.ewm(span=period, adjust=False).mean()
    roll_down = down.ewm(span=period, adjust=False).mean()
    rs = roll_up / roll_down
    return 100 - (100 / (1 + rs))

def rsi_bearish_divergence(close, rsi):

    if len(close) < 15:
        return False

    price_high1 = close.iloc[-6:-3].max()
    price_high2 = close.iloc[-3:].max()

    rsi_high1 = rsi.iloc[-6:-3].max()
    rsi_high2 = rsi.iloc[-3:].max()

    return price_high2 > price_high1 and rsi_high2 < rsi_high1