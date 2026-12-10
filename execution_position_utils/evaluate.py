from indicators.rsi import compute_rsi
from indicators.atr import calculate_atr
from indicators.structure import is_uptrend_structure, is_downtrend_structure
from data.market_data import ResolutionType
from config.data import Config as C
from config.monitor import MonitorConfig as M
from execution_position_utils.projects import projects_to_sl, projects_to_tp
from execution_position_utils.close import close_position, partial_close
from utils.logger import log
from datetime import datetime, timezone


def evaluate(client, market, pos: dict):
    p         = pos["position"]
    m         = pos["market"]
    epic      = m["epic"]
    direction = p["direction"]
    entry     = float(p["level"])
    upl       = float(p["upl"])
    size      = float(p["size"])
    sl        = float(p.get("stopLevel") or 0)
    tp        = float(p.get("profitLevel") or 0)
    bid       = float(m.get("bid", entry))
    offer     = float(m.get("offer", entry))

    if bid > offer:
        bid, offer = offer, bid

    current_price = bid if direction == "BUY" else offer

    # ── Minimalny wiek ───────────────────────────────────────────────
    open_time = p.get("createdDateUTC") or p.get("createdDate")
    if open_time:
        try:
            created = datetime.fromisoformat(open_time.replace("Z", "+00:00"))
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_minutes = (datetime.now(timezone.utc) - created).total_seconds() / 60
            age_bars    = age_minutes / 5
            if age_bars < M.MIN_POSITION_AGE_BARS:
                log(f"  ⏳ [{epic}] za młoda pozycja ({age_minutes:.0f} min) — pomijam ocenę")
                return
        except Exception:
            pass

    # ── M5 dane ──────────────────────────────────────────────────────
    df = market.history(epic, max_bars=C.MAX_BARS, resolution=ResolutionType.MINUTE_5)
    if df is None or df.empty or len(df) < 20:
        log(f"[{epic}] Monitor: brak danych M5")
        return

    close = df["close"]
    high  = df["high"]
    low   = df["low"]

    rsi_series = compute_rsi(close, C.RSI_PERIOD)
    if rsi_series is None or rsi_series.isnull().all():
        return
    rsi = float(rsi_series.iloc[-1])

    atr = calculate_atr(df, C.ATR_PERIOD)
    if atr <= 0:
        return

    recent_high = float(high.iloc[-20:].max())
    recent_low  = float(low.iloc[-20:].min())
    range_ratio = (recent_high - recent_low) / atr

    tp_dist_total = abs(tp - entry)
    tp_dist_left  = abs(tp - current_price)
    progress = 1.0 - (tp_dist_left / tp_dist_total) if tp_dist_total > 0 else 0.0

    reason, action = _should_close(
        epic, direction, rsi, range_ratio, upl, progress,
        high, low, close, current_price, sl, tp, atr,
        recent_high, recent_low
    )

    if reason:
        log(f"🚪 {epic} {direction} | upl={upl:+.2f} | progress={progress:.0%} | → {reason}")
        if action == "partial":
            partial_close(client, pos, size)
        else:
            close_position(client, pos)
    else:
        if direction == "SELL" and rsi > M.RSI_WARN_OVERBOUGHT:
            log(f"  ⚠️ [{epic}] RSI={rsi:.1f} wykupienie przy SELL — obserwuj")
        elif direction == "BUY" and rsi < M.RSI_WARN_OVERSOLD:
            log(f"  ⚠️ [{epic}] RSI={rsi:.1f} wyprzedanie przy BUY — obserwuj")
        else:
            log(f"  ✅ [{epic}] {direction} | upl={upl:+.2f} | rsi={rsi:.1f} | "
                f"range={range_ratio:.1f} | progress={progress:.0%} — trzymam")


def _should_close(epic, direction, rsi, range_ratio, upl, progress,
                  high, low, close, current_price, sl, tp, atr,
                  recent_high, recent_low) -> tuple[str, str] | tuple[None, None]:

    mom_down = (float(close.iloc[-1]) < float(close.iloc[-2]) <
                float(close.iloc[-3]))
    mom_up   = (float(close.iloc[-1]) > float(close.iloc[-2]) >
                float(close.iloc[-3]))

    tolerance   = atr * M.SR_TOUCH_TOLERANCE_ATR
    last_closes = close.iloc[-(M.SR_REJECTION_MIN_BARS + 1):].values

    # 1. SL Projection
    if sl > 0:
        if projects_to_sl(direction, close, high, low, current_price, sl):
            return (
                f"projekcja SL: struktura+velocity wskazuje uderzenie SL "
                f"| sl={sl:.5f} | current={current_price:.5f} | upl={upl:+.2f}",
                "full"
            )

    # 2. S/R rejection
    if direction == "BUY":
        near_resistance = abs(current_price - recent_high) <= tolerance
        rejection_down  = all(
            last_closes[i] < last_closes[i - 1]
            for i in range(1, len(last_closes))
        )
        if near_resistance and rejection_down:
            action = "partial" if progress >= M.PARTIAL_CLOSE_PROGRESS else "full"
            return (
                f"odbicie od oporu (recent_high={recent_high:.5f}) "
                f"| current={current_price:.5f} | upl={upl:+.2f} | {action}",
                action
            )

    if direction == "SELL":
        near_support = abs(current_price - recent_low) <= tolerance
        rejection_up = all(
            last_closes[i] > last_closes[i - 1]
            for i in range(1, len(last_closes))
        )
        if near_support and rejection_up:
            action = "partial" if progress >= M.PARTIAL_CLOSE_PROGRESS else "full"
            return (
                f"odbicie od wsparcia (recent_low={recent_low:.5f}) "
                f"| current={current_price:.5f} | upl={upl:+.2f} | {action}",
                action
            )

    # 3. TP nieosiągalne
    if tp > 0 and progress < M.PROFIT_PULLBACK_THRESHOLD:
        if projects_to_tp(direction, close, high, low, current_price, tp):
            return (
                f"TP nieosiągalne: struktura+velocity przeciwko pozycji "
                f"| tp={tp:.5f} | current={current_price:.5f} | upl={upl:+.2f}",
                "full"
            )

    # 4. Wyraźne odwrócenie trendu
    if direction == "BUY" and is_downtrend_structure(high, low) and mom_down:
        return f"odwrócenie trendu przeciwko BUY | upl={upl:+.2f}", "full"

    if direction == "SELL" and is_uptrend_structure(high, low) and mom_up:
        return f"odwrócenie trendu przeciwko SELL | upl={upl:+.2f}", "full"

    # 5. Stagnacja + sygnał odwrócenia
    if range_ratio < M.STAGNATION_RANGE_RATIO:
        if direction == "BUY" and rsi < M.STAGNATION_RSI_BUY and mom_down:
            action = "partial" if progress >= M.PARTIAL_CLOSE_PROGRESS else "full"
            return (
                f"stagnacja + odwrócenie BUY "
                f"| range={range_ratio:.1f} ATR | rsi={rsi:.1f} | upl={upl:+.2f} | {action}",
                action
            )
        if direction == "SELL" and rsi > M.STAGNATION_RSI_SELL and mom_up:
            action = "partial" if progress >= M.PARTIAL_CLOSE_PROGRESS else "full"
            return (
                f"stagnacja + odwrócenie SELL "
                f"| range={range_ratio:.1f} ATR | rsi={rsi:.1f} | upl={upl:+.2f} | {action}",
                action
            )

    # 6. Cofanie z profitu
    if progress >= M.PROFIT_PULLBACK_THRESHOLD:
        if direction == "BUY" and rsi > M.PROFIT_PULLBACK_RSI_BUY:
            action = "partial" if progress >= M.PARTIAL_CLOSE_PROGRESS else "full"
            return (
                f"cofanie z profitu | progress={progress:.0%} | rsi={rsi:.1f} | {action}",
                action
            )
        if direction == "SELL" and rsi < M.PROFIT_PULLBACK_RSI_SELL:
            action = "partial" if progress >= M.PARTIAL_CLOSE_PROGRESS else "full"
            return (
                f"cofanie z profitu | progress={progress:.0%} | rsi={rsi:.1f} | {action}",
                action
            )

    return None, None