"""Sector Cards (v1.3.109).

Muhammad asked on 13 Dec 2026, with a KPI-card reference image:
a Market Explorer tab with a sector filter and one card per company
in the sector, maximum four cards per row wrapping below (no
scrollbar). Each card: company icon and symbol on top, close rate,
last-day change in rupees with the percentage in brackets (green
with a light green shade when up, red with a light red shade when
down), and a small two-year (2025-2026) line chart.

Icons are designed monogram badges (symbol initials on a
sector-coloured tile) rather than hotlinked company logos, which
break, expire and would need hundreds of third-party URLs.
"""
import math
from collections import defaultdict
from datetime import date, timedelta

from psx_app.database.schema import get_connection
from psx_app.services.market_panels import reference_name
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


class SectorCards13109:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, sector=None):
        with get_connection(self.db_path) as c:
            try:
                name = reference_name(c)
            except Exception:
                name = None
            if not name:
                return {"status": "NO_REFERENCE", "sectors": [], "cards": []}
            # v1.3.177: as_of = newest traded session below (one query less;
            # partial index idx_eq_vol_date serves the sessions scan).
            # v1.3.112 (Muhammad, 14 Dec 2026): do not show cards for
            # symbols that have not traded, are suspended/delisted, or
            # are old names after a rename (e.g. SHEL -> WAFI, DHPL
            # last traded Mar 2026). v1.3.113: a card shows only if
            # the symbol traded within the last 3 market sessions.
            sessions = [r[0] for r in c.execute(
                "SELECT DISTINCT trade_date FROM equity_ohlcv "
                "WHERE volume>0 ORDER BY trade_date DESC LIMIT 3")]
            as_of = sessions[0] if sessions else None
            cutoff = sessions[-1] if sessions else None
            sectors = [dict(r) for r in c.execute(
                "SELECT sector, COUNT(*) AS symbols FROM company_reference cr "
                "WHERE list_name=? AND EXISTS (SELECT 1 FROM equity_ohlcv e "
                "WHERE e.symbol=cr.symbol AND e.close>0 AND e.trade_date>=?) "
                "GROUP BY sector ORDER BY sector", (name, cutoff or "0000-01-01"))]
            if sector is None and sectors:
                sector = sectors[0]["sector"]
            members = [dict(r) for r in c.execute(
                "SELECT symbol, company, sector FROM company_reference "
                "WHERE list_name=? AND sector=? ORDER BY symbol", (name, sector))]
            # v1.3.176 speed: batch latest+history for all members in
            # 2 queries (was 2 per member; remote Aiven round trips made
            # first sector load 10-12s). Output unchanged.
            symbols = [m["symbol"] for m in members]
            latest_by, history_by = {}, {}
            if symbols:
                ph = ",".join("?" for _ in symbols)
                for r in c.execute(
                        "SELECT e.symbol, e.trade_date, e.close, e.pr_close "
                        "FROM equity_ohlcv e JOIN (SELECT symbol, "
                        "MAX(trade_date) AS md FROM equity_ohlcv WHERE "
                        f"symbol IN ({ph}) AND close>0 GROUP BY symbol) m "
                        "ON m.symbol=e.symbol AND m.md=e.trade_date "
                        "WHERE e.close>0", symbols):
                    latest_by[dict(r)["symbol"]] = r
                for r in c.execute(
                        "SELECT symbol, trade_date, close FROM equity_ohlcv "
                        f"WHERE symbol IN ({ph}) AND close>0 "
                        "AND trade_date>='2025-01-01' "
                        "ORDER BY symbol, trade_date", symbols):
                    d = dict(r)
                    history_by.setdefault(d.pop("symbol"), []).append(d)
            cards = []
            for member in members:
                symbol = member["symbol"]
                latest = latest_by.get(symbol)
                history = history_by.get(symbol, [])
                # v1.3.114: split-adjust history to the latest share
                # basis (NATF 5:1 on 14 Dec 2026 would otherwise show
                # about -80% on WoW/MoM/QoQ/YoY and a chart cliff).
                if latest:
                    ref = dict(latest)["trade_date"]
                    for row in history:
                        row["close"] = round(adjust_price(
                            symbol, row["close"], row["trade_date"], ref), 4)
                # Weekly downsample for the small chart: last close of
                # each ISO week, keeping the final point.
                weekly = {}
                for row in history:
                    weekly[row["trade_date"][:4] + "-" + row["trade_date"][5:7]
                           + "-" + str(int(row["trade_date"][8:10]) // 7)] = row
                points = [weekly[k] for k in sorted(weekly)]
                if history and (not points or points[-1]["trade_date"] != history[-1]["trade_date"]):
                    points.append(history[-1])
                card = {"symbol": symbol, "company": member["company"],
                        "sector": member["sector"],
                        "close": None, "change": None, "change_pct": None,
                        "trade_date": None,
                        "history": [[p["trade_date"], p["close"]] for p in points]}
                if latest:
                    latest = dict(latest)
                    card["close"] = latest["close"]
                    card["trade_date"] = latest["trade_date"]
                    if _good(latest.get("pr_close")) and latest["pr_close"] > 0:
                        card["change"] = round(latest["close"] - latest["pr_close"], 2)
                        card["change_pct"] = round(
                            (latest["close"] - latest["pr_close"]) / latest["pr_close"] * 100, 2)
                # v1.3.110 period changes (Muhammad, 13 Dec 2026): Daily /
                # Month to Month / Quarter to Quarter / Year over Year.
                # Base = last close on or before the same date that many
                # months earlier.
                periods = {}
                if card["close"] is not None and card["trade_date"]:
                    y, m, d = (int(x) for x in card["trade_date"].split("-"))
                    # Week over Week (v1.3.111): base = last close on or
                    # before seven days earlier.
                    target = (date(y, m, d) - timedelta(days=7)).isoformat()
                    base = None
                    for row in history:
                        if row["trade_date"] <= target:
                            base = row
                        else:
                            break
                    if base and base["close"] > 0:
                        chg = round(card["close"] - base["close"], 2)
                        periods["week"] = {
                            "change": chg,
                            "change_pct": round(chg / base["close"] * 100, 2),
                            "base_date": base["trade_date"],
                            "base_close": base["close"]}
                    else:
                        periods["week"] = None
                    for key, months in (("month", 1), ("quarter", 3), ("year", 12)):
                        total = y * 12 + (m - 1) - months
                        ty, tm = total // 12, total % 12 + 1
                        try:
                            target = date(ty, tm, d).isoformat()
                        except ValueError:
                            target = date(ty, tm, 28).isoformat()
                        base = None
                        for row in history:
                            if row["trade_date"] <= target:
                                base = row
                            else:
                                break
                        if base and base["close"] > 0:
                            chg = round(card["close"] - base["close"], 2)
                            periods[key] = {
                                "change": chg,
                                "change_pct": round(chg / base["close"] * 100, 2),
                                "base_date": base["trade_date"],
                                "base_close": base["close"]}
                        else:
                            periods[key] = None
                periods["daily"] = ({"change": card["change"],
                                     "change_pct": card["change_pct"],
                                     "base_date": None,
                                     "base_close": (round(card["close"] - card["change"], 2)
                                                    if card["change"] is not None else None)}
                                    if card["change"] is not None else None)
                card["periods"] = periods
                if cutoff and (not card["trade_date"] or card["trade_date"] < cutoff):
                    continue
                cards.append(card)
            return {"status": "OK", "as_of": as_of, "sector": sector,
                    "sectors": sectors, "cards": cards}
