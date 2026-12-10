from broker.capital_client import create_client
from datetime import datetime, timezone, timedelta
import json


def parse_time(ts):
    if not ts:
        return None

    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def main():
    client = create_client()

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=12)
    #15:34 najnowszy bot
    #15:34 najnowszy bot x2
    print("Pobieranie danych...")

    data = client.account_activity_history(last_period=40000)

    activities = data.get("activities", [])
    print(f"Pobrano: {len(activities)}")

    filtered = []

    for a in activities:
        ts = (
            a.get("date") or
            a.get("timestamp") or
            a.get("time") or
            a.get("createdDate")
        )

        dt = parse_time(ts)

        if not dt:
            continue

        if dt >= cutoff:
            filtered.append(a)

    print(f"Po filtrze (12h): {len(filtered)}")

    # 🔥 zapis do JSON
    with open("historia_transakcji.json", "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=4, ensure_ascii=False)

    print("Zapisano do historia_transakcji.json")


if __name__ == "__main__":
    main()