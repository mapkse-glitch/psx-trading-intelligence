"""Basis & Positioning + Relative Strength (v1.3.106).

Muhammad approved ideas 1, 2, 3, 9 and 5 on 12 Dec 2026:

1. Futures basis history with a z-score — futures close minus ready
   close, in rupees and percent, for every name whose front contract
   traded on the latest market date, with how extreme today's basis
   is versus its own last 30 sessions.
2. Implied financing rate — the basis annualised to expiry, compared
   with a 12% reference rate (the SBP policy rate; labelled as a
   reference, not a live T-bill feed).
3. Futures volume-share momentum and a buildup label — futures volume
   as a percentage of ready volume, its change versus the previous
   five sessions, and Long buildup / Short buildup / Short covering /
   Long unwinding from price direction x share direction.
5. Relative strength versus the KSE-100 — 1-month (21 sessions) and
   3-month (63 sessions) return minus the index return, top and
   bottom 20.
9. Basis odds for Muse Forecast — current basis bucket (extreme
   premium / extreme discount / normal) with backtested ready returns
   after past sessions in the same bucket (see basis_odds below).

The front contract for a date is the contract of that calendar month
with the highest volume that day (variant letters name the same
month; the live variant wins, the v1.3.105 lesson). Everything is
computed from the dashboard's own imported ready and futures data;
missing values stay missing, never zero.
"""
import math
import statistics
from datetime import date

from psx_app.database.schema import get_connection
from psx_app.services.futures_service import contract_last_friday
from psx_app.services.quick_view1343 import _contract_month_year
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price

REFERENCE_RATE_PCT = 12.0


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def _front_basis_series(c, symbol, limit=260):
    """[(trade_date, basis_pct, fut_share_pct, ready_close)] oldest first.

    One point per session where the ready bar and a front-month
    futures bar both exist. The front contract that day is the
    current-month contract with the highest volume.
    """
    ready = {r["trade_date"]: dict(r) for r in c.execute(
        "SELECT trade_date, close, pr_close, volume FROM equity_ohlcv "
        "WHERE symbol=? ORDER BY trade_date DESC LIMIT ?",
        (symbol, limit + 80))}
    if not ready:
        return []
    futures = [dict(r) for r in c.execute(
        "SELECT trade_date, contract_symbol, contract_month, close, volume "
        "FROM futures_ohlcv WHERE base_symbol=? ORDER BY trade_date", (symbol,))]
    by_date = {}
    for r in futures:
        day = r["trade_date"]
        if day not in ready:
            continue
        anchor = date.fromisoformat(day)
        resolved = _contract_month_year(r["contract_month"], anchor)
        if resolved != (anchor.year, anchor.month):
            continue
        current = by_date.get(day)
        volume = r["volume"] if _good(r.get("volume")) else -1
        if current is None or volume > current[0]:
            by_date[day] = (volume, r)
    series = []
    for day in sorted(by_date):
        volume, fut = by_date[day]
        bar = ready[day]
        if not (_good(fut.get("close")) and _good(bar.get("close")) and bar["close"] > 0):
            continue
        basis_pct = (fut["close"] - bar["close"]) / bar["close"] * 100.0
        share = None
        if _good(fut.get("volume")) and _good(bar.get("volume")) and bar["volume"] > 0:
            share = fut["volume"] / bar["volume"] * 100.0
        series.append((day, basis_pct, share, bar["close"], fut))
    return series[-limit:]


def _front_basis_series_map(c, symbols, market_date, limit=260):
    """Batched _front_basis_series for many symbols: 2 queries total
    (v1.3.178; per-symbol queries took 84s on remote Postgres)."""
    if not symbols:
        return {}
    from datetime import timedelta
    cutoff = (date.fromisoformat(market_date) - timedelta(days=560)).isoformat()
    ph = ",".join("?" for _ in symbols)
    ready_by = {}
    for r in c.execute(
            "SELECT symbol, trade_date, close, pr_close, volume "
            f"FROM equity_ohlcv WHERE symbol IN ({ph}) AND trade_date>=? "
            "ORDER BY symbol, trade_date DESC", (*symbols, cutoff)):
        d = dict(r)
        bucket = ready_by.setdefault(d["symbol"], {})
        if len(bucket) < limit + 80:
            bucket[d["trade_date"]] = d
    fut_by = {}
    for r in c.execute(
            "SELECT base_symbol, trade_date, contract_symbol, "
            "contract_month, close, volume FROM futures_ohlcv "
            f"WHERE base_symbol IN ({ph}) AND trade_date>=? "
            "ORDER BY base_symbol, trade_date", (*symbols, cutoff)):
        d = dict(r)
        fut_by.setdefault(d["base_symbol"], []).append(d)
    out = {}
    for symbol in symbols:
        ready = ready_by.get(symbol) or {}
        if not ready:
            out[symbol] = []
            continue
        by_date = {}
        for r in fut_by.get(symbol, []):
            day = r["trade_date"]
            if day not in ready:
                continue
            anchor = date.fromisoformat(day)
            if _contract_month_year(r["contract_month"], anchor) != (anchor.year, anchor.month):
                continue
            current = by_date.get(day)
            volume = r["volume"] if _good(r.get("volume")) else -1
            if current is None or volume > current[0]:
                by_date[day] = (volume, r)
        series = []
        for day in sorted(by_date):
            volume, fut = by_date[day]
            bar = ready[day]
            if not (_good(fut.get("close")) and _good(bar.get("close")) and bar["close"] > 0):
                continue
            basis_pct = (fut["close"] - bar["close"]) / bar["close"] * 100.0
            share = None
            if _good(fut.get("volume")) and _good(bar.get("volume")) and bar["volume"] > 0:
                share = fut["volume"] / bar["volume"] * 100.0
            series.append((day, basis_pct, share, bar["close"], fut))
        out[symbol] = series[-limit:]
    return out


def _zscore(values):
    if len(values) < 10:
        return None
    mean = statistics.fmean(values)
    sd = statistics.pstdev(values)
    if not sd:
        return None
    return (values[-1] - mean) / sd


def _buildup(price_change_pct, share_change_pp):
    if price_change_pct is None or share_change_pp is None:
        return None
    if abs(share_change_pp) < 0.1 or price_change_pct == 0:
        return "Flat"
    if price_change_pct > 0:
        return "Long buildup" if share_change_pp > 0 else "Short covering"
    return "Short buildup" if share_change_pp > 0 else "Long unwinding"


class Positioning13106:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self):
        with get_connection(self.db_path) as c:
            market_date = c.execute(
                "SELECT MAX(trade_date) FROM equity_ohlcv WHERE volume>0").fetchone()[0]
            if not market_date:
                return {"status": "NO_DATA", "as_of": None, "rows": []}
            symbols = [r[0] for r in c.execute(
                "SELECT DISTINCT base_symbol FROM futures_ohlcv WHERE trade_date=?",
                (market_date,))]
            rows = []
            series_map = _front_basis_series_map(c, sorted(symbols), market_date)
            for symbol in sorted(symbols):
                series = series_map.get(symbol) or []
                if not series or series[-1][0] != market_date:
                    continue
                day, basis_pct, share, ready_close, fut = series[-1]
                if not (_good(fut.get("volume")) and fut["volume"] > 0):
                    continue
                ready = dict(c.execute(
                    "SELECT close, pr_close, volume FROM equity_ohlcv "
                    "WHERE symbol=? AND trade_date=?", (symbol, market_date)).fetchone())
                basis = fut["close"] - ready["close"]
                z = _zscore([p[1] for p in series[-30:]])
                rule = contract_last_friday(fut["contract_month"], market_date)
                days = rule.get("days")
                implied = None
                if days and days > 0:
                    implied = basis_pct * 365.0 / days
                shares = [p[2] for p in series[-6:-1] if p[2] is not None]
                share_avg = statistics.fmean(shares) if shares else None
                share_change = (share - share_avg) if (share is not None and share_avg is not None) else None
                price_change = None
                if _good(ready.get("pr_close")) and ready["pr_close"] > 0:
                    price_change = (ready["close"] - ready["pr_close"]) / ready["pr_close"] * 100.0
                rows.append({
                    "symbol": symbol,
                    "contract": fut["contract_symbol"],
                    "ready_close": ready["close"],
                    "futures_close": fut["close"],
                    "basis": round(basis, 2),
                    "basis_pct": round(basis_pct, 3),
                    "basis_z": round(z, 2) if z is not None else None,
                    "implied_rate_pct": round(implied, 2) if implied is not None else None,
                    "spread_vs_reference": round(implied - REFERENCE_RATE_PCT, 2) if implied is not None else None,
                    "days_to_expiry": days,
                    "fut_share_pct": round(share, 2) if share is not None else None,
                    "fut_share_change_pp": round(share_change, 2) if share_change is not None else None,
                    "buildup": _buildup(price_change, share_change),
                    "basis_history": [round(p[1], 3) for p in series[-30:]],
                })
            rows.sort(key=lambda r: -(abs(r["basis_z"]) if r["basis_z"] is not None else -1))
            return {
                "status": "OK",
                "as_of": market_date,
                "reference_rate_pct": REFERENCE_RATE_PCT,
                "rows": rows,
                "relative_strength": self._relative_strength(c, market_date),
            }

    def _relative_strength(self, c, market_date):
        index = [dict(r) for r in c.execute(
            "SELECT trade_date, close FROM index_ohlcv WHERE trade_date<=? "
            "ORDER BY trade_date DESC LIMIT 90", (market_date,))]
        index = [r for r in index if _good(r.get("close")) and r["close"] > 0]
        out = {}
        for label, sessions in (("1m", 21), ("3m", 63)):
            if len(index) <= sessions:
                out[label] = {"sessions": sessions, "index_return_pct": None,
                              "top": [], "bottom": []}
                continue
            index_return = (index[0]["close"] / index[sessions]["close"] - 1) * 100.0
            base_date = index[sessions]["trade_date"]
            rows = [dict(r) for r in c.execute(
                "SELECT e.symbol AS symbol, e.close AS close, b.close AS base_close "
                "FROM equity_ohlcv e JOIN equity_ohlcv b "
                "ON b.symbol=e.symbol AND b.trade_date=? "
                "WHERE e.trade_date=? AND e.volume>0 AND e.close>0 AND b.close>0",
                (base_date, market_date))]
            ranked = []
            for r in rows:
                ret = (r["close"] / adjust_price(r["symbol"], r["base_close"], base_date, market_date) - 1) * 100.0
                ranked.append({"symbol": r["symbol"],
                               "return_pct": round(ret, 2),
                               "rs_pct": round(ret - index_return, 2)})
            ranked.sort(key=lambda r: -r["rs_pct"])
            out[label] = {"sessions": sessions,
                          "index_return_pct": round(index_return, 2),
                          "base_date": base_date,
                          "top": ranked[:20],
                          "bottom": ranked[-20:][::-1]}
        return out


def basis_odds(db_path, symbol):
    """Idea 9: Muse Forecast basis input for one symbol.

    Current front-contract basis and z-score, its bucket (extreme
    premium z>=1.5, extreme discount z<=-1.5, else normal), and what
    the ready close did 5/10 sessions after past sessions whose
    trailing-30 z-score sat in the same bucket. Counts only; n<10
    shows no percentage. None when the symbol has no usable futures
    basis history.
    """
    with get_connection(db_path) as c:
        series = _front_basis_series(c, symbol, limit=400)
    if len(series) < 40:
        return None
    basis_pcts = [p[1] for p in series]
    z_now = _zscore(basis_pcts[-30:])
    if z_now is None:
        return None
    bucket = ("extreme premium" if z_now >= 1.5
              else "extreme discount" if z_now <= -1.5 else "normal")
    horizons = (5, 10)
    rets = {h: [] for h in horizons}
    for i in range(29, len(series) - 10):
        z = _zscore(basis_pcts[i - 29:i + 1])
        if z is None:
            continue
        past_bucket = ("extreme premium" if z >= 1.5
                       else "extreme discount" if z <= -1.5 else "normal")
        if past_bucket != bucket:
            continue
        close = series[i][3]
        if not close:
            continue
        for h in horizons:
            fwd = series[i + h][3]
            rets[h].append((fwd - close) / close * 100.0)
    odds = {}
    for h in horizons:
        rs = rets[h]
        n = len(rs)
        if n < 10:
            odds[str(h)] = {"n": n, "pct_up": None, "avg_pct": None}
        else:
            wins = sum(1 for r in rs if r > 0)
            odds[str(h)] = {"n": n, "pct_up": round(wins / n * 100, 1),
                            "avg_pct": round(sum(rs) / n, 2)}
    return {
        "basis_pct": round(basis_pcts[-1], 3),
        "basis_z": round(z_now, 2),
        "bucket": bucket,
        "odds": odds,
        "method": "Front-contract basis (futures minus ready, % of ready); "
                  "bucket by trailing-30-session z-score; odds count past "
                  "sessions in the same bucket and the ready close 5/10 "
                  "sessions later. Overlapping daily samples, not "
                  "independent trades.",
    }
