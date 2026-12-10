from indicators.structure import (
    is_breakout_up, is_breakout_down,
    is_pullback_up, is_pullback_down,
    is_pullback_exhausted_down,
    is_pullback_exhausted_up
)
from indicators.stops import get_sl_buy, get_sl_sell
from config.data import Config as C


def trend_signal(trend, high, low, close, entry, rsi, ema_diff,
                 momentum_1bar_up, momentum_1bar_down,
                 momentum_3bar_up, momentum_3bar_down,
                 spread, atr, symbol, easy=False):
    """
    easy=False (US) — breakout wymaga mom1 + EMA cross
    easy=True  (EU) — breakout odpala na samym broke, EMA cross pomijany
    """

    if trend == "up":

        if not easy and ema_diff <= 0:
            print(f"[{symbol}] EMA vs BUY: fast < slow")
            return None

        # --- BREAKOUT ---
        broke, prev_hh = is_breakout_up(high, close)
        if broke and (easy or momentum_1bar_up):
            sl = get_sl_buy(low, spread, atr, C.SL_BUFFER_TREND)
            sl_dist = abs(entry - sl)
            if sl_dist <= 0:
                return None
            tp = entry + C.TARGET_RRR * sl_dist
            print(f"[{symbol}] 🚀 BREAKOUT BUY | wybił {prev_hh:.4f}")
            return "BUY", sl, tp

        # --- PULLBACK ---
        if is_pullback_up(high, low, close, rsi,
                          C.RSI_PULLBACK_LO, C.RSI_PULLBACK_HI) and is_pullback_exhausted_up(high, low, close, atr):
            sl = get_sl_buy(low, spread, atr, C.SL_BUFFER_TREND)
            sl_dist = abs(entry - sl)
            if sl_dist <= 0:
                return None
            tp = entry + C.TARGET_RRR * sl_dist
            print(f"[{symbol}] 🔄 PULLBACK BUY | rsi={rsi:.1f}")
            return "BUY", sl, tp

        print(f"[{symbol}] TREND BUY fail | rsi={rsi:.1f} | broke={broke} | mom1={momentum_1bar_up} | mom3={momentum_3bar_up}")
        return None

    elif trend == "down":

        if not easy and ema_diff >= 0:
            print(f"[{symbol}] EMA vs SELL: fast > slow")
            return None

        # --- BREAKOUT ---
        broke, prev_ll = is_breakout_down(low, close)
        if broke and (easy or momentum_1bar_down):
            sl = get_sl_sell(high, spread, atr, C.SL_BUFFER_TREND)
            sl_dist = abs(sl - entry)
            if sl_dist <= 0:
                return None
            tp = entry - C.TARGET_RRR * sl_dist
            print(f"[{symbol}] 🚀 BREAKOUT SELL | wybił {prev_ll:.4f}")
            return "SELL", sl, tp

        # --- PULLBACK ---
        if is_pullback_down(high, low, close, rsi,
                            C.RSI_PULLBACK_LO, C.RSI_PULLBACK_HI) and is_pullback_exhausted_down(high, low, close, atr):
            sl = get_sl_sell(high, spread, atr, C.SL_BUFFER_TREND)
            sl_dist = abs(sl - entry)
            if sl_dist <= 0:
                return None
            tp = entry - C.TARGET_RRR * sl_dist
            print(f"[{symbol}] 🔄 PULLBACK SELL | rsi={rsi:.1f}")
            return "SELL", sl, tp

        print(f"[{symbol}] TREND SELL fail | rsi={rsi:.1f} | broke={broke} | mom1={momentum_1bar_down} | mom3={momentum_3bar_down}")
        return None

    else:
        print(f"[{symbol}] H1 TREND NEUTRAL: {trend}")
        return None


def range_signal(high, low, close, entry, rsi, recent_high, recent_low,
                 momentum_1bar_up, momentum_1bar_down,
                 spread, atr, symbol):
    """
    Mean reversion w rangeu — wejście przy ekstremalnym RSI
    gdy cena jest przy górze/dole rangu.
    """
    range_size = recent_high - recent_low
    if range_size < C.RANGE_MIN_ATR * atr:
        print(f"[{symbol}] RANGE za mały: {range_size / atr:.1f} ATR")
        return None

    mid = (recent_high + recent_low) / 2.0

    if entry > mid and rsi > C.RSI_RANGE_SELL and momentum_1bar_down:
        sl = get_sl_sell(high, spread, atr, C.SL_BUFFER_RANGE)
        return "SELL", sl, mid

    if entry < mid and rsi < C.RSI_RANGE_BUY and momentum_1bar_up:
        sl = get_sl_buy(low, spread, atr, C.SL_BUFFER_RANGE)
        return "BUY", sl, mid

    print(f"[{symbol}] RANGE FILTER | rsi={rsi:.1f} | vs_mid={entry - mid:.4f}")
    return None