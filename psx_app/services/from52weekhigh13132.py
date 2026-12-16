"""From 52 Week High (v1.3.132).

Muhammad asked on 16 Dec 2026 for a new Market Explorer tab,
"From 52 Week High": a table of the top 25 companies that have
declined the most from their 52-week high, taken from ALL
companies (KSE All Share / full company list, never the
selected-companies list), with rank, symbol only, current rate,
52-week high, rupees declined and percentage declined.

52-week high is the highest intraday high of the last 364 days,
split-adjusted to the latest share basis; current rate is the
latest close. Only symbols still trading within 45 days of the
latest market date are ranked, so stale/delisted names whose
price froze far below an old high do not fill the table.
"""
import math
from datetime import date, timedelta

from psx_app.database.schema import get_connection
from psx_app.services.market_panels import reference_name
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x) and x > 0


class From52WeekHigh13132:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, top=25):
        top = top if isinstance(top, int) and 1 <= top <= 100 else 25
        with get_connection(self.db_path) as c:
            as_of = c.execute(
                "SELECT MAX(trade_date) FROM equity_ohlcv WHERE volume>0"
            ).fetchone()[0]
            if not as_of:
                return {"status": "NO_DATA", "rows": []}
            y, m, d = (int(x) for x in as_of.split("-"))
            end = date(y, m, d)
            start = (end - timedelta(days=364)).isoformat()
            fresh_from = (end - timedelta(days=45)).isoformat()

            # FULL company list (Muhammad: all companies, never the
            # selected-companies list). Preference matches Race
            # Chart / Heat Map: sector-wise list, then COMP_LIST.
            sel = None
            try:
                names = [r[0] for r in c.execute(
                    "SELECT DISTINCT list_name FROM company_reference")]

                def _rank(n):
                    k = "".join(ch for ch in n.lower() if ch.isalnum())
                    return (0 if "sectorwise" in k else
                            1 if k == "complist" else 2, n)

                full = [n for n in names if _rank(n)[0] < 2]
                sel = min(full, key=_rank) if full else reference_name(c)
            except Exception:
                sel = None
            members = []
            if sel:
                members = [r[0] for r in c.execute(
                    "SELECT DISTINCT symbol FROM company_reference "
                    "WHERE list_name=?", (sel,))]
            if not members:
                return {"status": "NO_REFERENCE", "rows": [],
                        "as_of": as_of}

            marks = ",".join("?" for _ in members)
            high = {}    # symbol -> (adjusted high, date)
            latest = {}  # symbol -> (date, close)
            for sym, dt, hi, close in c.execute(
                    f"SELECT symbol, trade_date, high, close "
                    f"FROM equity_ohlcv WHERE symbol IN ({marks}) "
                    f"AND trade_date>=? AND trade_date<=? "
                    f"ORDER BY symbol, trade_date",
                    (*members, start, as_of)):
                if _good(hi):
                    adj = adjust_price(sym, hi, dt, as_of)
                    if sym not in high or adj > high[sym][0]:
                        high[sym] = (adj, dt)
                if _good(close):
                    latest[sym] = (dt, close)

            # Rights entitlements (BAPLR1, ZALR, PINLR...) expire
            # towards zero by design and are not companies; drop
            # a symbol ending R/R1/R2 when its base share is listed.
            member_set = set(members)
            def _is_right(sym):
                for suf in ("R1", "R2", "R3", "R"):
                    if sym.endswith(suf) and sym[:-len(suf)] in member_set:
                        return True
                return False

            rows = []
            for sym, (hi, hi_date) in high.items():
                if _is_right(sym):
                    continue
                cur = latest.get(sym)
                if not cur or cur[0] < fresh_from:
                    continue
                current = cur[1]
                decline = hi - current
                if decline <= 0:
                    continue
                rows.append({
                    "symbol": sym,
                    "current": round(current, 2),
                    "high_52w": round(hi, 2),
                    "high_date": hi_date,
                    "decline_rs": round(decline, 2),
                    "decline_pct": round(decline / hi * 100, 2),
                    "last_date": cur[0],
                })
            rows.sort(key=lambda r: (-r["decline_pct"], r["symbol"]))
            # Muhammad, 16 Dec 2026: second table beside the first
            # with KSE-100 index items only, same columns.
            kse100 = {r[0] for r in c.execute(
                "SELECT DISTINCT symbol FROM company_reference "
                "WHERE list_name='KSE100'")}
            rows_kse100 = [dict(r) for r in rows
                           if r["symbol"] in kse100][:top]
            for i, r in enumerate(rows_kse100, 1):
                r["rank"] = i
            rows = rows[:top]
            for i, r in enumerate(rows, 1):
                r["rank"] = i
            return {"status": "OK", "as_of": as_of, "from": start,
                    "universe_count": len(members),
                    "kse100_count": len(kse100), "rows": rows,
                    "rows_kse100": rows_kse100}
