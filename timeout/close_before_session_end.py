from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from config.symbols import EU_SYMBOLS, TRADEABLE_USA_CFD
from utils.logger import log


CLOSE_BEFORE_MINUTES = 15

# Giełdy (strefy czasowe)
EU_TZ = ZoneInfo("Europe/Berlin")        # Frankfurt (Xetra)
US_TZ = ZoneInfo("America/New_York")     # NASDAQ / NYSE


def _minutes_to_market_close(close_time: time, tz: ZoneInfo) -> float:
    """Ile minut do zamknięcia rynku w jego lokalnej strefie."""
    now_utc = datetime.utcnow().replace(tzinfo=ZoneInfo("UTC"))
    now_local = now_utc.astimezone(tz)

    close_dt = datetime.combine(now_local.date(), close_time, tzinfo=tz)

    # jeśli już po zamknięciu → licz dla następnego dnia
    if now_local > close_dt:
        close_dt += timedelta(days=1)

    return (close_dt - now_local).total_seconds() / 60


def should_close_eu() -> bool:
    """
    Frankfurt (Xetra)
    Zamknięcie: 17:30 lokalnie
    """
    minutes = _minutes_to_market_close(time(17, 30), EU_TZ)
    return False
    return 0 < minutes <= CLOSE_BEFORE_MINUTES


def should_close_us() -> bool:
    """
    NASDAQ / NYSE
    Zamknięcie: 16:00 lokalnie (New York)
    """
    minutes = _minutes_to_market_close(time(16, 0), US_TZ)
    return 0 < minutes <= CLOSE_BEFORE_MINUTES


def _get_positions(client) -> list:
    try:
        data = client.all_positions()
        return data.get("positions", [])
    except Exception as e:
        log(f"⚠️ Nie można pobrać pozycji: {e}")
        return []


def _close_position(client, pos: dict):
    deal_id   = pos.get("position", {}).get("dealId")
    epic      = pos.get("market", {}).get("epic", "?")
    direction = pos.get("position", {}).get("direction", "?")
    size      = pos.get("position", {}).get("size", "?")

    if not deal_id:
        log(f"⚠️ {epic} | Brak dealId — pomijam")
        return

    try:
        client.close_position(deal_id)
        log(f"✅ Zamknięto {epic} {direction} size={size} | dealId={deal_id}")
    except Exception as e:
        log(f"❌ Błąd zamykania {epic} ({deal_id}): {e}")


def close_session_positions(client, session: str):
    """
    Zamyka tylko pozycje należące do danej sesji.
    session: "EU" lub "US"
    """
    if session == "EU":
        symbols = EU_SYMBOLS
    elif session == "US":
        symbols = TRADEABLE_USA_CFD
    else:
        log(f"⚠️ Nieznana sesja: {session}")
        return

    positions = _get_positions(client)
    to_close  = [
        p for p in positions
        if p.get("market", {}).get("epic", "") in symbols
    ]

    if not to_close:
        log(f"Brak otwartych pozycji {session} do zamknięcia")
        return

    log(f"🔔 Zamykam {len(to_close)} pozycji {session} — koniec sesji")
    for pos in to_close:
        _close_position(client, pos)

