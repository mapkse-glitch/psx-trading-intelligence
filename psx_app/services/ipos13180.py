"""PSX IPO cards: curated verified IPO list + imported price history.

Opening price shown is the offer/strike price where verified in the
curated list, otherwise the first traded open in imported data, labelled
either way in the payload (``open_basis``). High/low/current come from
equity_ohlcv imported data only; missing symbols stay N/A, never invented.
"""
from psx_app.database.schema import get_connection
from psx_app.services.result_cache import persisted_result
from psx_app.services.ipo_data13180 import IPOS_13180, IPO_COVERAGE_NOTE


class Ipos13180:
    def __init__(self, db_path=None):
        self.db_path = db_path

    @persisted_result
    def report(self):
        symbols = [x["symbol"] for x in IPOS_13180]
        stats = {}
        if symbols:
            ph = ",".join("?" for _ in symbols)
            with get_connection(self.db_path) as c:
                # One aggregate pass: first/last dates, all-time high/low.
                for r in c.execute(
                        "SELECT symbol, MIN(trade_date) first_date,"
                        " MAX(trade_date) last_date, MAX(high) high,"
                        " MIN(CASE WHEN low>0 THEN low END) low"
                        f" FROM equity_ohlcv WHERE symbol IN ({ph})"
                        " AND close>0 GROUP BY symbol", symbols):
                    d = dict(r)
                    stats[d["symbol"]] = d
                # First traded open/close and latest close, batched joins.
                for key, agg in (("first", "MIN"), ("last", "MAX")):
                    for r in c.execute(
                            "SELECT e.symbol, e.trade_date, e.open, e.close"
                            " FROM equity_ohlcv e JOIN (SELECT symbol,"
                            f" {agg}(trade_date) md FROM equity_ohlcv"
                            f" WHERE symbol IN ({ph}) AND close>0"
                            " GROUP BY symbol) m"
                            " ON m.symbol=e.symbol AND m.md=e.trade_date"
                            " WHERE e.close>0", symbols):
                        d = dict(r)
                        s = stats.setdefault(d["symbol"], {})
                        s[key + "_open"] = d["open"]
                        s[key + "_close"] = d["close"]
                        s[key + "_date"] = d["trade_date"]
        rows = []
        for ipo in IPOS_13180:
            s = stats.get(ipo["symbol"], {})
            offer = ipo.get("offer_price")
            first_open = s.get("first_open")
            opening = offer if offer else first_open
            current = s.get("last_close")
            pct = (round((current - opening) / opening * 100, 2)
                   if opening and current else None)
            rows.append({
                **ipo,
                "first_trade_date": s.get("first_date"),
                "opening_price": opening,
                "open_basis": (ipo.get("open_basis")
                               or ("Offer / strike price" if offer
                                   else "First traded open" if first_open
                                   else None)),
                "first_close": s.get("first_close"),
                "high": s.get("high"), "low": s.get("low"),
                "current": current, "current_date": s.get("last_date"),
                "pct_vs_opening": pct,
            })
        rows.sort(key=lambda x: (-x["year"], x["symbol"]))
        years = sorted({x["year"] for x in rows}, reverse=True)
        return {"status": "OK", "rows": rows, "years": years,
                "count": len(rows), "coverage": IPO_COVERAGE_NOTE,
                "as_of": max((x["current_date"] for x in rows
                              if x["current_date"]), default=None)}


def ipos_report(db_path):
    return Ipos13180(db_path).report()
