import json
from datetime import datetime


def parse_time(ts):
    return datetime.fromisoformat(ts)

def normalize_ref(ref):
    if not ref:
        return None
    return ref.replace("p_", "").replace("o_", "")

def is_position(a):
    return a.get("type") == "POSITION" and a.get("status") == "ACCEPTED"


def main():
    with open("historia_transakcji.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    positions = [a for a in data if is_position(a)]

    # 🔥 grupujemy po dealId (kluczowe!)
    grouped = {}
    for a in positions:
        deal_id = normalize_ref(a.get("details", {}).get("dealReference"))
        if not deal_id:
            continue
        grouped.setdefault(deal_id, []).append(a)

    results = []

    for deal_id, items in grouped.items():
        if len(items) < 2:
            continue

        # sort po czasie
        items.sort(key=lambda x: parse_time(x["date"]))

        open_pos = None
        close_pos = None

        for item in items:
            direction = item.get("details", {}).get("direction")
            source = item.get("source")

            # 🔥 OTWARCIE
            if open_pos is None and source == "USER":
                open_pos = item
                continue

            # 🔥 ZAMKNIĘCIE (TP / SL / odwrotny trade)
            if open_pos:
                open_dir = open_pos.get("details", {}).get("direction")

                if (
                    source in ["TP", "SL"] or
                    direction != open_dir
                ):
                    close_pos = item
                    break

        if not open_pos or not close_pos:
            continue

        open_time = parse_time(open_pos["date"])
        close_time = parse_time(close_pos["date"])

        duration = (close_time - open_time).total_seconds()

        details = open_pos.get("details", {})
        close_details = close_pos.get("details", {})

        result = {
            "epic": open_pos.get("epic"),
            "currency": details.get("currency"),

            "open_time": open_pos.get("date"),
            "close_time": close_pos.get("date"),
            "duration_seconds": duration,

            "size": details.get("size"),
            "direction": details.get("direction"),
            "open_level": details.get("level"),
            "close_level": close_details.get("level"),

            "closed_by": close_pos.get("source"),
        }

        results.append(result)

    print(f"Zamknięte pozycje: {len(results)}")

    with open("zamkniete_pozycje.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    print("Zapisano do zamkniete_pozycje.json")


if __name__ == "__main__":
    main()