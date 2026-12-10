import finnhub
import json
from datetime import datetime, timezone, timedelta
from utils.logger import log
from dotenv import load_dotenv
import os

load_dotenv()
_finnhub_client = finnhub.Client(api_key=os.getenv("FINNHUB_API_KEY"))

_cache: list[datetime] = []
_cache_expires: datetime | None = None


def _get_high_impact_events() -> list[datetime]:
    """Pobiera wysokowpływowe eventy ekonomiczne na dziś — cache na 1h."""
    global _cache, _cache_expires

    now = datetime.now(timezone.utc)

    if _cache_expires and now < _cache_expires:
        return _cache

    today = now.date()
    try:
        data = _finnhub_client.calendar_economic()
        print(json.dumps(data, indent=2)[:1000])  # usuń po weryfikacji
        events = data.get("economicCalendar", [])
        result = []
        for e in events:
            if e.get("impact") != "high":
                continue
            event_date = e.get("time", "")[:10]
            if event_date != str(today):
                continue
            try:
                dt = datetime.fromisoformat(e["time"]).replace(tzinfo=timezone.utc)
                result.append(dt)
            except (ValueError, KeyError):
                continue

        _cache = result
        _cache_expires = now + timedelta(hours=1)
        log(f"📅 Finnhub: załadowano {len(_cache)} eventów high-impact, cache do {_cache_expires.strftime('%H:%M')} UTC")
        return _cache

    except Exception as ex:
        log(f"⚠️ Finnhub calendar error: {ex}")
        _cache_expires = now + timedelta(minutes=10)
        return _cache


def is_news_time(buffer_minutes: int = 30) -> bool:
    now = datetime.now(timezone.utc)
    events = _get_high_impact_events()

    if not events:
        log("⚠️ Brak eventów z Finnhub — fallback: blokada 14:00-14:30 UTC")
        fallback_start = now.replace(hour=14, minute=0,  second=0, microsecond=0)
        fallback_end   = now.replace(hour=14, minute=30, second=0, microsecond=0)
        return fallback_start <= now <= fallback_end

    buffer = timedelta(minutes=buffer_minutes)
    for event_time in events:
        if (event_time - buffer) <= now <= (event_time + buffer):
            log(f"📰 News block — event o {event_time.strftime('%H:%M')} UTC")
            return True

    return False