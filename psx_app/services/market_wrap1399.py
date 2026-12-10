"""Market Wrap: KSE-100 daily performance update (v1.3.99).

Muhammad's reference was the PSX "Market Wrap: KSE-100 Daily
Performance Update" graphic: index Open/High/Low/Close, change in
points and percent, index constituent volume, FYTD/CYTD, and the top
5 pullers & draggers by points contribution. Everything is computed
from the dashboard's own imported data: index_ohlcv for the index
bars and FY/CY baselines, equity_ohlcv for constituent volume, and
the KSE-100 contribution engine for pullers/draggers (which already
reproduces the PSX graphic's points to the paisa).
"""
from datetime import date

from psx_app.database.schema import get_connection
from psx_app.services.kse100_contribution1380 import Kse100Contribution
from psx_app.services.result_cache import persisted_result


def _good(x):
    return isinstance(x, (int, float)) and x == x and abs(x) != float("inf")


class MarketWrap1399:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, on_date=None):
        contrib = Kse100Contribution(self.db_path).report(on_date)
        if contrib.get("status") != "OK":
            return {
                "status": contrib.get("status"),
                "requested": on_date,
                "as_of": contrib.get("as_of"),
                "first": contrib.get("first"),
                "last": contrib.get("last"),
                "supported_from": contrib.get("supported_from"),
                "reason": contrib.get("reason"),
            }
        as_of = contrib["as_of"]
        anchor = date.fromisoformat(as_of)
        fy_baseline = date(anchor.year if anchor.month >= 7 else anchor.year - 1, 6, 30)
        cy_baseline = date(anchor.year - 1, 12, 31)
        symbols = [r["symbol"] for r in contrib.get("rows") or []]
        with get_connection(self.db_path) as c:
            bar = c.execute(
                "SELECT trade_date, pr_close, open, high, low, close "
                "FROM index_ohlcv WHERE trade_date=?", (as_of,)).fetchone()
            bar = dict(bar) if bar else {}
            def close_on_or_before(day):
                row = c.execute(
                    "SELECT trade_date, close FROM index_ohlcv "
                    "WHERE trade_date<=? ORDER BY trade_date DESC LIMIT 1",
                    (day.isoformat(),)).fetchone()
                return dict(row) if row else None
            fy_base = close_on_or_before(fy_baseline)
            cy_base = close_on_or_before(cy_baseline)
            def constituent_volume(day):
                if not day or not symbols:
                    return None
                marks = ",".join("?" for _ in symbols)
                row = c.execute(
                    f"SELECT SUM(volume) AS v FROM equity_ohlcv "
                    f"WHERE trade_date=? AND symbol IN ({marks})",
                    (day, *symbols)).fetchone()
                return float(row["v"]) if row and row["v"] is not None else None
            volume = constituent_volume(as_of)
            prev_volume = constituent_volume((contrib.get("index") or {}).get("prev_date"))
        close = bar.get("close") if _good(bar.get("close")) else None
        idx = contrib.get("index") or {}
        prev_close = idx.get("prev_close")
        change = (close - prev_close) if _good(close) and _good(prev_close) else None
        def pct(base):
            if not _good(close) or not base or not _good(base.get("close")) or not base["close"]:
                return None
            return (close - base["close"]) / base["close"] * 100
        def slim(rows):
            return [{"symbol": r["symbol"], "company": r.get("company"),
                     "sector": r.get("sector"),
                     "contribution": r.get("contribution"),
                     "change_pct": r.get("change_pct")} for r in (rows or [])[:5]]
        return {
            "status": "OK",
            "requested": on_date,
            "as_of": as_of,
            "first": contrib.get("first"),
            "last": contrib.get("last"),
            "supported_from": contrib.get("supported_from"),
            "index": {
                "open": bar.get("open") if _good(bar.get("open")) else None,
                "high": bar.get("high") if _good(bar.get("high")) else None,
                "low": bar.get("low") if _good(bar.get("low")) else None,
                "close": close,
                "prev_close": prev_close,
                "prev_date": idx.get("prev_date"),
                "change": change,
                "change_pct": (change / prev_close * 100)
                              if change is not None and prev_close else None,
            },
            "constituent_volume": volume,
            "constituent_volume_mn": volume / 1e6 if volume is not None else None,
            "prev_constituent_volume_mn": prev_volume / 1e6 if prev_volume is not None else None,
            "constituent_volume_change_pct": ((volume - prev_volume) / prev_volume * 100)
                if volume is not None and prev_volume else None,
            "fytd_points": (close - fy_base["close"])
                           if _good(close) and fy_base and _good(fy_base.get("close")) else None,
            "fytd_pct": pct(fy_base),
            "fytd_base": fy_base,
            "cytd_points": (close - cy_base["close"])
                           if _good(close) and cy_base and _good(cy_base.get("close")) else None,
            "cytd_pct": pct(cy_base),
            "cytd_base": cy_base,
            "pullers": slim(contrib.get("top_gainers")),
            "draggers": slim(contrib.get("top_draggers")),
            "counts": contrib.get("counts"),
            "totals": contrib.get("totals"),
            "composition": contrib.get("composition"),
        }
