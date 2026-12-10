from enum import Enum
from risk.inst import Enter
from models.countacc import count_positions
from config.symbols import EU_SYMBOLS
from datetime import datetime, timezone, timedelta
from utils.logger import log
from config.data import Config as C
import json
import os

COOLDOWN_FILE = "cooldowns.json"
COOLDOWN_MINUTES = 30


class DirectionType(Enum):
    BUY = 'BUY'
    SELL = 'SELL'


class MarketExecutor:
    def __init__(self, client, market, capital_per_trade=32, leverage=5):
        self.client = client
        self.market = market
        self.trades_open = count_positions(client)
        self.capital_per_trade = capital_per_trade
        self.leverage = leverage
        self.eur_pln = self._get_eur_pln()
        self.usd_pln = self._get_usd_pln()
        self._load_cooldowns()

    def _get_eur_pln(self) -> float:
        try:
            data = self.client.single_market("EURPLN")
            bid = data["snapshot"]["bid"]
            ask = data["snapshot"]["offer"]
            mid = (bid + ask) / 2
            log(f"💱 EUR/PLN: {mid:.4f}")
            return mid
        except Exception as e:
            log(f"⚠️ Nie można pobrać EUR/PLN, używam 4.20: {e}")
            return 4.20

    def _get_usd_pln(self) -> float:
        try:
            data = self.client.single_market("USDPLN")
            bid = data["snapshot"]["bid"]
            ask = data["snapshot"]["offer"]
            mid = (bid + ask) / 2
            log(f"💱 USD/PLN: {mid:.4f}")
            return mid
        except Exception as e:
            log(f"⚠️ Nie można pobrać USD/PLN, używam 4.00: {e}")
            return 4.00

    def _load_cooldowns(self):
        if os.path.exists(COOLDOWN_FILE):
            try:
                with open(COOLDOWN_FILE, "r") as f:
                    raw = json.load(f)
                self.last_traded = {
                    k: datetime.fromisoformat(v).replace(tzinfo=timezone.utc)
                    for k, v in raw.items()
                }
            except (json.JSONDecodeError, ValueError):
                self.last_traded = {}
                os.remove(COOLDOWN_FILE)
        else:
            self.last_traded = {}

    def _save_cooldowns(self):
        with open(COOLDOWN_FILE, "w") as f:
            json.dump({k: v.isoformat() for k, v in self.last_traded.items()}, f)

    def _get_position_size(self, symbol, entry_price):
        nominal_pln = self.capital_per_trade * self.leverage

        if symbol in EU_SYMBOLS:
            nominal_eur = nominal_pln / self.eur_pln
            size = nominal_eur / entry_price
        else:
            nominal_usd = nominal_pln / self.usd_pln
            size = nominal_usd / entry_price

        return round(size, 4)

    def execute(self, trade: dict):
        symbol = trade['symbol']
        available = Enter(self.client)

        if available < C.MIN_AVAILABLE_CAPITAL:
            log(f"⛔ Brak depozytu | Dostępne: {available:.2f}")
            return

        if self.trades_open >= 20:
            log("⛔ Limit 20 trade'ów otwartych")
            return

        now = datetime.now(timezone.utc)
        last = self.last_traded.get(symbol)
        if last and (now - last) < timedelta(minutes=COOLDOWN_MINUTES):
            remaining = int((timedelta(minutes=COOLDOWN_MINUTES) - (now - last)).total_seconds() / 60)
            log(f"⏳ {symbol} | Cooldown {remaining} min")
            return

        try:
            data = self.client.all_positions()
            open_epics = [p.get("market", {}).get("epic", "") for p in data.get("positions", [])]
            if symbol in open_epics:
                log(f"⛔ {symbol} | Już otwarta pozycja")
                return
        except Exception as e:
            log(f"⚠️ {symbol} | Nie można sprawdzić pozycji: {e}")

        entry_price = float(trade['entry'])
        sl_distance = abs(entry_price - trade['sl'])

        if sl_distance <= 0:
            log(f"⛔ {symbol} | Nieprawidłowy SL")
            return

        size = self._get_position_size(symbol, entry_price)

        if size <= 0:
            log(f"⛔ {symbol} | Size=0")
            return

        currency = "EUR" if symbol in EU_SYMBOLS else "USD"
        nominal = size * entry_price
        log(f"🚀 {symbol} {trade['direction']} | Size={size} | Entry={entry_price:.2f} {currency} | Nominal={nominal:.2f} {currency} | Depozyt={self.capital_per_trade} PLN")

        response = self.client.place_the_position(
            epic=symbol,
            direction=DirectionType(trade['direction']),
            size=size,
            stop_level=round(trade['sl'], 2),
            profit_level=round(trade['tp'], 2),
        )

        NON_COOLDOWN_REASONS = {
            "MARKET_NOT_AVAILABLE",
            "SHORT_SELL_NOT_AVAILABLE", 
            "INSTRUMENT_NOT_TRADEABLE",
            "MARKET_CLOSED",
        }
        
        if response.get('dealStatus') == 'REJECTED':
            reason = response.get('reason', 'unknown')
            log(f"❌ {symbol} | Odrzucono: {reason} | Response: {response}")
            if reason in NON_COOLDOWN_REASONS:
                return  # nie zapisuj cooldownu
            return

        self.last_traded[symbol] = now
        self._save_cooldowns()
        self.trades_open += 1