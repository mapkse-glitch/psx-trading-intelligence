"""Top 10 Gainers & Losers 3D bars (v1.3.191, Muhammad 27 Dec 2026).

Market Explorer tab: colorful descending bars, top 10 gainers and
top 10 losers by % move for DoD / WoW / MoM / QoQ / YoY / Specific Period, with a
sector filter. Definitions:
  DoD  latest close vs previous trading day close
  WoW  vs close 7 calendar days earlier (nearest trading day on/before)
  MoM  1 calendar month earlier, QoQ 3 months, YoY 12 months
  Specific: end close vs start close (nearest trading days on/before)
Start closes are split-adjusted to the end-date share basis
(split_adjust dataset). Universe = full sector-wise company list.
"""
import calendar
import math
from datetime import date, timedelta

from psx_app.database.schema import get_connection
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price

PERIODS = ("dod", "wow", "mom", "qoq", "yoy", "specific")
DEFINITIONS = {
    "dod": "DoD: latest close vs previous trading day close.",
    "wow": "WoW: latest close vs close 7 calendar days earlier "
           "(nearest trading day on/before).",
    "mom": "MoM: latest close vs close 1 calendar month earlier "
           "(nearest trading day on/before).",
    "qoq": "QoQ: latest close vs close 3 calendar months earlier "
           "(nearest trading day on/before).",
    "yoy": "YoY: latest close vs close 12 calendar months earlier "
           "(nearest trading day on/before).",
    "specific": "Specific Period: end close vs start close "
                "(nearest trading days on/before the dates chosen).",
}


def _months_before(d, months):
    y = d.year - (months - d.month + 11) // 12 if months >= d.month else d.year
    m = d.month - months
    while m <= 0:
        m += 12
        y -= 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


def _parse(s):
    y, m, d = (int(x) for x in str(s).split("-"))
    return date(y, m, d)


class Top30Bars13186:
    def __init__(self, db_path=None):
        self.db_path = db_path

    @persisted_result
    def report(self, period="dod", sector="ALL", start=None, end=None):
        period = str(period or "dod").lower()
        if period not in PERIODS:
            raise ValueError("period must be one of " + "/".join(PERIODS))
        sector = str(sector or "ALL").strip() or "ALL"
        with get_connection(self.db_path) as c:
            as_of = c.execute(
                "SELECT MAX(trade_date) FROM equity_ohlcv WHERE volume>0"
            ).fetchone()[0]
            if not as_of:
                return {"status": "NO_DATA", "rows": [], "gainers": [], "losers": [], "sectors": []}
            latest = _parse(as_of)
            if period == "specific":
                if not start or not end:
                    raise ValueError("specific period needs start and end")
                end_target = min(_parse(end), latest)
                start_target = _parse(start)
                if start_target >= end_target:
                    raise ValueError("start date must be before end date")
            else:
                end_target = latest
                start_target = {
                    "dod": None,  # resolved below: previous trading day
                    "wow": latest - timedelta(days=7),
                    "mom": _months_before(latest, 1),
                    "qoq": _months_before(latest, 3),
                    "yoy": _months_before(latest, 12),
                }[period]
                if period == "dod":
                    prev = c.execute(
                        "SELECT MAX(trade_date) FROM equity_ohlcv "
                        "WHERE volume>0 AND trade_date<?", (as_of,)
                    ).fetchone()[0]
                    if not prev:
                        return {"status": "NO_DATA", "rows": [], "gainers": [],
                                "losers": [], "sectors": []}
                    start_target = _parse(prev)

            # Full company list (sector-wise preferred, never selected).
            names = [r[0] for r in c.execute(
                "SELECT DISTINCT list_name FROM company_reference")]

            def _rank(n):
                k = "".join(ch for ch in n.lower() if ch.isalnum())
                return (0 if "sectorwise" in k else
                        1 if k == "complist" else 2, n)

            full = [n for n in names if _rank(n)[0] < 2]
            sel = min(full, key=_rank) if full else None
            members = {}
            if sel:
                for sym, comp, sec in c.execute(
                        "SELECT symbol, company, sector FROM "
                        "company_reference WHERE list_name=?", (sel,)):
                    members[sym] = (comp, sec or "N/A")
            if not members:
                return {"status": "NO_REFERENCE", "rows": [], "gainers": [], "losers": [],
                        "sectors": [], "as_of": as_of}
            sectors = sorted({s for _, s in members.values()})
            if sector != "ALL":
                members = {s: v for s, v in members.items()
                           if v[1] == sector}
            if not members:
                return {"status": "OK", "rows": [], "gainers": [], "losers": [], "sectors": sectors,
                        "as_of": as_of, "period": period,
                        "sector": sector,
                        "definition": DEFINITIONS[period]}

            # One batched query: closes in the 45-day windows ending at
            # the start target and the end target; pick last on/before.
            syms = sorted(members)
            marks = ",".join("?" for _ in syms)
            s_lo = (start_target - timedelta(days=45)).isoformat()
            e_lo = (end_target - timedelta(days=45)).isoformat()
            start_px, end_px = {}, {}
            for sym, dt, close in c.execute(
                    f"SELECT symbol, trade_date, close FROM equity_ohlcv "
                    f"WHERE symbol IN ({marks}) AND close>0 AND ("
                    f"(trade_date<=? AND trade_date>=?) OR "
                    f"(trade_date<=? AND trade_date>=?)) "
                    f"ORDER BY symbol, trade_date",
                    syms + [start_target.isoformat(), s_lo,
                            end_target.isoformat(), e_lo]):
                if not (isinstance(close, (int, float))
                        and math.isfinite(close) and close > 0):
                    continue
                if dt <= start_target.isoformat():
                    start_px[sym] = (dt, float(close))
                if dt <= end_target.isoformat():
                    end_px[sym] = (dt, float(close))

            rows = []
            for sym, (comp, sec) in members.items():
                if sym not in start_px or sym not in end_px:
                    continue
                s_dt, s_close = start_px[sym]
                e_dt, e_close = end_px[sym]
                if s_dt >= e_dt:
                    continue
                adj_start = adjust_price(sym, s_close, s_dt, e_dt)
                if not adj_start or adj_start <= 0:
                    continue
                pct = (e_close / adj_start - 1) * 100
                if pct == 0:
                    continue
                rows.append({
                    "symbol": sym, "company": comp, "sector": sec,
                    "start_date": s_dt, "start_close": round(adj_start, 2),
                    "end_date": e_dt, "end_close": round(e_close, 2),
                    "pct": round(pct, 2)})
            gainers = sorted((r for r in rows if r["pct"] > 0),
                             key=lambda r: (-r["pct"], r["symbol"]))[:10]
            losers = sorted((r for r in rows if r["pct"] < 0),
                            key=lambda r: (r["pct"], r["symbol"]))[:10]
            for lst in (gainers, losers):
                for i, r in enumerate(lst, 1):
                    r["rank"] = i
            return {"status": "OK", "rows": gainers,
                    "gainers": gainers, "losers": losers,
                    "sectors": sectors,
                    "as_of": as_of, "period": period, "sector": sector,
                    "start_target": start_target.isoformat(),
                    "end_target": end_target.isoformat(),
                    "definition": DEFINITIONS[period],
                    "note": "Split-adjusted start closes; price only, "
                            "dividends/bonus/rights not adjusted."}


def top30_bars_report(db_path, period="dod", sector="ALL",
                      start=None, end=None):
    return Top30Bars13186(db_path).report(period, sector, start, end)
