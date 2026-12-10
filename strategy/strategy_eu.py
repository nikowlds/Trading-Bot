from indicators.rsi import compute_rsi
from indicators.atr import calculate_atr
from indicators.stops import get_sl_buy, get_sl_sell
from data.market_data import ResolutionType
from strategy.volatility_filter import VolatilityState
from config.data import Config as C
from utils.logger import log


class StrategyEU:
    """
    Trend-following: Daily SMA20/SMA50 Golden/Death Cross + filtr RSI.

    Logika:
      1. Daily — SMA20 przecina SMA50 od dołu (złoty krzyż)  → BUY,
                 SMA20 przecina SMA50 od góry (krzyż śmierci) → SELL
      2. Filtr RSI: BUY tylko gdy RSI < RSI_OB (nie gonimy wykupienia),
                    SELL tylko gdy RSI > RSI_OS (nie gonimy wyprzedania)
      3. SL pod ostatnim swing low/high z ostatnich 20 świec dziennych,
         TP = TARGET_RRR_EU × SL_dist
    """

    SMA_FAST   = 20
    SMA_SLOW   = 50
    RSI_PERIOD = 14
    RSI_OB     = C.RSI_ENTRY_MAX_BUY    # 60 — blokada BUY gdy overbought
    RSI_OS     = C.RSI_ENTRY_MIN_SELL   # 40 — blokada SELL gdy oversold

    def __init__(self, market_data):
        self.market = market_data

    def scan(self, symbol: str, vol_state: VolatilityState = None):

        atr_mult = vol_state.atr_multiplier if vol_state else 1.0

        # ── dane Daily ───────────────────────────────────────────────
        df = self.market.history(symbol, max_bars=250, resolution=ResolutionType.DAY)
        if df is None or df.empty or len(df) < self.SMA_SLOW + 2:
            print(f"[{symbol}] Daily: za mało danych")
            return None

        close = df["close"]
        high  = df["high"]
        low   = df["low"]

        sma_fast = close.rolling(self.SMA_FAST).mean()
        sma_slow = close.rolling(self.SMA_SLOW).mean()

        fast_now  = float(sma_fast.iloc[-1])
        fast_prev = float(sma_fast.iloc[-2])
        slow_now  = float(sma_slow.iloc[-1])
        slow_prev = float(sma_slow.iloc[-2])

        # ── RSI ─────────────────────────────────────────────────────
        rsi_series = compute_rsi(close, self.RSI_PERIOD)
        if rsi_series is None or rsi_series.isnull().all():
            print(f"[{symbol}] RSI: brak danych")
            return None
        rsi = float(rsi_series.iloc[-1])

        # ── ATR dzienny ──────────────────────────────────────────────
        atr_val = calculate_atr(df, C.ATR_PERIOD)
        if atr_val <= 0:
            return None

        # ── Overextended od SMA50 ────────────────────────────────────
        entry_mid = float(close.iloc[-1])
        if abs(entry_mid - slow_now) / atr_val > C.OVEREXTENDED_DAILY_MAX:
            print(f"[{symbol}] OVEREXTENDED daily: {abs(entry_mid - slow_now) / atr_val:.2f} ATR od SMA50")
            return None

        # ── spread ───────────────────────────────────────────────────
        try:
            bid, ask = self.market.client.get_bid_ask(symbol)
            spread   = ask - bid
        except Exception:
            bid    = entry_mid * (1 - 0.0005)
            ask    = entry_mid * (1 + 0.0005)
            spread = ask - bid

        if bid > ask:
            bid, ask = ask, bid
            spread = ask - bid

        if spread <= 0 or spread / entry_mid > 0.003:
            print(f"[{symbol}] SPREAD > 0.3%")
            return None

        if spread / atr_val > C.SPREAD_ATR_MAX_EU:
            print(f"[{symbol}] SPREAD zabija trade: {spread / atr_val:.2f} ATR")
            return None

        # ── crossover ────────────────────────────────────────────────
        golden_cross = (fast_now > slow_now) and (fast_prev <= slow_prev)
        death_cross  = (fast_now < slow_now) and (fast_prev >= slow_prev)

        # ── kierunek ─────────────────────────────────────────────────
        if golden_cross:
            if rsi > self.RSI_OB:
                print(f"[{symbol}] BUY zablokowany: RSI overbought ({rsi:.1f})")
                return None
            direction  = "BUY"
            entry_real = ask
            sl         = get_sl_buy(low.iloc[-20:], spread, atr_val * atr_mult, C.SL_BUFFER_TREND)
            sl_dist    = abs(entry_real - sl)
            if sl_dist <= 0:
                return None
            tp = entry_real + C.TARGET_RRR_EU * sl_dist

        elif death_cross:
            if rsi < self.RSI_OS:
                print(f"[{symbol}] SELL zablokowany: RSI oversold ({rsi:.1f})")
                return None
            direction  = "SELL"
            entry_real = bid
            sl         = get_sl_sell(high.iloc[-20:], spread, atr_val * atr_mult, C.SL_BUFFER_TREND)
            sl_dist    = abs(sl - entry_real)
            if sl_dist <= 0:
                return None
            tp = entry_real - C.TARGET_RRR_EU * sl_dist

        else:
            print(f"[{symbol}] Brak crossover SMA | fast={fast_now:.4f} slow={slow_now:.4f}")
            return None

        # ── walidacja ────────────────────────────────────────────────
        if direction == "BUY"  and (sl >= entry_real or tp <= entry_real):
            print(f"[{symbol}] BUY: nieprawidłowe TP/SL")
            return None
        if direction == "SELL" and (sl <= entry_real or tp >= entry_real):
            print(f"[{symbol}] SELL: nieprawidłowe TP/SL")
            return None

        if abs(tp - entry_real) < spread * C.MIN_TP_SPREAD_MULT:
            print(f"[{symbol}] TP zbyt blisko entry")
            return None

        sl_dist = abs(entry_real - sl)
        tp_dist = abs(tp - entry_real)
        rrr     = tp_dist / sl_dist

        if rrr < C.MIN_RRR:
            print(f"[{symbol}] RRR za niski: {rrr:.2f}")
            return None

        log(
            f"⚡ {symbol} {direction} | golden={golden_cross} | death={death_cross} "
            f"| sma_fast={fast_now:.4f} sma_slow={slow_now:.4f} "
            f"| rsi={rsi:.1f} | rrr={rrr:.2f} | spread={spread:.5f}"
        )

        return {
            "symbol":    symbol,
            "direction": direction,
            "entry":     round(entry_real, 5),
            "sl":        round(sl, 5),
            "tp":        round(tp, 5),
            "rrr":       round(rrr, 2),
        }