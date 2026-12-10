def count_positions(client) -> int:
    try:
        data = client.all_positions()
        positions = data.get("positions", [])
        return len(positions)
    except Exception as e:
        print(f"❌ Błąd pobierania pozycji: {e}")
        return 0