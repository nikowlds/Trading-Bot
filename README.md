# Bot tradingowy Capital.com (CFD, M5)

Jedno uruchomienie `main.py` to jeden pełny skan akcji EU i USA. Bot nie działa w tle, więc uruchamiasz go harmonogramem co 1–2 minuty.

## Wymagania

- Python 3.10+
- Biblioteki:

```
pip install pandas numpy requests python-dotenv
```

- Biblioteka `capitalcom` (moduł `capitalcom.client_demo`), dostępna w projekcie lub zainstalowana w środowisku.
- Tylko dla skryptów eksperymentalnych (`strategia.py`, `backtest.py`):

```
pip install yfinance matplotlib
```

## Co uzupełnić, żeby działało

1. **`.env`** w głównym folderze projektu (obok `main.py`):

```
CAP_API_KEY=twoj_klucz_api
CAP_LOGIN=twoj_login_lub_email
CAP_PASSWORD=twoje_haslo
```

Brak hasła kończy się błędem `error.null.password`. Sprawdź też, czy używasz konta demo czy live (inny host API).

2. **`config/symbols.py`**: listy symboli (`GROUP_A/B/C`, `TRADEABLE_USA_CFD`). Używaj epików Capital.com (np. `SAPD`, `ADSGN`), nie tickerów giełdowych. Epik sprawdzisz przez `client.searching_market("nazwa")`.
3. **`config/data.py`**: progi strategii w klasie `Config` (RSI, EMA, ATR, spread, RRR, SL/TP itd.).
4. **`main.py`**:
   - `capital_per_trade` i `leverage` w `MarketExecutor(...)` (domyślnie 50 PLN i 5×),
   - okna sesji w UTC (`is_valid_time_eu`, `is_valid_time_us`) oraz blokada newsów (`is_news_time`). Po zmianie czasu (marzec, październik/listopad) trzeba je poprawić ręcznie.

## Uruchamianie

Zawsze z głównego folderu projektu, jako moduł, bez `.py`:

```
python -m main
```

Pierwszy test: uruchom poza godzinami sesji. Bot zaloguje się, wypisze konto i kursy walut i zakończy bez składania zleceń. Potem uruchom w godzinach sesji i obserwuj `bot_log.txt`.

### Praca ciągła (Windows, Harmonogram zadań)

```
Program:        python
Argumenty:      -m main
Uruchom w:      C:\...\trading_bot
```

Uruchamiaj co 1–2 minuty w dni robocze. Harmonogram działa w czasie lokalnym, filtry bota w UTC, więc ustaw okno z zapasem; poza sesją bot tylko loguje i kończy.

## Narzędzia

```
python -m grid_search      # test kombinacji parametrów na historii M5 (uproszczona strategia SELL-only)
python -m analyze_grid     # podsumowanie grid_search_raw.json
python strategia.py        # eksperyment SMA 20/50 + RSI (yfinance)
python backtest.py         # backtest eksperymentu SMA/RSI
```

## Pliki tworzone automatycznie

- `bot_log.txt`: dziennik zdarzeń,
- `cooldowns.json`: cooldown 10 minut na symbol (usuń plik, żeby go zresetować).

## Limity i zachowanie

- Maks. 10 otwartych pozycji, jedna pozycja na symbol.
- Zlecenie rynkowe z SL i TP; wielkość = `capital_per_trade × leverage` przeliczone na EUR/USD.
- Przy ekstremalnej zmienności cały przebieg jest pomijany.

Szczegóły strategii i architektury są w dokumentacji bota.
