from strategy.strategy_eu import StrategyEU
from strategy.strategy_us import StrategyUS
from strategy.volatility_filter import compute_volatility_state
from config.symbols import EU_SYMBOLS


class Strategy:

    def __init__(self, market_data):
        self.market          = market_data
        self._eu             = StrategyEU(market_data)
        self._us             = StrategyUS(market_data)
        self._bid_ask_cache: dict = {}
        self._vol_state      = None  # obliczany raz per scan_all()

    def scan_all(self, symbols: list) -> list:
        self._bid_ask_cache = self.market.get_bid_ask_bulk(symbols)

        # ===== FILTR ZMIENNOŚCI — 1 wywołanie, ~2 requesty API =====
        self._vol_state = compute_volatility_state(self.market)

        if self._vol_state.is_high_volatility:
            print("[Strategy] 🚫 Ekstremalnie wysoka zmienność — pomijam całą sesję")
            return []

        results = []
        for symbol in symbols:
            try:
                result = self.scan(symbol)
                if result:
                    results.append(result)
            except Exception as e:
                print(f"[{symbol}] scan error: {e}")
        return results

    def scan(self, symbol: str):
        if symbol in EU_SYMBOLS:
            return self._eu.scan(symbol, vol_state=self._vol_state)
        return self._us.scan(symbol)