class MonitorConfig:

    # ── Minimalny wiek pozycji przed oceną ──────────────────────────
    MIN_POSITION_AGE_BARS      = 6       # 6 × M5 = 30 minut

    # ── SL Projection ───────────────────────────────────────────────
    SL_PROJECTION_BARS         = 10      # max świec do SL żeby zamknąć
    SL_PROJECTION_CONFIRM_BARS = 3       # ile świec velocity liczymy

    # ── S/R Rejection ───────────────────────────────────────────────
    SR_TOUCH_TOLERANCE_ATR     = 0.3     # jak blisko poziomu (w ATR)
    SR_REJECTION_MIN_BARS      = 2       # ile świec odrzucenia

    # ── Stagnacja ───────────────────────────────────────────────────
    STAGNATION_RANGE_RATIO     = 3.0     # range_size / ATR < X → stagnacja
    STAGNATION_RSI_BUY         = 55      # RSI za wysokie przy BUY w stagnacji
    STAGNATION_RSI_SELL        = 45      # RSI za niskie przy SELL w stagnacji

    # ── Cofanie z profitu ───────────────────────────────────────────
    PROFIT_PULLBACK_THRESHOLD  = 0.5     # 50% drogi do TP
    PROFIT_PULLBACK_RSI_BUY    = 62
    PROFIT_PULLBACK_RSI_SELL   = 38

    # ── Partial close ───────────────────────────────────────────────
    PARTIAL_CLOSE_PROGRESS     = 0.6     # od jakiego progresu partial zamiast full
    PARTIAL_CLOSE_RATIO        = 0.6     # jaka część pozycji zostaje zamknięta

    # ── RSI ostrzeżenia (tylko log) ─────────────────────────────────
    RSI_WARN_OVERBOUGHT        = 70
    RSI_WARN_OVERSOLD          = 30