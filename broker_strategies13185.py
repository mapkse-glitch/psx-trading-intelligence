"""2027 Broker Strategies tab: curated broker reports + live current close.

Current price = latest imported equity_ohlcv close (batched, one query);
upside % vs broker target computed here; missing stays N/A.
"""
from psx_app.database.schema import get_connection
from psx_app.services.result_cache import persisted_result
from psx_app.services.broker_strategy2027_data13185 import (
    BROKERS_13185, COVERAGE_NOTE_13185, KSE100_REF_13185)


class BrokerStrategies13185:
    def __init__(self, db_path=None):
        self.db_path = db_path

    @persisted_result
    def report(self):
        symbols = sorted({p["symbol"] for b in BROKERS_13185
                          for p in b["picks"]} |
                         {s for b in BROKERS_13185 for s in b["alpha"]})
        current = {}
        if symbols:
            ph = ",".join("?" for _ in symbols)
            with get_connection(self.db_path) as c:
                for r in c.execute(
                        "SELECT e.symbol, e.trade_date, e.close"
                        " FROM equity_ohlcv e JOIN (SELECT symbol,"
                        " MAX(trade_date) md FROM equity_ohlcv"
                        f" WHERE symbol IN ({ph}) AND close>0"
                        " GROUP BY symbol) m"
                        " ON m.symbol=e.symbol AND m.md=e.trade_date"
                        " WHERE e.close>0", symbols):
                    d = dict(r)
                    current[d["symbol"]] = (d["close"], d["trade_date"])
        ref = KSE100_REF_13185["level"]
        brokers = []
        for b in BROKERS_13185:
            picks = []
            for p in b["picks"]:
                cur, cur_date = current.get(p["symbol"], (None, None))
                tgt = p.get("target")
                picks.append({**p, "current": cur, "current_date": cur_date,
                              "upside_pct": (round((tgt - cur) / cur * 100, 2)
                                             if tgt and cur else None)})
            picks.sort(key=lambda x: (x["upside_pct"] is None,
                                      -(x["upside_pct"] or 0)))
            brokers.append({**b, "picks": picks,
                            "index_upside_pct": (
                                round((b["index_target"] - ref) / ref * 100, 2)
                                if b.get("index_target") else None)})
        return {"status": "OK", "brokers": brokers,
                "kse100_ref": KSE100_REF_13185,
                "coverage": COVERAGE_NOTE_13185,
                "as_of": max((d for _, d in current.values() if d),
                             default=None)}


def broker_strategies_report(db_path):
    return BrokerStrategies13185(db_path).report()
