def find_swing_lows(low, lookback=3):
    swings = []
    for i in range(lookback, len(low) - lookback):
        window = low.iloc[i - lookback: i + lookback + 1]
        if float(low.iloc[i]) == float(window.min()):
            swings.append(i)
    return swings


def find_swing_highs(high, lookback=3):
    swings = []
    for i in range(lookback, len(high) - lookback):
        window = high.iloc[i - lookback: i + lookback + 1]
        if float(high.iloc[i]) == float(window.max()):
            swings.append(i)
    return swings