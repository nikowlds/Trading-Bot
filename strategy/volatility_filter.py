from data.market_data import ResolutionType
from indicators.atr import calculate_atr


# Indeksy do sprawdzenia zmienności EU
EU_INDICES = ["STXE", "DE30"]  # STOXX600, DAX — dostosuj epiki do Capital.com

# Próg dzienny: jeśli ruch (high-low) > X * ATR(20) → rynek zbyt zmienny
VOLATILITY_ATR_THRESHOLD = 1.8  # powyżej 1.8x normalnej zmienności = blokada
# Próg kierunkowy: jeśli dzienna świeca > X% → silny trend makro → blokada range
DAILY_MOVE_BLOCK_PCT = 0.012    # 1.2% ruchu dziennego blokuje tryb range


class VolatilityState:
    """
    Obliczana raz na uruchomienie scan_all().
    Przechowuje stan rynku dla całej sesji skanowania.
    """

    def __init__(self):
        self.is_high_volatility: bool  = False   # całkowita blokada
        self.is_trending_day: bool     = False   # blokada tylko trybu range
        self.daily_move_pct: float     = 0.0
        self.volatility_ratio: float   = 0.0
        self.atr_multiplier: float     = 1.0     # mnożnik SL dla strategii

    def __repr__(self):
        return (
            f"VolatilityState(high_vol={self.is_high_volatility}, "
            f"trending={self.is_trending_day}, "
            f"move={self.daily_move_pct:.2%}, "
            f"atr_mult={self.atr_multiplier:.2f})"
        )


def compute_volatility_state(market) -> VolatilityState:
    """
    Pobiera dane dzienny dla EU_INDICES i oblicza stan zmienności.
    Wywołuj raz na początku scan_all().
    """
    state = VolatilityState()

    ratios = []
    moves  = []

    for epic in EU_INDICES:
        try:
            df = market.history(epic, max_bars=30, resolution=ResolutionType.DAY)
            if df is None or df.empty or len(df) < 5:
                print(f"[VolFilter] Brak danych dla {epic}")
                continue

            close = df["close"]
            high  = df["high"]
            low   = df["low"]

            # Dzienny ruch jako % ceny
            today_high  = float(high.iloc[-1])
            today_low   = float(low.iloc[-1])
            today_close = float(close.iloc[-1])
            daily_move  = (today_high - today_low) / today_close
            moves.append(daily_move)

            # ATR(20) dzienny jako miara normalnej zmienności
            atr = calculate_atr(df, period=20)
            if atr > 0:
                range_today = today_high - today_low
                ratio = range_today / atr
                ratios.append(ratio)

        except Exception as e:
            print(f"[VolFilter] Błąd dla {epic}: {e}")
            continue

    if not ratios and not moves:
        # Brak danych — bezpieczny fallback, trading dozwolony
        print("[VolFilter] Brak danych indeksowych — filtr wyłączony")
        return state

    avg_ratio = sum(ratios) / len(ratios) if ratios else 0.0
    avg_move  = sum(moves)  / len(moves)  if moves  else 0.0

    state.daily_move_pct    = avg_move
    state.volatility_ratio  = avg_ratio

    # Czy to dzień z silnym trendem makro (blokuje range)
    if avg_move > DAILY_MOVE_BLOCK_PCT:
        state.is_trending_day = True
        print(f"[VolFilter] ⚠️  Trending day: ruch={avg_move:.2%} > {DAILY_MOVE_BLOCK_PCT:.2%}")

    # Czy zmienność ekstremalnie wysoka (blokuje wszystko)
    if avg_ratio > VOLATILITY_ATR_THRESHOLD:
        state.is_high_volatility = True
        print(f"[VolFilter] 🚫 High volatility: ratio={avg_ratio:.2f} > {VOLATILITY_ATR_THRESHOLD}")

    # Mnożnik SL: liniowo skalowany od 1.0 do 1.6 wraz ze wzrostem zmienności
    state.atr_multiplier = min(1.0 + max(0.0, avg_ratio - 1.0) * 0.3, 1.6)

    print(f"[VolFilter] {state}")
    return state