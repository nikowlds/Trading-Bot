import time
from datetime import datetime
from broker.capital_client import create_client
from data.market_data import MarketDataProvider
from execution.position_monitor import PositionMonitor
from utils.logger import log

# ── Konfiguracja ────────────────────────────────────────────────────
RUN_HOUR_START = 9   # od której
RUN_HOUR_END   = 22  # do której (włącznie)

client      = create_client()
market_data = MarketDataProvider(client)
monitor     = PositionMonitor(client, market_data)

counter = 0
while True:
    try:
        now = datetime.now()
        if not (RUN_HOUR_START <= now.hour < RUN_HOUR_END):
            log(f"🕙 Poza godzinami handlu ({now.strftime('%H:%M')}) — czekam...")
            time.sleep(60)  # sprawdza co minutę czy już czas
            counter = 0
            break

        monitor.run_fast()
        if counter % 60 == 0:
            monitor.run()
        counter += 1

    except Exception as e:
        log(f"⚠️ Runner: {e}")

    time.sleep(1)