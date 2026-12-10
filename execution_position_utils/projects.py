from indicators.structure import is_uptrend_structure, is_downtrend_structure
from config.monitor import MonitorConfig as M
import numpy as np


def projects_to_sl(direction, close, high, low, current_price, sl) -> bool:
    """
    Zwraca True gdy struktura + velocity wskazują że cena dotrze do SL
    w ciągu M.SL_PROJECTION_BARS świec.
    """
    closes = close.values

    if direction == "BUY":
        structure_against = is_downtrend_structure(high, low)
        adverse_moves = [
            closes[i - 1] - closes[i]
            for i in range(1, min(M.SL_PROJECTION_CONFIRM_BARS + 1, len(closes)))
            if closes[i] < closes[i - 1]
        ]
    else:
        structure_against = is_uptrend_structure(high, low)
        adverse_moves = [
            closes[i] - closes[i - 1]
            for i in range(1, min(M.SL_PROJECTION_CONFIRM_BARS + 1, len(closes)))
            if closes[i] > closes[i - 1]
        ]

    if not structure_against:
        return False
    if len(adverse_moves) < 2:
        return False

    avg_velocity = float(np.mean(adverse_moves))
    if avg_velocity <= 0:
        return False

    dist_to_sl = abs(current_price - sl)
    bars_to_sl = dist_to_sl / avg_velocity
    return bars_to_sl <= M.SL_PROJECTION_BARS


def projects_to_tp(direction, close, high, low, current_price, tp) -> bool:
    """
    Zwraca True gdy TP jest nieosiągalne:
    - struktura jest przeciwko pozycji
    - i velocity w dobrym kierunku jest za wolne żeby dojść do TP
      w rozsądnym czasie (M.SL_PROJECTION_BARS * 3)
    Jeśli struktura sprzyja pozycji — TP jest osiągalne, zwróć False.
    """
    closes = close.values

    if direction == "BUY":
        structure_against = is_downtrend_structure(high, low)
        favorable_moves   = [
            closes[i] - closes[i - 1]
            for i in range(1, min(M.SL_PROJECTION_CONFIRM_BARS + 1, len(closes)))
            if closes[i] > closes[i - 1]
        ]
    else:
        structure_against = is_uptrend_structure(high, low)
        favorable_moves   = [
            closes[i - 1] - closes[i]
            for i in range(1, min(M.SL_PROJECTION_CONFIRM_BARS + 1, len(closes)))
            if closes[i] < closes[i - 1]
        ]

    if not structure_against:
        return False

    if len(favorable_moves) < 2:
        return True

    avg_velocity = float(np.mean(favorable_moves))
    if avg_velocity <= 0:
        return True

    dist_to_tp = abs(current_price - tp)
    bars_to_tp = dist_to_tp / avg_velocity
    return bars_to_tp > M.SL_PROJECTION_BARS * 3