from config.monitor import MonitorConfig as M
from utils.logger import log


def close_position(client, pos: dict):
    deal_id = pos["position"].get("dealId")
    epic    = pos["market"].get("epic", "?")
    if not deal_id:
        log(f"⚠️ {epic} | Brak dealId — nie mogę zamknąć")
        return
    try:
        client.close_position(deal_id)
        log(f"✅ Zamknięto {epic} | dealId={deal_id}")
    except Exception as e:
        log(f"❌ Błąd zamykania {epic}: {e}")


def partial_close(client, pos: dict, size: float):
    """
    Partial close przez netting — otwiera przeciwną pozycję o PARTIAL_CLOSE_RATIO rozmiaru.
    Broker netuje: oryginalna pozycja zmniejsza się, zysk z zamkniętej części jest realizowany.
    Działa tylko przy netting mode na koncie (nie hedging).
    """
    from execution.market import DirectionType

    p         = pos["position"]
    m         = pos["market"]
    epic      = m.get("epic", "?")
    direction = p["direction"]

    partial_size    = round(size * M.PARTIAL_CLOSE_RATIO, 4)
    close_direction = DirectionType("SELL" if direction == "BUY" else "BUY")

    log(f"✂️ Partial close {epic} | {direction} → {close_direction.value} "
        f"{partial_size} z {size} ({M.PARTIAL_CLOSE_RATIO:.0%})")

    try:
        response = client.place_the_position(
            epic=epic,
            direction=close_direction,
            size=partial_size,
            stop_level=None,
            profit_level=None,
        )

        if response.get("dealStatus") == "REJECTED":
            reason = response.get("reason", "unknown")
            log(f"❌ Partial close odrzucony {epic} | {reason}")
            return

        remaining = round(size - partial_size, 4)
        log(f"✅ Partial close wykonany {epic} | zamknięto {partial_size} | pozostaje {remaining}")
    except Exception as e:
        log(f"❌ Błąd partial close {epic}: {e}")