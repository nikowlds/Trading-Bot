import json
import sys
from collections import defaultdict

DEFAULT_FILE = "grid_search_raw_eu.json"
MIN_TRADES = 5


def load(path):
    with open(path) as f:
        return json.load(f)


# =========================
# DETECT TYPE
# =========================

def detect_type(data):
    if not data:
        return "unknown"

    sample = data[0]

    if "symbol" in sample and "trades" in sample:
        return "raw"

    if "avg_pf" in sample and "count" in sample:
        return "agg"

    return "unknown"


# =========================
# RAW ANALYSIS
# =========================

def analyze_raw(data, min_trades):

    data = [d for d in data if d.get("trades", 0) >= min_trades]

    print(f"\n{'='*60}")
    print(f"RAW MODE | {len(data)} rekordów (min {min_trades} trade'ów)")
    print(f"{'='*60}")

    # ── PER SYMBOL ─────────────────────
    by_symbol = defaultdict(list)
    for d in data:
        by_symbol[d["symbol"]].append(d)

    print(f"\nTOP PER SYMBOL")
    print(f"{'Symbol':<10} {'RSI':<10} {'SL':<5} {'TP':<5} {'ATR':<5} {'T':>4} {'WR':>6} {'PF':>6}")

    best_per_symbol = {}

    for sym, rows in sorted(by_symbol.items()):
        best = max(rows, key=lambda x: x["pf"])
        best_per_symbol[sym] = best

        print(f"{sym:<10} {best['rsi_pullback']:<10} "
              f"{best['sl_buffer']:<5} {best['target_rrr']:<5} {best['atr_period']:<5} "
              f"{best['trades']:>4} {best['wr']:>6.1%} {best['pf']:>6.2f}")

    # ── GLOBAL PARAMS ──────────────────
    agg = defaultdict(lambda: {"pf": [], "wr": [], "profit": [], "count": 0})

    for d in data:
        key = (
            d["rsi_pullback"],
            d["rsi_breakout_max"],
            d["sl_buffer"],
            d["target_rrr"],
            d["atr_period"]
        )

        agg[key]["pf"].append(d["pf"])
        agg[key]["wr"].append(d["wr"])
        agg[key]["profit"].append(d["profit"])
        agg[key]["count"] += 1

    ranked = []
    for key, vals in agg.items():
        if vals["count"] >= 3:
            ranked.append((
                key,
                sum(vals["pf"]) / len(vals["pf"]),
                sum(vals["wr"]) / len(vals["wr"]),
                sum(vals["profit"]) / len(vals["profit"]),
                vals["count"]
            ))

    ranked.sort(key=lambda x: -x[1])

    print(f"\nTOP GLOBAL PARAMS")
    print(f"{'RSI':<10} {'BRK':<5} {'SL':<5} {'TP':<5} {'ATR':<5} {'N':>3} {'WR':>6} {'PF':>6}")

    for key, pf, wr, profit, count in ranked[:15]:
        rsi, brk, sl, tp, atr = key
        print(f"{rsi:<10} {brk:<5} {sl:<5} {tp:<5} {atr:<5} {count:>3} {wr:>6.1%} {pf:>6.2f}")

    # ── WEAK SYMBOLS ───────────────────
    print(f"\nWEAK SYMBOLS (PF < 1.5)")
    for sym, rows in by_symbol.items():
        avg_pf = sum(r["pf"] for r in rows) / len(rows)
        if avg_pf < 1.5:
            print(f"{sym}: {avg_pf:.2f}")

    # ── RECOMMENDATION ────────────────
    if ranked:
        key, pf, wr, profit, count = ranked[0]
        print(f"\nRECOMMENDATION:")
        print(f"{key}")
        print(f"PF={pf:.2f} WR={wr:.1%} symbols={count}")


# =========================
# AGG ANALYSIS
# =========================

def analyze_agg(data):

    print(f"\n{'='*60}")
    print(f"AGG MODE | {len(data)} rekordów")
    print(f"{'='*60}")

    # sort by avg_pf
    data = sorted(data, key=lambda x: -x["avg_pf"])

    print(f"\nTOP PARAMS")
    print(f"{'RSI':<10} {'BRK':<5} {'SL':<5} {'TP':<5} {'ATR':<5} {'N':>3} {'WR':>6} {'PF':>6}")

    for d in data[:20]:
        print(f"{d['rsi_pullback']:<10} {d['rsi_breakout_max']:<5} "
              f"{d['sl_buffer']:<5} {d['target_rrr']:<5} {d['atr_period']:<5} "
              f"{d['count']:>3} {d['avg_wr']:>6.1%} {d['avg_pf']:>6.2f}")

    # rekomendacja
    best = data[0]
    print(f"\nRECOMMENDATION:")
    print(best)


# =========================
# MAIN
# =========================

def analyze(data, min_trades):
    mode = detect_type(data)

    if mode == "raw":
        analyze_raw(data, min_trades)

    elif mode == "agg":
        analyze_agg(data)

    else:
        print("Nieznany format pliku!")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE
    min_t = int(sys.argv[2]) if len(sys.argv) > 2 else MIN_TRADES

    try:
        data = load(path)
        analyze(data, min_t)

    except FileNotFoundError:
        print(f"Nie znaleziono pliku: {path}")
        print("Najpierw uruchom grid search")

