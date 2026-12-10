from broker.capital_client import create_client
from execution.market import MarketExecutor
from strategy.strategy import Strategy
from data.market_data import MarketDataProvider
from config.symbols import EU_SYMBOLS, TRADEABLE_USA_CFD
from timeout.close_before_session_end import (
    should_close_eu, should_close_us, close_session_positions
)
from datetime import datetime, time,date
from zoneinfo import ZoneInfo
from utils.logger import log
import traceback
from models.countacc import count_positions


ECB_PRESS_CONFERENCE_DATES = {
    date(2026, 4, 30),
    date(2026, 6, 11),
    date(2026, 7, 23),
    date(2026, 9, 10),
    date(2026, 10, 29),
    date(2026, 12, 17),
}

FED_FOMC_DATES = {
    date(2026, 4, 29),
    date(2026, 6, 17),
    date(2026, 7, 29),
    date(2026, 9, 16),
    date(2026, 10, 28),
    date(2026, 12, 9),
}

# Strefy czasowe
EU_TZ = ZoneInfo("Europe/Berlin")        # Frankfurt
US_TZ = ZoneInfo("America/New_York")     # NASDAQ / NYSE


def is_news_time() -> bool:
    """
    Okna newsowe w lokalnych strefach:
    ECB → EU
    US news → New York
    """
    now_eu = datetime.now(EU_TZ)
    now_us = datetime.now(US_TZ)

    # ECB
    is_ecb_day = now_eu.date() in ECB_PRESS_CONFERENCE_DATES
    ecb = is_ecb_day and time(14, 0) <= now_eu.time() <= time(16, 0)

    # FED
    is_fed_day = now_us.date() in FED_FOMC_DATES
    us = is_fed_day and time(14, 0) <= now_us.time() <= time(16, 0)

    return ecb or us

MIN_SESSION_WARMUP_BARS = 12  # 60 minut


def is_valid_time_eu() -> bool:
    """
    Frankfurt (Xetra)
    trading: ~09:00–17:30
    warmup: pierwsze 60 min
    """
    now = datetime.now(EU_TZ)
    hour, minute = now.hour, now.minute

    # przed otwarciem / po zamknięciu
    if hour < 9 or hour > 17:
        return False
    if hour == 17 and minute >= 30:
        return False

    # warmup (09:00–10:15)
    if hour == 9 or (hour == 10 and minute < 15):
        log("⏳ EU: warmup — czekam na czyste dane (do 10:15 lokalnie)")
        return False

    if (hour == 16 and minute < 30) or hour == 17:
        log("⏳ EU: ostatnia godzina sesji — pomijam")
        return False

    return True


def is_valid_time_us() -> bool:
    """
    NASDAQ / NYSE
    trading: 09:30–16:00
    warmup: pierwsze 60 min
    """
    now = datetime.now(US_TZ)
    hour, minute = now.hour, now.minute

    # przed otwarciem / po zamknięciu
    if hour < 9 or hour > 16:
        return False
    if hour == 16 and minute > 0:
        return False

    # przed open (09:00–09:30)
    if hour == 9 and minute < 30:
        return False

    # warmup (09:30–10:45)
    if (hour == 9 and minute >= 30) or (hour == 10 and minute < 45):
        log("⏳ US: warmup — czekam na czyste dane (do 10:30 NY)")
        return False

    if hour == 15 and minute >= 30:
        log("⏳ US: ostatnie 30 min sesji — pomijam")
        return False
    
    return True

def scan_symbols(symbols, executor, strategy, session_name, client):
    log(f"🔎 Skanowanie {session_name} ({len(symbols)} symboli)...")
    trades = strategy.scan_all(symbols)
    for trade in trades:
        try:
            if count_positions(client) >= MAX_POSITIONS:
                log(f"⛔ Limit {MAX_POSITIONS} pozycji — przerywam")
                break
            log(f"[SIGNAL] {trade['symbol']} {trade['direction']} | "
                f"Entry={trade['entry']} SL={trade['sl']} TP={trade['tp']} | "
                f"RRR={trade['rrr']}")
            executor.execute(trade)
        except Exception as e:
            log(f"[ERROR] {trade['symbol']} | {e}")
            log(traceback.format_exc())


MAX_POSITIONS = 20


def main():
    log("=== START BOT ===")

    if is_news_time():
        log("📰 Zablokowany — czas newsów")
        return

    client = create_client()

    if should_close_eu():
        log("⏰ Zbliża się koniec sesji EU — zamykam pozycje EU")
        close_session_positions(client, "EU")

    if should_close_us():
        log("⏰ Zbliża się koniec sesji US — zamykam pozycje US")
        close_session_positions(client, "US")

    if should_close_eu() or should_close_us():
        log("⏰ Okno zamykania — pomijam skanowanie")
        return

    data_provider = MarketDataProvider(client)
    strategy = Strategy(data_provider)
    executor = MarketExecutor(client, data_provider)

    if is_valid_time_eu():
        scan_symbols(EU_SYMBOLS, executor, strategy, "EU", client)
    else:
        log("⏰ Poza godzinami sesji EU")

    if is_valid_time_us():
        scan_symbols(TRADEABLE_USA_CFD, executor, strategy, "US", client)
    else:
        log("⏰ Poza godzinami sesji US")

    log("=== KONIEC SCANU ===")


if __name__ == "__main__":
    main()