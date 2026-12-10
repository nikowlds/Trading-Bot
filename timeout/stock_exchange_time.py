from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

EU_TZ = ZoneInfo("Europe/Berlin")
US_TZ = ZoneInfo("America/New_York")


def minutes_to_close(epic: str) -> float:
    now_utc = datetime.utcnow().replace(tzinfo=ZoneInfo("UTC"))

    # bardzo uproszczone mapowanie (możesz później zrobić lepsze)
    if epic.startswith("US"):
        tz = US_TZ
        close_time = time(16, 0)
    else:
        tz = EU_TZ
        close_time = time(17, 30)

    now_local = now_utc.astimezone(tz)
    close_dt = datetime.combine(now_local.date(), close_time, tzinfo=tz)

    if now_local > close_dt:
        close_dt += timedelta(days=1)

    return (close_dt - now_local).total_seconds() / 60