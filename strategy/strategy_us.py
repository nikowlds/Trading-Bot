from indicators.rsi import compute_rsi
from indicators.atr import calculate_atr
from indicators.trend import get_trend,bars_since_last_impulse
from data.market_data import ResolutionType
from utils.logger import log
from strategy.modes import trend_signal, range_signal
from config.data import Config as C


class StrategyUS:

    def __init__(self, market_data):
        self.market = market_data

    def scan(self, symbol):

        # ===== H1 TREND =====
        trend, df_h1 = get_trend(self.market, symbol)
        if df_h1 is None or len(df_h1) < C.MIN_BARS:
            print(f"[{symbol}] H1: brak danych")
            return None

        atr_h1 = calculate_atr(df_h1, C.ATR_PERIOD)
        if atr_h1 <= 0:
            print(f"[{symbol}] H1 ATR <= 0")
            return None

        # ===== M5 DANE =====
        df = self.market.history(symbol, max_bars=C.MAX_BARS, resolution=ResolutionType.MINUTE_5)
        if df is None or df.empty or len(df) < C.MIN_BARS:
            print(f"[{symbol}] M5: brak danych")
            return None

        close = df["close"]
        high  = df["high"]
        low   = df["low"]
        entry_mid = float(close.iloc[-1])

        # ===== SPREAD / BID / ASK =====
        try:
            bid, ask = self.market.client.get_bid_ask(symbol)
            spread = ask - bid
        except Exception:
            bid    = entry_mid * (1 - 0.0005)
            ask    = entry_mid * (1 + 0.0005)
            spread = ask - bid

        if bid > ask:
            bid, ask = ask, bid
            spread = ask - bid

        if spread <= 0 or spread / entry_mid > 0.003:
            print(f"[{symbol}] SPREAD nieprawidłowy lub > 0.3%")
            return None

        # ===== WSKAŹNIKI =====
        rsi_series = compute_rsi(close, C.RSI_PERIOD)
        if rsi_series is None or rsi_series.isnull().all():
            print(f"[{symbol}] RSI: brak danych")
            return None
        rsi = float(rsi_series.iloc[-1])

        ema_fast = close.ewm(span=C.EMA_FAST, adjust=False).mean()
        ema_slow = close.ewm(span=C.EMA_SLOW, adjust=False).mean()
        ema_diff     = float(ema_fast.iloc[-1]) - float(ema_slow.iloc[-1])
        ema_strength = abs(ema_diff) / entry_mid

        momentum_1bar_up   = (float(close.iloc[-1]) > float(close.iloc[-2]) and
                              float(high.iloc[-1])  > float(high.iloc[-2]))
        momentum_1bar_down = (float(close.iloc[-1]) < float(close.iloc[-2]) and
                              float(low.iloc[-1])   < float(low.iloc[-2]))
        momentum_3bar_up   = (float(close.iloc[-1]) > float(close.iloc[-2]) and
                              float(close.iloc[-2]) > float(close.iloc[-3]) and
                              float(high.iloc[-1])  > float(high.iloc[-2])  and
                              float(high.iloc[-2])  > float(high.iloc[-3]))
        momentum_3bar_down = (float(close.iloc[-1]) < float(close.iloc[-2]) and
                              float(close.iloc[-2]) < float(close.iloc[-3]) and
                              float(low.iloc[-1])   < float(low.iloc[-2])   and
                              float(low.iloc[-2])   < float(low.iloc[-3]))

        atr = calculate_atr(df, C.ATR_PERIOD)
        if atr <= 0:
            print(f"[{symbol}] ATR M5 <= 0")
            return None

        # ===== FILTRY =====
        if spread / atr > C.SPREAD_ATR_MAX_US:
            print(f"[{symbol}] SPREAD zabija trade: {spread / atr:.2f} ATR")
            return None

        if abs(entry_mid - float(ema_slow.iloc[-1])) / atr > C.OVEREXTENDED_MAX_US:
            print(f"[{symbol}] OVEREXTENDED")
            return None

        # ===== TRYB RYNKU =====
        recent_high = float(high.iloc[-20:].max())
        recent_low  = float(low.iloc[-20:].min())
        range_ratio = (recent_high - recent_low) / atr
        is_trending = range_ratio > C.RANGE_RATIO_TREND and ema_strength > C.EMA_STR_TREND


        # ===== IMPULSE AGE (H1) =====
        bars_since_impulse = bars_since_last_impulse(df_h1, atr_h1, threshold=1.5)

        if bars_since_impulse > C.MAX_BARS_SINCE_IMPULSE:  # np. 4
            print(f"[{symbol}] Trend za stary ({bars_since_impulse} barów od impulsu)")
            return None

        # ===== DAY POSITION =====
        day_high = float(high.iloc[-78:].max())   # ~6.5h
        day_low  = float(low.iloc[-78:].min())
        day_range = day_high - day_low

        if day_range > 0:
            day_position = (entry_mid - day_low) / day_range
        else:
            day_position = 0.5

        # hard block (ekstrema dnia)
        if day_position > 0.9:
            print(f"[{symbol}] Zbyt blisko high dnia ({day_position:.2f})")
            return None
        if day_position < 0.1:
            print(f"[{symbol}] Zbyt blisko low dnia ({day_position:.2f})")
            return None

        # ===== POST-IMPULSE COMPRESSION =====
        recent_range = float(high.iloc[-6:].max()) - float(low.iloc[-6:].min())
        prev_range   = float(high.iloc[-20:-6].max()) - float(low.iloc[-20:-6].min())

        if prev_range > 0 and recent_range < 0.4 * prev_range:
            print(f"[{symbol}] Kompresja po impulsie → brak wejścia")
            return None

        # ===== MOMENTUM NOW (nie historyczne) =====
        if is_trending:
            if not momentum_1bar_up and not momentum_3bar_up and trend == "UP":
                print(f"[{symbol}] Trend UP bez momentum → koniec ruchu")
                return None
            if not momentum_1bar_down and not momentum_3bar_down and trend == "DOWN":
                print(f"[{symbol}] Trend DOWN bez momentum → koniec ruchu")
                return None

        # ===== SYGNAŁ =====
        if is_trending:
            result = trend_signal(
                trend, high, low, close, entry_mid, rsi, ema_diff,
                momentum_1bar_up, momentum_1bar_down,
                momentum_3bar_up, momentum_3bar_down,
                spread, atr, symbol
            )
        else:
            result = range_signal(
                high, low, close, entry_mid, rsi, recent_high, recent_low,
                momentum_1bar_up, momentum_1bar_down,
                spread, atr, symbol
            )

        if result is None:
            return None

        direction, sl, tp = result

        # ===== ENTRY PRICE: BID/ASK =====
        entry_real = ask if direction == "BUY" else bid
        offset = entry_real - entry_mid
        tp += offset
        sl += offset

        # ===== FINAL CHECKS =====
        if abs(tp - entry_real) < spread * C.MIN_TP_SPREAD_MULT:
            print(f"[{symbol}] TP zbyt blisko entry")
            return None

        sl_dist = abs(entry_real - sl)
        tp_dist = abs(tp - entry_real)
        if sl_dist <= 0:
            return None

        rrr = tp_dist / sl_dist
        if rrr < C.MIN_RRR:
            print(f"[{symbol}] RRR za niski: {rrr:.2f}")
            return None

        if direction == "BUY"  and (tp <= entry_real or sl >= entry_real):
            return None
        if direction == "SELL" and (tp >= entry_real or sl <= entry_real):
            return None

        log(f"⚡ {symbol} {direction} | trend={trend} | rsi={rsi:.1f} | rrr={rrr:.2f}")

        return {
            "symbol":    symbol,
            "direction": direction,
            "entry":     round(entry_real, 5),
            "sl":        round(sl, 5),
            "tp":        round(tp, 5),
            "rrr":       round(rrr, 2),
        }