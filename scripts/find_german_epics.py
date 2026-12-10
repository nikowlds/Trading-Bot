# scripts/test_eu_data.py
from broker.capital_client import create_client
from data.market_data import MarketDataProvider, ResolutionType

client = create_client()
market = MarketDataProvider(client)

for symbol in ["SAPD", "SIE", "BMW", "DBK", "ALVD"]:
    df = market.history(symbol, max_bars=100, resolution=ResolutionType.MINUTE)
    print(f"{symbol} | rows={len(df)} | empty={df.empty}")
    if not df.empty:
        print(f"  last close={df['close'].iloc[-1]:.2f}")