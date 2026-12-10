from execution_position_utils.evaluate import evaluate
from utils.logger import log
from timeout.stock_exchange_time import minutes_to_close
from config.symbols import EU_SYMBOLS


class PositionMonitor:

    def __init__(self, client, market_data):
        self.client = client
        self.market = market_data

    def run_fast(self):
        """Co sekundę — tylko bid/ask vs SL, bez historii M5."""
        try:
            data      = self.client.all_positions()
            positions = data.get("positions", [])
            log("Udana próba run_fast")
        except Exception as e:
            log(f"⚠️ PositionMonitor.run_fast: {e}")
            return

        for pos in positions:
            try:
                p         = pos["position"]
                m         = pos["market"]
                epic      = m["epic"]
                direction = p["direction"]
                entry     = float(p["level"])
                sl        = float(p.get("stopLevel") or 0)
                bid       = float(m.get("bid", entry))
                offer     = float(m.get("offer", entry))

                if sl <= 0:
                    continue

                if bid > offer:
                    bid, offer = offer, bid

                current  = bid if direction == "BUY" else offer
                sl_dist  = abs(entry - sl)
                if sl_dist <= 0:
                    continue

                dist_to_sl   = abs(current - sl)
                sl_proximity = dist_to_sl / sl_dist

                if sl_proximity < 0.2:
                    log(f"  ⚠️ [{epic}] {direction} blisko SL "
                        f"| current={current:.5f} | sl={sl:.5f} "
                        f"| pozostało {sl_proximity*100:.1f}% dystansu")

                # EU — pozycja dzienna, nie zamykamy przed końcem sesji
                if epic in EU_SYMBOLS:
                    continue

                tp   = float(p.get("limitLevel") or 0)
                mins = minutes_to_close(epic)

                if mins <= 60:
                    if self._reached_half_tp(entry, tp, current, direction):
                        deal_id = p.get("dealId")
                        log(f"⏳ [{epic}] <1h do close + 50% TP → zamykam "
                            f"| current={current:.5f}")
                        try:
                            self.client.close_position(deal_id)
                        except Exception as e:
                            log(f"❌ Close error [{epic}]: {e}")

            except Exception as e:
                epic = pos.get("market", {}).get("epic", "?")
                log(f"⚠️ run_fast [{epic}]: {e}")

    def run(self):
        try:
            data      = self.client.all_positions()
            positions = data.get("positions", [])
        except Exception as e:
            log(f"⚠️ PositionMonitor: nie można pobrać pozycji: {e}")
            return

        if not positions:
            return

        log(f"🔍 PositionMonitor: sprawdzam {len(positions)} pozycji")
        for pos in positions:
            try:
                epic = pos.get("market", {}).get("epic", "?")

                # EU — pozycja dzienna, monitor scalpingowy nie ma sensu
                if epic in EU_SYMBOLS:
                    log(f"  ⏭️ [{epic}] EU pozycja dzienna — pomijam monitor")
                    continue

                evaluate(self.client, self.market, pos)
            except Exception as e:
                epic = pos.get("market", {}).get("epic", "?")
                log(f"⚠️ Monitor [{epic}]: {e}")

    @staticmethod
    def _reached_half_tp(entry, tp, current, direction):
        if not tp:
            return False
        tp_dist = abs(tp - entry)
        if tp_dist == 0:
            return False
        progress = abs(current - entry) / tp_dist
        return progress >= 0.2