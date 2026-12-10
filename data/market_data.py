import pandas as pd
from enum import Enum
from datetime import datetime, timezone, timedelta
import time

class ResolutionType(Enum):
    MINUTE = 'MINUTE'
    MINUTE_5 = 'MINUTE_5'
    MINUTE_15 = 'MINUTE_15'
    MINUTE_30 = 'MINUTE_30'
    HOUR = 'HOUR'
    HOUR_4 = 'HOUR_4'
    DAY = 'DAY'
    WEEK = 'WEEK'

class MarketDataProvider:
    def __init__(self, client):
        self.client = client

    def set_external_data(self, symbol, df):
        self.external_data = {symbol: df}

    def history(self, symbol, max_bars=24, resolution=ResolutionType.MINUTE, fr=None, to=None):
        if hasattr(self, "external_data") and symbol in self.external_data:
            return self.external_data[symbol].tail(max_bars)

        data = self.client.historical_price(
            epic=symbol,
            resolution=resolution,
            max=max_bars,
            fr=fr,
            to=to,
        )

        if not data or "prices" not in data or len(data["prices"]) == 0:
            print(f"{symbol} | Brak danych historycznych")
            return pd.DataFrame()

        df = pd.DataFrame(data["prices"])

        for col in ['openPrice', 'closePrice', 'high', 'low']:
            if col in df.columns:
                df[col] = df[col].apply(lambda x: (x['bid'] + x['ask']) / 2 if isinstance(x, dict) else x)

        df['open']  = df.get('openPrice', df.get('open', 0))
        df['close'] = df.get('closePrice', df.get('close', 0))
        df['high']  = df.get('high', df['close'])
        df['low']   = df.get('low', df['close'])

        if 'snapshotTime' in df.columns:
            df.index = pd.to_datetime(df['snapshotTime'])

        df = df[['open', 'high', 'low', 'close']]
        return df

    def history_paginated(self, symbol, total_bars=4000, resolution=ResolutionType.MINUTE_5):
        """
        Pobiera więcej niż 1000 świec przez kilka requestów z paginacją.
        total_bars=4000 × MINUTE_5 = ~2 tygodnie danych
        """
        MINUTES_PER_BAR = {
            ResolutionType.MINUTE:    1,
            ResolutionType.MINUTE_5:  5,
            ResolutionType.MINUTE_15: 15,
            ResolutionType.MINUTE_30: 30,
            ResolutionType.HOUR:      60,
            ResolutionType.HOUR_4:    240,
            ResolutionType.DAY:       1440,
            ResolutionType.WEEK:      10080,
        }

        per_request = 1000
        minutes_per_bar = MINUTES_PER_BAR.get(resolution, 5)
        dfs = []
        to = datetime.now(timezone.utc)
        requests_needed = -(-total_bars // per_request)  # ceiling division

        for i in range(requests_needed):
            fr = to - timedelta(minutes=minutes_per_bar * per_request)
            df = self.history(
                symbol,
                max_bars=per_request,
                resolution=resolution,
                fr=fr.strftime("%Y-%m-%dT%H:%M:%S"),
                to=to.strftime("%Y-%m-%dT%H:%M:%S"),
            )
            if df.empty:
                print(f"{symbol} | Brak danych dla zakresu {fr} - {to}")
                break
            dfs.append(df)
            to = fr

        if not dfs:
            return pd.DataFrame()

        result = pd.concat(reversed(dfs))
        result = result[~result.index.duplicated(keep='first')]
        result = result.sort_index()
        return result.tail(total_bars)
    
    def get_bid_ask_bulk(self, symbols: list) -> dict:
        """
        Pobiera bid/ask dla wielu symboli jednym requestem.
        Zwraca: {"EURUSD": (bid, ask), "GBPUSD": (bid, ask), ...}
        """
        epics_str = ",".join(symbols)
        try:
            data = self.client.searching_market(epics=epics_str)
            result = {}
            for market in data.get("markets", []):
                epic = market.get("epic")
                bid  = market.get("bid")
                offer = market.get("offer")
                if epic and bid is not None and offer is not None:
                    result[epic] = (float(bid), float(offer))
            return result
        except Exception as e:
            print(f"get_bid_ask_bulk error: {e}")
            return {}