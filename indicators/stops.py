from indicators.swing import find_swing_lows, find_swing_highs


def get_sl_buy(low, spread, atr, buffer=0.3, lookback=3):
    """SL pod ostatnim swing low + bufor ATR + spread."""
    swings = find_swing_lows(low, lookback)
    swing_price = float(low.iloc[swings[-1]]) if swings else float(low.iloc[-20:].min())
    return swing_price - buffer * atr - spread


def get_sl_sell(high, spread, atr, buffer=0.3, lookback=3):
    """SL nad ostatnim swing high + bufor ATR + spread."""
    swings = find_swing_highs(high, lookback)
    swing_price = float(high.iloc[swings[-1]]) if swings else float(high.iloc[-20:].max())
    return swing_price + buffer * atr + spread