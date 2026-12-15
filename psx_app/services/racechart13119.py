"""Animated Race Bar Chart (v1.3.119).

Muhammad asked on 15 Dec 2026 for a new Market Explorer tab: an
animated race bar chart with universe options (KSE-100, KSE All,
KSE-30, sector-wise), showing which share grew how many percent
over the years, with a year filter.

Frames are month-end closes, split-adjusted to the latest share
basis; each value is the percentage change from the first frame.
Only symbols with a price at the start of the period race, so the
percentage is always honest.
"""
import math
from collections import defaultdict
from datetime import date, timedelta

from psx_app.database.schema import get_connection
from psx_app.services.market_panels import reference_name
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price

UNIVERSES = ("kse100", "all", "kse30", "sector")


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x) and x > 0


class RaceChart13119:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, universe="kse100", sector=None, years=5):
        universe = universe if universe in UNIVERSES else "kse100"
        years = years if years in (1, 2, 3, 5, 10, 0) else 5
        with get_connection(self.db_path) as c:
            as_of = c.execute(
                "SELECT MAX(trade_date) FROM equity_ohlcv WHERE volume>0"
            ).fetchone()[0]
            if not as_of:
                return {"status": "NO_DATA", "frames": [], "symbols": {}}
            y, m, d = (int(x) for x in as_of.split("-"))
            if years:
                try:
                    start = date(y - years, m, d)
                except ValueError:
                    start = date(y - years, m, 28)
            else:
                start = date(2016, 1, 1)
            start_s = start.isoformat()

            # Membership
            members = {}
            sectors = []
            # Muhammad, 15 Dec 2026: KSE All Share and Sector-wise use
            # the FULL company list, never the selected-companies list.
            # Full list preference matches Heat Map: sector-wise list,
            # then COMP_LIST.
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
            if sel:
                sectors = [r[0] for r in c.execute(
                    "SELECT DISTINCT sector FROM company_reference "
                    "WHERE list_name=? AND sector IS NOT NULL "
                    "AND TRIM(sector)<>'' ORDER BY sector", (sel,))]
            list_name = {"kse100": "KSE100", "kse30": "KSE30"}.get(universe)
            if list_name:
                rows = c.execute(
                    "SELECT symbol, company, sector FROM company_reference "
                    "WHERE list_name=?", (list_name,)).fetchall()
                if not rows and sel:  # fall back to selected list
                    rows = c.execute(
                        "SELECT symbol, company, sector FROM company_reference "
                        "WHERE list_name=?", (sel,)).fetchall()
            elif sel:
                if universe == "sector" and sector and sector != "__ALL__":
                    rows = c.execute(
                        "SELECT symbol, company, sector FROM company_reference "
                        "WHERE list_name=? AND sector=?", (sel, sector)).fetchall()
                else:
                    rows = c.execute(
                        "SELECT symbol, company, sector FROM company_reference "
                        "WHERE list_name=?", (sel,)).fetchall()
            else:
                rows = []
            for r in rows:
                members[r[0]] = {"company": r[1], "sector": r[2]}
            if universe == "sector" and sector and sector != "__ALL__":
                members = {s: v for s, v in members.items()
                           if v["sector"] == sector}
            if universe == "sector" and not sector:
                sector = "__ALL__"
            if not members:
                return {"status": "NO_REFERENCE", "frames": [],
                        "symbols": {}, "sectors": sectors,
                        "universe": universe, "sector": sector,
                        "years": years, "as_of": as_of}

            # Month-end closes (last close of each month) in window,
            # plus the last close on/before start as the base.
            monthly = defaultdict(dict)   # symbol -> {yyyy-mm: (date, close)}
            marks = ",".join("?" for _ in members)
            for r in c.execute(
                    f"SELECT symbol, trade_date, close FROM equity_ohlcv "
                    f"WHERE symbol IN ({marks}) AND close>0 "
                    f"AND trade_date>=? AND trade_date<=? "
                    f"ORDER BY symbol, trade_date",
                    (*members, (start - timedelta(days=45)).isoformat(), as_of)):
                monthly[r[0]][r[1][:7]] = (r[1], r[2])

            months = sorted({mo for s in monthly.values() for mo in s
                             if mo >= start_s[:7]})
            frames = []
            base = {}
            last_seen = {}
            series = defaultdict(dict)
            for mo in months:
                frame_date = None
                values = {}
                for sym, by_month in monthly.items():
                    if mo in by_month:
                        dt, close = by_month[mo]
                        adj = adjust_price(sym, close, dt, as_of)
                        last_seen[sym] = (dt, adj)
                        frame_date = max(frame_date or dt, dt)
                    if sym in last_seen:
                        if sym not in base:
                            # Base = first month-end in the window; a
                            # symbol joining later starts at 0 then.
                            base[sym] = last_seen[sym][1]
                        values[sym] = round(
                            (last_seen[sym][1] / base[sym] - 1) * 100, 2)
                if values:
                    frames.append({"date": frame_date or (mo + "-01"),
                                   "values": values})
            # Keep only symbols still trading near the end (last frame)
            # so delisted names do not freeze mid-race.
            if frames:
                final = frames[-1]["values"]
                keep = {s for s in final
                        if last_seen.get(s, ("",))[0] >=
                        (date(y, m, d) - timedelta(days=45)).isoformat()}
                for fr in frames:
                    fr["values"] = {s: v for s, v in fr["values"].items()
                                    if s in keep}
                members = {s: v for s, v in members.items() if s in keep}
                for s in members:
                    members[s]["final_pct"] = final.get(s)
                    members[s]["base_close"] = round(base[s], 2) if s in base else None
                    members[s]["last_close"] = round(last_seen[s][1], 2)
            return {"status": "OK", "universe": universe, "sector": sector,
                    "years": years, "as_of": as_of, "start": start_s,
                    "sectors": sectors, "symbols": members,
                    "frames": frames}
