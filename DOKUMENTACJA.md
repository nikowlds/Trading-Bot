# Dokumentacja bota tradingowego (Capital.com CFD)

Dec 13, 2026 · @Niko

Bot uruchamiany co 1–2 minuty skanuje akcje CFD z Europy i USA na Capital.com, wyszukuje sygnał na świecach M5 i otwiera pozycje z poziomami SL i TP przez API.

## Przegląd

Jedno uruchomienie main.py to jeden pełny skan. Bot nie działa jako proces w tle, więc ciągłość zapewnia harmonogram (Task Scheduler co 1–2 minuty).

- Rynki: akcje europejskie (Niemcy, Francja; sesja 08:30–16:15 UTC) i amerykańskie (NYSE/NASDAQ; 13:30–20:00 UTC w czasie letnim).
- Konto i pozycja: rachunek w PLN, domyślnie 50 PLN depozytu na transakcję i dźwignia 5×, czyli 250 PLN wartości nominalnej.
- Strategia: klasa Strategy kieruje symbole do StrategyEU albo StrategyUS. Obie korzystają z trendu H1 (EMA50 vs EMA200), świec M5, RSI, EMA 9/21, ATR i realnego spreadu bid/ask. Przed skanem działa globalny filtr zmienności.
- Sygnał: tryb trendowy (breakout lub pullback) albo tryb range (powrót do środka zakresu).
- Wykonanie: zlecenie rynkowe z SL i TP, limit 10 otwartych pozycji, cooldown 10 minut na symbol, jedna pozycja na symbol.
- Narzędzia badawcze: grid\_search.py testuje kombinacje parametrów na historii, analyze\_grid.py streszcza wyniki.
- Wariant referencyjny SMA 20/50 + filtr RSI (strategia.py, backtest.py) działa na danych dziennych z Yahoo Finance i nie jest częścią bota.

## Architektura i przepływ

Harmonogram uruchamia main.py, który przed skanem sprawdza blokadę newsów i okno sesji. Jeśli któryś warunek zawodzi, przebieg kończy się bez skanu. W przeciwnym razie:

1. Strategy.scan\_all(symbols) pobiera bid/ask dla całej listy jednym zapytaniem (get\_bid\_ask\_bulk) i raz na przebieg liczy stan zmienności rynku (compute\_volatility\_state).
2. Gdy is\_high\_volatility jest prawdą, scan\_all zwraca pustą listę i przebieg kończy się bez zleceń.
3. Dla każdego symbolu Strategy.scan wybiera StrategyEU (symbol w EU\_SYMBOLS) albo StrategyUS (wszystkie pozostałe). Wyjątek w jednym symbolu jest wypisywany i nie przerywa skanu pozostałych.
4. Sygnał trafia do executor.execute, który stosuje kontrole z sekcji „Wykonanie zleceń, ryzyko i limity” i dopiero wtedy składa zlecenie.

Punktem wejścia strategii jest scan\_all. Wywołanie scan(symbol) pojedynczo działa, ale nie korzysta z prefetchu bid/ask ani z filtra zmienności.

Podział odpowiedzialności jest ścisły:

- main.py zna godziny sesji i listy symboli, ale nie zna wskaźników ani API zleceń.
- strategy/\* zna wskaźniki, filtry i parametry z config/data.py, ale nie wysyła zleceń; zależy od indicators/\*, data/market\_data.py i config/symbols.py.
- execution/market.py zna limity, walutę i wielkość pozycji, ale nie ocenia rynku; zależy od risk/\*, models/countacc.py i config/symbols.py.
- Stan między uruchomieniami przechowuje tylko cooldowns.json; bot\_log.txt jest dziennikiem do podglądu.

## Struktura plików

Bot produkcyjny to main.py plus moduły, od których zależy. Pliki ze statusem „narzędzie”, „pomocniczy”, „eksperyment” i „nieużywany” nie biorą udziału w handlu.

| Plik | Co robi | Status |
| --- | --- | --- |
| main.py | Punkt wejścia: blokada newsów, filtry godzin sesji, tworzy klienta, strategię i executor, skanuje listy symboli | używany |
| strategy/strategy.py | Strategy: dyspozytor EU/US, scan\_all z prefetchem bid/ask i filtrem zmienności | używany |
| strategy/strategy\_eu.py | StrategyEU.scan(symbol, vol\_state): skan symbolu europejskiego | używany |
| strategy/strategy\_us.py | StrategyUS.scan(symbol): skan symbolu amerykańskiego z dodatkowymi filtrami (wiek impulsu, pozycja w dniu, kompresja, momentum) | używany |
| strategy/modes.py | trend\_signal (breakout, pullback) i range\_signal (powrót do środka zakresu); zwracają kierunek, SL i TP | używany |
| strategy/volatility\_filter.py | compute\_volatility\_state: globalny stan zmienności, liczony raz na przebieg | używany |
| config/data.py | Config: wszystkie progi i mnożniki strategii | używany |
| config/symbols.py | Listy symboli: GROUP\_A/B/C, EU\_SYMBOLS, TRADEABLE\_USA\_CFD | używany |
| indicators/rsi.py, indicators/atr.py | compute\_rsi, calculate\_atr | używany |
| indicators/trend.py | get\_trend (H1), bars\_since\_last\_impulse, find\_swing\_lows, find\_swing\_highs | używany |
| indicators/structure.py | is\_breakout\_up/down, is\_pullback\_up/down, is\_pullback\_exhausted\_up/down | używany |
| indicators/stops.py | get\_sl\_buy, get\_sl\_sell: poziom SL | używany |
| execution/market.py | MarketExecutor: limity, cooldown, kurs walut, wielkość pozycji, wysłanie zlecenia | używany |
| data/market\_data.py | MarketDataProvider i ResolutionType; historia świec jako DataFrame, get\_bid\_ask\_bulk | używany |
| broker/capital\_client.py | create\_client(): klient capitalcom z danymi z .env (logowanie w konstruktorze) | używany |
| risk/inst.py | Enter(client): zwraca dostępne środki konta | używany |
| risk/balance.py | Dataclass Balans, importowana przez inst.py (nie usuwać) | używany |
| risk/risk\_engine.py | RiskEngine: kill switch i przeliczanie wielkości z ryzyka | częściowo |
| models/countacc.py | count\_positions: liczba otwartych pozycji | używany |
| utils/logger.py | log(): konsola oraz bot\_log.txt | używany |
| grid\_search.py | Test kombinacji parametrów na historii M5, zapis do JSON | narzędzie |
| analyze\_grid.py | Streszcza grid\_search\_raw.json | narzędzie |
| strategia.py | Wariant referencyjny SMA 20/50 + filtr RSI na danych z Yahoo Finance | eksperyment |
| backtest.py | Prosty backtest wariantu SMA/RSI (kapitał 10 000, prowizja 0,1%) | eksperyment |
| closed\_pos.py | Próba pobrania historii aktywności konta | pomocniczy |
| scripts/find\_german\_epics.py | Szukanie epików przez searching\_market | pomocniczy |
| backtest/backtest.py | Stary backtest, zastąpiony przez grid\_search.py | nieużywany |

Nazwa backtest.py powtarza się w dwóch miejscach (eksperyment i stary backtest/backtest.py), a strategia.py brzmi podobnie do strategy/strategy.py. Pliki eksperymentalne warto trzymać w osobnym folderze (np. experiments/).

Pliki bot\_log.txt i cooldowns.json powstają automatycznie w katalogu, z którego uruchamiany jest bot.

## Konfiguracja

### Dane logowania

broker/capital\_client.py czyta z pliku .env (load\_dotenv()) trzy zmienne:

```
CAP_API_KEY=...
CAP_LOGIN=...
CAP_PASSWORD=...
```

Brak hasła kończy się błędem error.null.password przy tworzeniu klienta. Skrypty uruchamia się jako moduły z głównego folderu projektu, bez końcówki .py: python -m main, python -m grid\_search. Wyjątek: strategia.py i backtest.py są samodzielne i uruchamia się je zwykłym python strategia.py (nie korzystają z .env ani z Capital.com).

### Symbole

Symbole definiuje config/symbols.py. Capital.com używa własnych epików, które często różnią się od tickerów giełdowych (np. SAPD zamiast SAP, ADSGN zamiast ADS). Nowy epik znajdziesz przez client.searching\_market("nazwa spółki"); epik bez danych historycznych kończy się komunikatem „Brak danych historycznych” i jest pomijany.

| Zbiór | Liczba | Symbole |
| --- | --- | --- |
| GROUP\_A (Niemcy) | 13 | SAPD, SIE, ALVD, MUV2, VOW3, BASD, BAYN, IFX, DBK, CBK, ADSGN, COND, MRKD |
| GROUP\_B (Niemcy) | 11 | EOAN, VNA, QIA0, MTXDE, ZAL, SRT, BNR, EVK, LHA, ENRUS, SHL |
| GROUP\_C (Francja) | 16 | MCFR, SANFR, BNP, AIRFR, SUP, CSP, OR, RMS, STLAM, MLFR, BN, SGO, DGP, ORAP, GLE, ACAP |
| TRADEABLE\_USA\_CFD | 27 | NCLH, BBWI, ALK, ETSY, CMI, RBLX, ADI, SMCI, CHTR, APD, AXP, BLK, BIIB, MMM, LOW, HOOD, ORCL, ETN, CSCO, C, BAC, UBER, USB, ACHR, RIVN, IONQ, RCL |

EU\_SYMBOLS to suma mnogościowa GROUP\_A | GROUP\_B | GROUP\_C. Ponieważ jest to zbiór, kolejność skanowania symboli europejskich nie jest stała między uruchomieniami.

Dyspozytor Strategy rozróżnia tylko przynależność do EU\_SYMBOLS: symbol z tego zbioru trafia do StrategyEU, każdy inny do StrategyUS. Podział na grupy A/B/C pochodzi z wcześniejszego grid searchu. Z listy europejskiej wykluczono RHM, RWE, KER, RNOFR i TTEF, bo ich średni profit factor w testach był poniżej 1,5.

### Parametry strategii (config/data.py)

Wszystkie progi leżą w klasie Config (importowanej jako C). Wartości edytuje się w pliku; dokumentacja podaje tylko ich znaczenie.

| Parametr | Gdzie działa | Znaczenie |
| --- | --- | --- |
| MIN\_BARS, MAX\_BARS | oba skany | minimalna liczba świec do analizy; liczba świec pobieranych na M5 |
| ATR\_PERIOD, RSI\_PERIOD | oba skany | okresy ATR i RSI |
| EMA\_FAST, EMA\_SLOW | oba skany | okresy średnich EMA na M5 |
| SPREAD\_ATR\_MAX / SPREAD\_ATR\_MAX\_US | EU / US | maksymalny stosunek spreadu do ATR M5 |
| OVEREXTENDED\_MAX / OVEREXTENDED\_MAX\_US | EU / US | maksymalna odległość ceny od EMA wolnej, w ATR |
| RANGE\_RATIO\_TREND, EMA\_STR\_TREND | oba skany | progi uznania rynku za trendujący |
| RANGE\_MIN\_ATR | range\_signal | minimalna szerokość zakresu, w ATR |
| RSI\_RANGE\_SELL, RSI\_RANGE\_BUY | range\_signal | progi RSI dla sprzedaży i kupna w zakresie |
| RSI\_PULLBACK\_LO, RSI\_PULLBACK\_HI | trend\_signal | okno RSI dla pullbacku |
| TARGET\_RRR | trend\_signal, range\_signal | docelowy stosunek TP do SL |
| SL\_BUFFER\_TREND, SL\_BUFFER\_RANGE | trend\_signal, range\_signal | bufor SL w trybie trendowym i range |
| MIN\_TP\_SPREAD\_MULT | kontrole końcowe | minimalna odległość TP od wejścia, jako wielokrotność spreadu |
| MIN\_RRR | kontrole końcowe | minimalny RRR po doliczeniu bid/ask |
| MAX\_BARS\_SINCE\_IMPULSE | tylko US | maksymalny wiek impulsu H1, w świecach |

## Strategia

Każdy wariant skanu ma ten sam kontrakt: scan(symbol) zwraca słownik {symbol, direction, entry, sl, tp, rrr} albo None. Executor korzysta tylko z symbol, direction, entry, sl i tp.

### Dyspozytor i filtr zmienności

Strategy.scan\_all(symbols) robi trzy rzeczy przed skanem symboli:

- pobiera bid/ask dla całej listy jednym zapytaniem (get\_bid\_ask\_bulk) do \_bid\_ask\_cache;
- raz na przebieg liczy stan zmienności rynku (compute\_volatility\_state, około 2 zapytań API);
- gdy is\_high\_volatility jest prawdą, wypisuje komunikat i zwraca pustą listę, więc cała sesja jest pomijana.

Strategy.scan(symbol) deleguje wywołanie: symbole z EU\_SYMBOLS trafiają do StrategyEU.scan(symbol, vol\_state=...), pozostałe do StrategyUS.scan(symbol). StrategyUS nie dostaje stanu zmienności.

### Trend H1

get\_trend(market, symbol) pobiera 200 świec H1 i zwraca parę (trend, df\_h1). Różnica EMA50 i EMA200 względem EMA200 powyżej +0,2% daje "up", poniżej −0,2% daje "down". Przy mniej niż 200 świecach lub różnicy w paśmie ±0,2% funkcja zwraca ("neutral", None). Skan traktuje brak df\_h1 jako brak danych i kończy się dla tego symbolu, więc symbole z neutralnym trendem H1 nie są handlowane, także w trybie range.

Wartości trendu są pisane małymi literami ("up", "down", "neutral"), a każde porównanie w kodzie musi używać tej samej pisowni.

### Kolejność skanu symbolu

Poniższa kolejność wynika z StrategyUS. Kroki oznaczone „tylko US” nie występują w StrategyEU, która poza tym ma ten sam szkielet i używa parametrów bez przyrostka \_US.

1. Trend H1 i ATR(H1). Brak danych lub ATR ≤ 0 kończy skan symbolu.
2. Świece M5 (MAX\_BARS). Cena środkowa to ostatnie zamknięcie.
3. Bid/ask i spread. Bid większy od ask są zamieniane miejscami. Spread ≤ 0 lub powyżej 0,3% ceny odrzuca symbol. Gdy nie ma danych bid/ask, przyjmowane jest ±0,05% ceny środkowej.
4. Wskaźniki: RSI, EMA fast i slow na M5, ema\_diff (fast − slow), ema\_strength (|ema\_diff| / cena), ATR(M5) oraz momentum.
5. Filtr spread/ATR: spread / ATR(M5) powyżej SPREAD\_ATR\_MAX (US: SPREAD\_ATR\_MAX\_US) odrzuca symbol.
6. Filtr overextended: |cena − EMA slow| / ATR powyżej OVEREXTENDED\_MAX (US: OVEREXTENDED\_MAX\_US) odrzuca symbol. Filtr jest dwustronny i nie zależy od kierunku sygnału.
7. Tryb rynku. recent\_high i recent\_low to ekstrema ostatnich 20 świec M5, a range\_ratio = (recent\_high − recent\_low) / ATR. Rynek jest trendujący, gdy range\_ratio > RANGE\_RATIO\_TREND i ema\_strength > EMA\_STR\_TREND.
8. Tylko US, wiek impulsu: bars\_since\_last\_impulse(df\_h1, atr\_h1, threshold=1,5) większe od MAX\_BARS\_SINCE\_IMPULSE odrzuca symbol.
9. Tylko US, pozycja w dniu: ekstrema ostatnich 78 świec M5 (około 6,5 h) dają day\_position = (cena − low) / (high − low). Wartość powyżej 0,9 lub poniżej 0,1 odrzuca symbol, w obu trybach rynku.
10. Tylko US, kompresja po impulsie: zakres 6 ostatnich świec poniżej 40% zakresu świec od −20 do −6 odrzuca symbol.
11. Tylko US, bramka momentum w trybie trendowym: trend up bez momentum 1- i 3-barowego w górę, albo trend down bez momentum w dół, odrzuca symbol.
12. Sygnał: trend\_signal w trybie trendowym, range\_signal w trybie range.
13. Cena wejścia: BUY po ask, SELL po bid. SL i TP są przesuwane o różnicę między ceną wejścia a ceną środkową.
14. Kontrole końcowe (poniżej) i zwrot słownika sygnału z zaokrągleniem do 5 miejsc.

### Momentum

- momentum\_1bar\_up: zamknięcie i high ostatniej świecy wyższe niż poprzedniej. momentum\_1bar\_down: zamknięcie i low niższe.
- momentum\_3bar\_up: zamknięcia i high rosną przez trzy kolejne świece. momentum\_3bar\_down: zamknięcia i low maleją przez trzy kolejne świece.

### Sygnał trendowy (trend\_signal)

Parametr easy decyduje o wymaganiach: easy=False (domyślnie, używane przez US) wymaga zgodności EMA fast/slow z kierunkiem oraz momentum 1-barowego przy breakoucie. easy=True (EU) pomija oba warunki.

- Trend up: najpierw breakout (is\_breakout\_up i momentum, o ile nie easy), potem pullback (is\_pullback\_up w oknie RSI\_PULLBACK\_LO–RSI\_PULLBACK\_HI oraz is\_pullback\_exhausted\_up). Oba dają BUY.
- Trend down: lustrzanie, z is\_breakout\_down, is\_pullback\_down i is\_pullback\_exhausted\_down; wynik to SELL.
- Trend neutral lub brak spełnionego warunku: brak sygnału.
- SL liczy get\_sl\_buy lub get\_sl\_sell z buforem SL\_BUFFER\_TREND, a TP = entry ± TARGET\_RRR × odległość do SL.

### Sygnał w zakresie (range\_signal)

Mean reversion w zakresie z ostatnich 20 świec. Zakres węższy niż RANGE\_MIN\_ATR × ATR nie daje sygnału. Środek zakresu to mid = (recent\_high + recent\_low) / 2.

- SELL: cena powyżej mid, RSI powyżej RSI\_RANGE\_SELL i momentum\_1bar\_down.
- BUY: cena poniżej mid, RSI poniżej RSI\_RANGE\_BUY i momentum\_1bar\_up.
- SL liczy get\_sl\_sell lub get\_sl\_buy z buforem SL\_BUFFER\_RANGE.
- TP wynika z TARGET\_RRR × odległość do SL, ale leży w pasie między środkiem a krawędzią zakresu: nigdy bliżej niż mid i nigdy dalej niż krawędź zakresu z marginesem spreadu (recent\_low + spread dla SELL, recent\_high − spread dla BUY). Dzięki temu RRR jest liczone od realnego SL, a nie od stałego celu w mid.

### Kontrole końcowe

Po sygnale skan odrzuca symbol, gdy zachodzi którykolwiek z warunków:

- odległość TP od wejścia mniejsza niż spread × MIN\_TP\_SPREAD\_MULT;
- odległość SL od wejścia równa 0;
- RRR (odległość TP / odległość SL, liczone od ceny bid/ask) poniżej MIN\_RRR;
- TP lub SL po niewłaściwej stronie ceny wejścia (BUY wymaga TP powyżej i SL poniżej, SELL odwrotnie).

### Funkcje pomocnicze w indicators/trend.py

- bars\_since\_last\_impulse(df\_h1, atr\_h1, threshold=1,5): impuls to największy z dwóch ruchów netto z 3 świec H1 (high z 3 świec minus low sprzed dwóch świec, albo odwrotnie). Funkcja zwraca liczbę świec od ostatniego impulsu większego niż threshold × ATR(H1). Przy mniej niż 10 świecach lub braku impulsu zwraca 999, co przy filtrze US oznacza odrzucenie symbolu. Przy zduplikowanym indeksie czasu get\_loc zwraca slice lub maskę boolowską; maskę trzeba sprowadzić do pozycji przez np.flatnonzero(maska)\[-1\], co wymaga import numpy as np.
- find\_swing\_lows(low, lookback=3) i find\_swing\_highs(high, lookback=3): zwracają pozycje świec będących lokalnym minimum lub maksimum w oknie 2 × lookback + 1. Liczone przez rolling(center=True) w czasie liniowym; w płaskim dołku lub szczycie zwracana jest tylko pierwsza świeca, a pierwsze i ostatnie lookback świec nie są oceniane. Funkcje nie są używane w strategy\_us.py ani w modes.py.

## Wykonanie zleceń, ryzyko i limity

MarketExecutor(client, market, capital\_per\_trade=50, leverage=5) z execution/market.py przyjmuje sygnał ze strategii i wysyła zlecenie. Konstruktor odczytuje dostępne środki, liczbę otwartych pozycji, kursy EUR/PLN i USD/PLN (z single\_market, średnia bid/offer; zapasowo 4,20 i 4,00) oraz plik cooldowns.json.

Metoda execute(trade) sprawdza po kolei i przerywa przy pierwszej przeszkodzie:

1. Dostępne środki poniżej 1000 jednostek waluty konta: blokada („Brak depozytu”). Próg jest wpisany na stałe w kodzie.
2. Co najmniej 10 otwartych pozycji: blokada. Licznik jest odczytywany przy starcie uruchomienia i zwiększany po każdym zleceniu.
3. Cooldown: ten sam symbol nie może być otwarty ponownie przez 10 minut (COOLDOWN\_MINUTES, czas UTC, zapis w cooldowns.json).
4. Kill switch z RiskEngine: blokada, gdy spadek kapitału od szczytu wynosi co najmniej 20%.
5. Jedna pozycja na symbol: porównanie epików z all\_positions(). Jeśli to zapytanie zgłosi wyjątek, bot loguje ostrzeżenie i kontynuuje.
6. SL równy cenie wejścia: blokada.

### Wielkość pozycji

Wartość nominalna to capital\_per\_trade × leverage = 250 PLN. Dla symboli z EU\_SYMBOLS jest przeliczana na EUR kursem EUR/PLN, dla pozostałych na USD kursem USD/PLN, a potem dzielona przez cenę: size = nominal / kurs / entry, zaokrąglone do 4 miejsc. Przykład: kurs 4,20 i cena 25 € dają 59,52 € nominalnie i rozmiar 2,381. Faktyczny depozyt zależy od dźwigni, jaką Capital.com ustawia dla danego instrumentu, więc „depozyt 50 PLN” oznacza założony wkład, a nie gwarancję.

### Zlecenie

client.place\_the\_position(epic, direction, size, stop\_level, profit\_level) wysyła pozycję rynkową; poziomy SL i TP są zaokrąglane do 2 miejsc po przecinku. Odpowiedź REJECTED jest logowana i nie zapisuje cooldownu. Po przyjęciu zlecenia executor zapisuje czas w cooldowns.json i zwiększa licznik pozycji.

### Spread

Sprzedaż otwiera się po bid, a zamknięcie to kupno po ask, więc spread jest kosztem każdej transakcji. Strategia wylicza cenę wejścia z bid/ask (BUY po ask, SELL po bid) i przesuwa SL oraz TP o różnicę względem ceny środkowej, dlatego RRR w sygnale jest liczone już po uwzględnieniu spreadu.

## Dane rynkowe, klient API i logi

### Klient Capital.com

create\_client() zwraca obiekt Client(api\_key, log, pas) z biblioteki capitalcom. Logowanie (POST na /session) dzieje się w konstruktorze, a tokeny CST i X-SECURITY-TOKEN trafiają do obiektu. Przy złym loginie konstruktor tylko wypisuje kod odpowiedzi, a pierwsze kolejne wywołanie kończy się błędem AttributeError: ... no attribute 'cst'. Bot tworzy nowego klienta przy każdym uruchomieniu, więc nie musi odświeżać sesji.

Bot używa metod: historical\_price, all\_accounts, all\_positions, place\_the\_position, single\_market, get\_bid\_ask oraz searching\_market. Skrypty pomocnicze używają także account\_activity\_history i account\_transactions\_history.

### Historia świec

MarketDataProvider.history(symbol, max\_bars, resolution, fr, to) wywołuje historical\_price i zwraca DataFrame z kolumnami open, high, low, close oraz indeksem czasu. Ceny są średnią z bid i ask, więc faktyczna cena sprzedaży jest niższa o pół spreadu. Brak danych daje pusty DataFrame i komunikat „Brak danych historycznych” wypisany przez print, który nie trafia do pliku logu. API zwraca do 1000 świec na żądanie; history\_paginated łączy kilka żądań. Metoda set\_external\_data podmienia dane na zadany DataFrame i służyła staremu backtestowi. Skrypty eksperymentalne (strategia.py, backtest.py) tej warstwy nie używają: biorą dane bezpośrednio z yfinance.

### Bid, ask i spread

Źródła bid/ask w kolejności użycia:

1. Cache wypełniany przez MarketDataProvider.get\_bid\_ask\_bulk(symbols) na początku scan\_all (jedno zapytanie dla całej listy).
2. Zapytanie pojedyncze: client.get\_bid\_ask(symbol) w StrategyUS albo client.searching\_market(epics=symbol) (pola bid i offer) w skanie korzystającym z cache.
3. Zapas przy błędzie lub braku danych: ±0,05% ceny środkowej.

Spread to ask minus bid. Skan odrzuca symbol, gdy spread jest nieprawidłowy, przekracza 0,3% ceny albo jest zbyt duży względem ATR (sekcja „Strategia”).

### Środki i pozycje

- Enter(client) wypisuje „=== Konto: NAZWA ===” dla każdego konta i zwraca available ostatniego konta z listy. Nagłówek pojawia się więc w logach wielokrotnie.
- count\_positions(client) zwraca liczbę pozycji z all\_positions(); przy błędzie API zwraca 0, co wyłącza limit 10 pozycji.

### Logowanie zdarzeń

utils/logger.py udostępnia log(message): zapisuje wiersz \[RRRR-MM-DD GG:MM:SS\] treść (czas lokalny komputera) na konsolę i dopisuje go do bot\_log.txt w UTF-8. main.py, execution/market.py i skany strategii korzystają z log, a część komunikatów (print, w tym wszystkie powody odrzucenia symbolu) trafia tylko na konsolę. Sygnał jest zapisywany w logu w postaci „⚡ SYMBOL KIERUNEK | trend=... | rsi=... | rrr=...”, a skan z cache dopisuje ranging i spread.

## Grid search i analiza wyników

grid\_search.py pobiera raz na symbol 1000 świec M5 (około 10 sesji europejskich lub 13 amerykańskich), wylicza wskaźniki i testuje wszystkie kombinacje parametrów uproszczonej strategii SELL-only: sprzedaż, gdy RSI mieści się w oknie, EMA9 < EMA21 i zamknięcie jest niższe niż na poprzedniej świecy, z ATR powyżej progu atr\_guard. Symbole pochodzą z GROUP\_A | GROUP\_B | GROUP\_C oraz TRADEABLE\_USA\_CFD.

Symulowana logika jest inna niż produkcyjna: grid search nie obejmuje filtra trendu H1, trybu range, breakoutów i pullbacków, filtra zmienności ani filtrów StrategyUS, a TP i SL wyraża wyłącznie przez mnożniki ATR. Wyniki dotyczą więc parametrów SL, TP, RSI i atr\_guard tej uproszczonej strategii, a nie bezpośrednio parametrów z config/data.py.

| Parametr | Europa | USA |
| --- | --- | --- |
| Okno RSI | 35–75, 40–70, 50–65, 45–68 | to samo |
| SL (×ATR) | 1,0 / 1,5 / 2,0 | 1,5 / 2,0 / 2,5 |
| TP (×ATR) | 1,5 / 2,0 / 2,5 | 1,5 / 2,0 / 2,5 |
| atr\_guard | 0,0007 / 0,0009 / 0,0012 / 0,002 | 0,002 / 0,003 / 0,004 |
| Liczba kombinacji na symbol | 144 | 108 |

### Reguły symulacji

Sygnał na świecy i; wejście po zamknięciu świecy i+1; SL = entry + sl·ATR, TP = entry − tp·ATR, a spread 0,1% ceny jest dodany do obu poziomów. Pozycja trwa do 100 świec; brak rozstrzygnięcia liczy się jako zero. Po zamknięciu szukany jest następny sygnał (pozycje się nie nakładają). Kapitał startowy to 1000, ryzyko 2% na transakcję, a zysk z wygranej to ryzyko × RRR. Kombinacje z mniej niż 5 transakcji są odrzucane.

Wyniki trafiają do grid\_search\_raw.json (zapis po każdym symbolu, więc przerwanie nie kasuje postępu) i grid\_search\_agg.json (średnie po parametrach). Najlepszy globalny zestaw z przebiegu na 35 symbolach to RSI 50–65, SL 1,5, TP 1,5, atr\_guard 0,0007, ze średnią skutecznością 68,9% i średnim profit factor 5,37.

### Analiza

analyze\_grid.py czyta plik JSON i drukuje: najlepszą kombinację dla każdego symbolu, najlepsze parametry globalne (tylko zestawy obecne w co najmniej 3 symbolach), symbole słabe (średni PF poniżej 1,5) i rekomendację. Uruchomienie: python -m analyze\_grid \[plik\] \[min\_transakcji\], domyślnie grid\_search\_raw.json i 10 transakcji.

### Jak czytać wyniki

- Najlepsza kombinacja z około 100 jest wybierana po fakcie, więc to z natury wynik zawyżony. Profit factor 12 lub skuteczność 90% przy 10–13 transakcjach to w dużej mierze szum.
- Dane obejmują jeden krótki okres. Symbol, który wygrał w tym oknie, nie musi wygrać w innym.
- Spread jest stały (0,1%), brak poślizgu, ceny są średnimi bid/ask, a profit factor liczony jest w uproszczeniu (wygrane × TP/SL ÷ liczba strat), więc nie równa się dokładnemu wynikowi z profit.
- Test nie obejmuje wariantu SMA/RSI.

## Instalacja i uruchamianie

### Wymagania

Python z pakietami pandas, numpy, requests, python-dotenv oraz biblioteką capitalcom (moduł capitalcom.client\_demo). Klucz API i dane logowania Capital.com trafiają do .env (sekcja „Konfiguracja”). Moduł indicators/trend.py korzysta z pandas, a obsługa zduplikowanego indeksu w bars\_since\_last\_impulse wymaga numpy. Skrypty eksperymentalne (strategia.py, backtest.py) potrzebują dodatkowo yfinance i matplotlib:

```
pip install yfinance pandas numpy matplotlib
python strategia.py   # ostatnie sygnały SMA/RSI
python backtest.py    # ROI + wykres krzywej kapitału
```

### Pierwsze uruchomienie

1. Przejdź do głównego folderu projektu i uzupełnij .env.
2. Uruchom python -m main poza godzinami sesji. Bot się zaloguje, wypisze konto i kursy walut, a potem zapisze „Poza godzinami sesji”. To bezpieczny test logowania i połączenia, bo nie składa zleceń.
3. Uruchom python -m main w godzinach sesji i obserwuj bot\_log.txt: linie \[SIGNAL\] to wykryty sygnał, a 🚀 to wysłane zlecenie.
4. Sprawdź w aplikacji Capital.com, czy pozycja pojawiła się z właściwym SL i TP.

### Praca ciągła

W Harmonogramie zadań Windows skonfiguruj zadanie uruchamiane co 1–2 minuty w dni robocze:

```
Program:        python
Argumenty:      -m main
Uruchom w:      C:\...\trading_bot   (folder z main.py i .env)
```

Harmonogram działa w czasie lokalnym, a filtry bota w UTC, więc okno uruchomień warto ustawić z zapasem; poza sesją bot i tak tylko loguje i kończy.

### Zmiana czasu

Okna sesji w main.py są wpisane na stałe w UTC: Europa 08:30–16:15 (zimowe godziny giełdy w Niemczech i Francji) oraz USA 13:30–20:00 (czas letni na Wall Street). Zimą NYSE/NASDAQ działają 14:30–21:00 UTC, więc od listopada do marca filtr US kończy skan godzinę za wcześnie, a latem filtr EU zaczyna się po otwarciu rynku i trwa po jego zamknięciu. Po każdej zmianie czasu (USA: druga niedziela marca i pierwsza niedziela listopada; Europa: ostatnie niedziele marca i października) trzeba poprawić is\_valid\_time\_eu i is\_valid\_time\_us.

### Blokada newsów

is\_news\_time() kończy cały przebieg (także skan Europy) w oknach 09:45–10:30 UTC i 13:30–14:30 UTC.

### Codzienna obsługa

| Zadanie | Jak |
| --- | --- |
| Dodać symbol | Wpisz epik do właściwej grupy w config/symbols.py (EU) albo do TRADEABLE\_USA\_CFD; epik sprawdź przez client.searching\_market("nazwa") |
| Zmienić parametry strategii | Edytuj klasę Config w config/data.py |
| Zmienić stawkę | Argument capital\_per\_trade w MarketExecutor(...) w main.py |
| Zresetować cooldown | Usuń cooldowns.json; plik odtworzy się sam, a uszkodzony jest usuwany przy starcie |
| Przetestować parametry uproszczonej strategii | python -m grid\_search, potem python -m analyze\_grid |
| Sprawdzić wariant SMA/RSI | python strategia.py, python backtest.py; zmiana aktywa przez TICKER w strategia.py |
| Zobaczyć wyniki transakcji | Aplikacja Capital.com, zakładka Transakcje; endpointy historii w API zwracały puste listy |

## Rejestr zmian (13 grudnia 2026)

Zmiany względem poprzedniej wersji dokumentacji.

| Obszar | Zmiana | Skutek |
| --- | --- | --- |
| strategy/strategy.py | Strategy jest dyspozytorem: symbole z EU\_SYMBOLS trafiają do StrategyEU, pozostałe do StrategyUS. Poprzednia, jednoklasowa wersja ze wszystkimi filtrami w jednym miejscu została zastąpiona. | Osobne progi i filtry dla Europy i USA. |
| scan\_all | Prefetch bid/ask jednym zapytaniem (get\_bid\_ask\_bulk) oraz globalny filtr zmienności liczony raz na przebieg; przy is\_high\_volatility zwracana jest pusta lista. | Mniej zapytań API i brak zleceń przy ekstremalnej zmienności. |
| strategy/strategy\_us.py | Nowe filtry: wiek impulsu H1, pozycja w dniu, kompresja po impulsie, bramka momentum w trybie trendowym. | Mniej wejść w wyczerpanym ruchu i przy ekstremach dnia. |
| strategy/modes.py | trend\_signal dostaje parametr easy (EU: bez wymogu EMA i momentum przy breakoucie, US: z wymogiem). | Różne wymagania dla breakoutu w EU i US. |
| range\_signal | TP nie jest już stałym celem w środku zakresu. Liczony jest z TARGET\_RRR × odległość do SL, a następnie ograniczany do pasa między mid a krawędzią zakresu (z marginesem spreadu). SL jest liczony przed TP. | RRR zależy od realnego SL, więc mniej sygnałów range odpada na kontroli MIN\_RRR. |
| find\_swing\_lows / find\_swing\_highs | Pętla po każdej świecy zastąpiona przez rolling(center=True). W płaskim dołku lub szczycie zwracana jest tylko pierwsza świeca (wcześniej każda). | Czas liniowy zamiast kwadratowego; krótsza lista wyników przy płaskich ekstremach. |
| bars\_since\_last\_impulse | Usunięty błąd „name 'np' is not defined” (brak importu numpy) w obsłudze wyniku get\_loc przy zduplikowanym indeksie. Maskę boolowską należy sprowadzać do pozycji przez np.flatnonzero(maska)\[-1\]. | Skan symbolu nie kończy się już wyjątkiem NameError. |
| Dokumentacja | Usunięto opisy wcześniejszych wersji strategii (SELL-only jako strategii bota, wersje z PARAMS i trendem H1), listę kontrolną oraz opis get\_spread, którego strategia już nie używa. | Dokument opisuje wyłącznie aktualny kod. |

## Ograniczenia i znane problemy

Opis stanu kodu na 13 grudnia 2026, od najważniejszych.

1. Brak serii transakcji na żywo dla obecnej logiki EU/US. Wcześniejsze wersje strategii dały 2 wygrane i −12,86 zł w pierwszych 6 transakcjach (kilka SL padło po 2–3 minutach) oraz 13 wygranych na 32 w wariancie z kierunkiem z trendu H1. Grid search testuje inną, uproszczoną strategię, więc nie potwierdza obecnej.
2. Neutralny trend H1 wyłącza skan symbolu. get\_trend zwraca wtedy df = None, a skan traktuje to jako brak danych, więc tryb range działa tylko przy trendzie up lub down na H1.
3. Kill switch nie działa. RiskEngine ustawia kapitał startowy z Enter(client), ale update\_after\_trade nie jest nigdzie wywoływane, więc kapitał bieżący zawsze równa się szczytowi i blokada nie może zadziałać.
4. Błędy API są cicho ignorowane. count\_positions zwraca 0 przy błędzie (limit 10 przestaje działać), a błąd przy sprawdzaniu pozycji symbolu nie blokuje zlecenia, więc możliwy jest duplikat.
5. StrategyUS nie korzysta z cache bid/ask ani ze stanu zmienności: każdy symbol pyta o bid/ask osobno przez client.get\_bid\_ask, a filtr zmienności działa tylko na poziomie scan\_all (pusta lista przy ekstremalnej zmienności).
6. Zaokrąglenie SL i TP do 2 miejsc jest zbyt grube dla tanich akcji (przy cenie około 10 USD jeden grosz to 0,1% ceny) i może naruszyć minimalny dystans stopu. Odrzucenia widać w logu jako ❌ ... Odrzucono.
7. Okna sesji wymagają ręcznej zmiany przy zmianie czasu. Zimą filtr US kończy się godzinę za wcześnie.
8. Symbol spoza EU\_SYMBOLS trafia do StrategyUS, więc literówka lub brakujący wpis w grupach A/B/C skutkuje skanem z parametrami amerykańskimi.
9. Listy symboli nie uwzględniają wyniku grid searchu. Słabe według niego są: AXP, BAC, C, RBLX, ETN (lista US) oraz EVK i SANFR (grupy B i C), wszystkie ze średnim profit factor poniżej 1,5.
10. Typ konta nie jest potwierdzony. Adres bazowy w pliku biblioteki to api-capital.backend-capital.com, a konta demo Capital.com zwykle mają osobny host demo-api-capital.... Puste historie transakcji w API mogą wynikać z typu konta, ale nie zostało to sprawdzone.
11. Wariant SMA 20/50 + RSI jest nieprzetestowany i niepodłączony do bota: nie ma wyników backtestu, nie zwraca SL/TP/RRR, korzysta z yfinance i świec dziennych, a backtest jest uproszczony (tylko pozycje długie, brak spreadu i SL/TP, wejście po cenie zamknięcia świecy sygnału).
12. Drobne: Enter zwraca saldo ostatniego konta na liście; EU\_SYMBOLS jest zbiorem, więc kolejność skanowania jest losowa; stary backtest/backtest.py nie jest już utrzymywany; find\_swing\_lows i find\_swing\_highs nie mają obecnie wywołań w strategii.
