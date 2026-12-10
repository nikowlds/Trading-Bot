from broker.capital_client import create_client
from data.market_data import MarketDataProvider, ResolutionType
from risk.inst import Enter
from indicators.rsi import compute_rsi
import pandas as pd
import numpy as np
import json
from config.symbols import EU_SYMBOLS

EU_SYMBOLS = EU_SYMBOLS

SPREAD_PCT = 0.001

RSI_RANGES  = [(35, 75), (40, 70), (45, 65)]
SL_MULTS    = [1.5, 2.0, 2.5]
TP_MULTS    = [1.5, 2.0, 2.5]
ATR_PERIODS = [10, 14, 21]
ATR_GUARDS  = [0.0015, 0.0025, 0.0035]


# =========================
# ATR
# =========================
def compute_atr(high, low, close, period):
    prev_close = pd.Series(close).shift(1)
    tr = pd.concat([
        pd.Series(high) - pd.Series(low),
        (pd.Series(high) - prev_close).abs(),
        (pd.Series(low)  - prev_close).abs(),
    ], axis=1).max(axis=1)

    return tr.rolling(period).mean().values


# =========================
# PRECOMPUTE
# =========================
def precompute(df):
    close = df["close"]
    high  = df["high"]
    low   = df["low"]

    atr_map = {}
    for p in ATR_PERIODS:
        atr_map[p] = compute_atr(high, low, close, p)

    return {
        "close": close.values,
        "high":  high.values,
        "low":   low.values,
        "rsi":   compute_rsi(close, 14).values,
        "ema9":  close.ewm(span=9,  adjust=False).mean().values,
        "ema21": close.ewm(span=21, adjust=False).mean().values,
        "atr_map": atr_map
    }


# =========================
# BACKTEST
# =========================
def backtest_combo(pre_m1, pre_m5,
                   rsi_lo, rsi_hi,
                   sl_mult, tp_mult,
                   atr_period, atr_guard,
                   initial_capital=1000, risk_pct=0.02):

    close = pre_m1["close"]
    high  = pre_m1["high"]
    low   = pre_m1["low"]
    atr   = pre_m1["atr_map"][atr_period]

    rsi_m1 = pre_m1["rsi"]
    ema9_m1 = pre_m1["ema9"]
    ema21_m1 = pre_m1["ema21"]

    rsi_m5 = pre_m5["rsi"]
    ema9_m5 = pre_m5["ema9"]
    ema21_m5 = pre_m5["ema21"]

    capital = initial_capital
    trades = []
    i = 50

    while i < len(close) - 2:

        atr_val = atr[i]
        if np.isnan(atr_val) or atr_val <= 0:
            i += 1; continue

        entry = close[i + 1]

        # ===== ATR guard =====
        if atr_val < entry * atr_guard:
            i += 1; continue

        # ===== RSI M1 =====
        rsi1 = rsi_m1[i]
        if np.isnan(rsi1) or not (rsi_lo <= rsi1 <= rsi_hi):
            i += 1; continue

        # ===== RSI M5 =====
        i_m5 = i // 5
        if i_m5 >= len(rsi_m5):
            i += 1; continue

        rsi5 = rsi_m5[i_m5]
        if np.isnan(rsi5) or not (rsi_lo <= rsi5 <= rsi_hi):
            i += 1; continue

        # ===== TREND M1 =====
        if ema9_m1[i] >= ema21_m1[i]:
            i += 1; continue

        # ===== TREND M5 =====
        if ema9_m5[i_m5] >= ema21_m5[i_m5]:
            i += 1; continue

        # ===== MOMENTUM =====
        if close[i] >= close[i - 1]:
            i += 1; continue

        # ===== SPREAD (realistyczny) =====
        base_spread = entry * SPREAD_PCT
        spread = base_spread * np.random.uniform(0.8, 1.5)
        spread = max(spread, entry * 0.0003)

        # ===== SPREAD FILTER (ATR) =====
        spread_atr = spread / atr_val

        if spread_atr > 0.2:
            i += 1
            continue

        # ===== KLUCZOWY FILTR SCALPINGU =====
        if tp_mult * atr_val < spread * 2.0:
            i += 1
            continue

        # ===== SL / TP =====
        sl = entry + sl_mult * atr_val
        tp = entry - tp_mult * atr_val

        tp_dist = abs(tp - entry)

        # ===== SPREAD FILTER (TP) =====
        if spread > tp_dist * 0.4:
            i += 1; continue

        # ===== FIX =====
        sl_eff = sl + spread
        tp_eff = tp - spread

        rrr = tp_mult / sl_mult
        if rrr < 1.0:
            i += 1; continue

        result = 0
        bars_used = min(100, len(close) - i - 2)

        for b in range(1, bars_used + 1):
            j = i + 1 + b
            if j >= len(close):
                break

            if high[j] >= sl_eff:
                result = -1; bars_used = b; break

            if low[j] <= tp_eff:
                result = 1; bars_used = b; break

        risk_amount = capital * risk_pct
        profit = risk_amount * rrr if result == 1 else (-risk_amount if result == -1 else 0)

        capital += profit
        trades.append(result)

        i += max(bars_used, 1)

    if len(trades) < 5:
        return None

    wins = trades.count(1)
    wr   = wins / len(trades)

    gross_win  = wins * (tp_mult / sl_mult)
    gross_loss = len(trades) - wins - trades.count(0)
    pf = gross_win / gross_loss if gross_loss > 0 else 99.0

    return {
        "trades": len(trades),
        "wr": round(wr, 3),
        "profit": round(capital - initial_capital, 2),
        "pf": round(pf, 2),
    }


# =========================
# GRID SEARCH (PRUNING!)
# =========================
def run_grid_search(market):
    results = []
    cache = {}

    for symbol in EU_SYMBOLS:
        print(f"Pobieranie: {symbol}...")

        df_m1 = market.history(symbol, max_bars=1000, resolution=ResolutionType.MINUTE)
        df_m5 = market.history(symbol, max_bars=1000, resolution=ResolutionType.MINUTE_5)

        if not df_m1.empty and not df_m5.empty:
            cache[symbol] = {
                "m1": precompute(df_m1),
                "m5": precompute(df_m5)
            }
        else:
            print(f"⚠️ Brak danych: {symbol}")

    print(f"\nStart dla {len(cache)} symboli...\n")

    for symbol, data in cache.items():
        print(f"── {symbol} ──")

        for rsi_lo, rsi_hi in RSI_RANGES:
            for sl_mult in SL_MULTS:
                for tp_mult in TP_MULTS:

                    # 🔥 GRID PRUNING (KLUCZ)
                    if tp_mult < sl_mult:
                        continue

                    rrr = tp_mult / sl_mult
                    if rrr < 1.2:
                        continue

                    for atr_period in ATR_PERIODS:
                        for atr_guard in ATR_GUARDS:

                            r = backtest_combo(
                                data["m1"], data["m5"],
                                rsi_lo, rsi_hi,
                                sl_mult, tp_mult,
                                atr_period, atr_guard
                            )

                            if r:
                                results.append({
                                    "symbol": symbol,
                                    "rsi": f"{rsi_lo}-{rsi_hi}",
                                    "sl_mult": sl_mult,
                                    "tp_mult": tp_mult,
                                    "atr_period": atr_period,
                                    "atr_guard": atr_guard,
                                    **r
                                })

        with open("grid_search_raw.json", "w") as f:
            json.dump(results, f, indent=2)

    df_r = pd.DataFrame(results)

    if df_r.empty:
        print("Brak wyników")
        return

    agg = df_r.groupby(
        ["rsi", "sl_mult", "tp_mult", "atr_period", "atr_guard"]
    ).agg(
        avg_wr=("wr", "mean"),
        avg_pf=("pf", "mean"),
        avg_profit=("profit", "mean"),
        count=("symbol", "count"),
    ).reset_index().sort_values("avg_pf", ascending=False)

    with open("grid_search_agg.json", "w") as f:
        json.dump(agg.to_dict(orient="records"), f, indent=2)

    print("\nGotowe!")


if __name__ == "__main__":
    client = create_client()
    Enter(client)
    market = MarketDataProvider(client)
    run_grid_search(market)