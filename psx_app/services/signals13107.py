"""Market Signals: breadth, volume climax/dry-up, lock follow-through
(v1.3.107).

Muhammad approved ideas 6, 7 and 8 on 12 Dec 2026:

6. Breadth thrust and participation — advancers/decliners per
   session, a cumulative advance/decline line, the 10-session
   advance-minus-decline sum, and the percentage of traded stocks
   closing above their own 50-session average.
7. Volume climax / dry-up detector — today's volume versus the
   previous 20 sessions' average; climax on an up day
   (accumulation), climax on a down day (distribution), and dry-up
   after a fall (seller exhaustion).
8. Lock-streak follow-through — after 2, 3 and 4+ consecutive
   estimated upper/lower locks, what the close did 5 and 10
   sessions later, backtested on the dashboard's own history.
   Locks are estimated with the Price Limit Checker formula
   (greater of 10% or PKR 1), never official PSX lock records.

Everything from the dashboard's own imported ready data; missing
values stay missing, never zero.
"""
import math
import statistics
from collections import defaultdict

from psx_app.database.schema import get_connection
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price, adjust_volume


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def _lock_side(close, pr_close):
    """Estimated lock: close at/above the upper limit or at/below the
    lower limit, limit = greater of 10% of pr_close or PKR 1."""
    if not (_good(close) and _good(pr_close)) or pr_close <= 0:
        return None
    step = max(pr_close * 0.10, 1.0)
    if close >= pr_close + step - 0.011:
        return "upper"
    if close <= pr_close - step + 0.011:
        return "lower"
    return None


class Signals13107:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self):
        with get_connection(self.db_path) as c:
            market_date = c.execute(
                "SELECT MAX(trade_date) FROM equity_ohlcv WHERE volume>0").fetchone()[0]
            if not market_date:
                return {"status": "NO_DATA", "as_of": None}
            dates = [r[0] for r in c.execute(
                "SELECT DISTINCT trade_date FROM equity_ohlcv WHERE volume>0 "
                "AND trade_date<=? ORDER BY trade_date DESC LIMIT 90",
                (market_date,))][::-1]
            return {
                "status": "OK",
                "as_of": market_date,
                "breadth": self._breadth(c, dates),
                "volume_signals": self._volume_signals(c, market_date),
                "lock_follow_through": self._lock_follow_through(c),
            }

    def _breadth(self, c, dates):
        window = dates[-30:]
        marks = ",".join("?" for _ in window)
        counts = {}
        for r in c.execute(
                f"SELECT trade_date, "
                f"SUM(CASE WHEN close>pr_close THEN 1 ELSE 0 END) AS adv, "
                f"SUM(CASE WHEN close<pr_close THEN 1 ELSE 0 END) AS dec, "
                f"SUM(CASE WHEN close=pr_close THEN 1 ELSE 0 END) AS flat "
                f"FROM equity_ohlcv WHERE volume>0 AND pr_close>0 "
                f"AND trade_date IN ({marks}) GROUP BY trade_date", window):
            counts[r["trade_date"]] = dict(r)
        series = []
        ad_line = 0
        for day in window:
            row = counts.get(day)
            if not row:
                continue
            net = (row["adv"] or 0) - (row["dec"] or 0)
            ad_line += net
            series.append({"date": day, "advancers": row["adv"] or 0,
                           "decliners": row["dec"] or 0,
                           "flat": row["flat"] or 0,
                           "net": net, "ad_line": ad_line})
        last10 = series[-10:]
        thrust = sum(s["net"] for s in last10) if len(last10) == 10 else None
        # % of traded stocks above their own 50-session average close.
        above = total = 0
        rows = c.execute(
            "SELECT symbol, close FROM equity_ohlcv WHERE trade_date=? AND volume>0",
            (dates[-1],)).fetchall()
        history = defaultdict(list)
        marks90 = ",".join("?" for _ in dates)
        for r in c.execute(
                f"SELECT symbol, trade_date, close FROM equity_ohlcv "
                f"WHERE volume>0 AND close>0 AND trade_date IN ({marks90}) "
                f"ORDER BY symbol, trade_date", dates):
            history[r["symbol"]].append((r["trade_date"], r["close"]))
        for r in rows:
            closes = history.get(r["symbol"]) or []
            if len(closes) >= 50 and _good(r["close"]):
                total += 1
                avg50 = statistics.fmean(
                    adjust_price(r["symbol"], cl, dt, dates[-1])
                    for dt, cl in closes[-50:])
                if r["close"] > avg50:
                    above += 1
        return {
            "series": series,
            "latest": series[-1] if series else None,
            "thrust_10": thrust,
            "pct_above_50dma": round(above / total * 100, 1) if total else None,
            "above_50dma_count": above,
            "above_50dma_total": total,
        }

    def _volume_signals(self, c, market_date):
        rows = [dict(r) for r in c.execute(
            "SELECT symbol, close, pr_close, volume FROM equity_ohlcv "
            "WHERE trade_date=? AND volume>0 AND close>0 AND pr_close>0",
            (market_date,))]
        out = {"climax_up": [], "climax_down": [], "dry_up": []}
        # v1.3.178: one batched history query (was one per symbol).
        from datetime import date as _date, timedelta as _td
        cutoff = (_date.fromisoformat(market_date) - _td(days=70)).isoformat()
        hist_by = {}
        symbols = [r["symbol"] for r in rows]
        if symbols:
            ph = ",".join("?" for _ in symbols)
            for r in c.execute(
                    "SELECT symbol, trade_date, close, volume "
                    "FROM equity_ohlcv "
                    f"WHERE symbol IN ({ph}) AND trade_date<? "
                    "AND trade_date>=? AND volume>0 "
                    "ORDER BY symbol, trade_date DESC",
                    (*symbols, market_date, cutoff)):
                d = dict(r)
                bucket = hist_by.setdefault(d["symbol"], [])
                if len(bucket) < 20:
                    bucket.append(d)
        for row in rows:
            hist = hist_by.get(row["symbol"]) or []
            if len(hist) < 15:
                continue
            avg_vol = statistics.fmean(
                adjust_volume(row["symbol"], h["volume"], h["trade_date"], market_date)
                for h in hist)
            if not avg_vol:
                continue
            ratio = row["volume"] / avg_vol
            change = (row["close"] - row["pr_close"]) / row["pr_close"] * 100.0
            item = {"symbol": row["symbol"], "close": row["close"],
                    "change_pct": round(change, 2),
                    "volume": int(row["volume"]),
                    "avg_volume_20": int(avg_vol),
                    "ratio": round(ratio, 2)}
            if ratio >= 3 and change > 0:
                out["climax_up"].append(item)
            elif ratio >= 3 and change < 0:
                out["climax_down"].append(item)
            elif ratio <= 0.2:
                older = (adjust_price(row["symbol"], hist[9]["close"],
                                  hist[9]["trade_date"], market_date)
                         if len(hist) >= 10 else None)
                fall = ((row["close"] - older) / older * 100.0) if older else None
                if fall is not None and fall < 0:
                    item["fall_10_pct"] = round(fall, 2)
                    out["dry_up"].append(item)
        out["climax_up"].sort(key=lambda r: -r["ratio"])
        out["climax_down"].sort(key=lambda r: -r["ratio"])
        out["dry_up"].sort(key=lambda r: r["ratio"])
        for key in out:
            out[key] = out[key][:20]
        return out

    def _lock_follow_through(self, c):
        by_symbol = defaultdict(list)
        for r in c.execute(
                "SELECT symbol, trade_date, close, pr_close FROM equity_ohlcv "
                "WHERE volume>0 AND close>0 AND pr_close>0 "
                "AND trade_date>='2023-10-01' ORDER BY symbol, trade_date"):
            by_symbol[r["symbol"]].append((r["trade_date"], r["close"], r["pr_close"]))
        buckets = {(side, n): {5: [], 10: []}
                   for side in ("upper", "lower") for n in (2, 3, 4)}
        for bars in by_symbol.values():
            sides = [_lock_side(close, pr) for _, close, pr in bars]
            i = 0
            while i < len(bars):
                side = sides[i]
                if side is None:
                    i += 1
                    continue
                j = i
                while j + 1 < len(bars) and sides[j + 1] == side:
                    j += 1
                streak = j - i + 1
                if streak >= 2:
                    bucket = buckets[(side, min(streak, 4))]
                    close = bars[j][1]
                    for h in (5, 10):
                        if j + h < len(bars):
                            bucket[h].append((bars[j + h][1] - close) / close * 100.0)
                i = j + 1
        out = []
        for side in ("upper", "lower"):
            for n in (2, 3, 4):
                row = {"side": side, "streak": "4+" if n == 4 else str(n)}
                for h in (5, 10):
                    rs = buckets[(side, n)][h]
                    row[f"n_{h}"] = len(rs)
                    row[f"pct_up_{h}"] = (round(sum(1 for r in rs if r > 0) / len(rs) * 100, 1)
                                          if len(rs) >= 10 else None)
                    row[f"avg_pct_{h}"] = (round(statistics.fmean(rs), 2)
                                           if len(rs) >= 10 else None)
                out.append(row)
        return out
