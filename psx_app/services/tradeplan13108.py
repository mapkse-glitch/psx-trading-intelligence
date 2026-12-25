"""Trade Plan: next-day entry / profit-book / short / cover levels
(v1.3.108).

Muhammad asked on 13 Dec 2026 for one table combining all the new
ideas: for each symbol, at what rate to buy, at what rate to book
profit, at what rate to short sell, at what rate to cover, and what
the next-day move should be.

Levels come from the classic daily pivots of the latest session
(P = (high+low+close)/3, R1/R2 above, S1/S2 below) — the same
levels Quick View already shows. Direction comes from a transparent
score over the ideas already shipped:

- Buildup (idea 3): Long buildup +2, Short buildup -2,
  Short covering +1, Long unwinding -1.
- Basis z-score (idea 1): extreme premium (z>=1.5) -1 (crowded
  longs mean-revert, see idea 8), extreme discount (z<=-1.5) +1.
- Relative strength 1M (idea 5): top-20 +1, bottom-20 -1.
- Volume climax (idea 7): climax up +2, climax down -2.
- Breadth regime (idea 6): 10-session thrust negative shifts every
  score by -1, positive by +1 — the market mode for tomorrow.

Action: score>=3 BUY, score<=-3 SHORT SELL, score 1..2 HOLD / BUY ON
DIP, score -2..-1 REDUCE / SELL ON RISE, else HOLD. Universe: every
symbol whose front futures contract traded on the latest date, plus
volume-climax names. Every row carries all four rates so the plan
is readable whichever side Muhammad trades. This is a levels table
from the dashboard's own data, not a guarantee of tomorrow's move.
"""
import math
from datetime import date, timedelta

from psx_app.database.schema import get_connection
from psx_app.services.market_panels import reference_name
from psx_app.services.positioning13106 import Positioning13106
from psx_app.services.result_cache import persisted_result
from psx_app.services.signals13107 import Signals13107


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def _pivots(high, low, close):
    p = (high + low + close) / 3.0
    return {
        "pivot": round(p, 2),
        "r1": round(2 * p - low, 2),
        "r2": round(p + (high - low), 2),
        "s1": round(2 * p - high, 2),
        "s2": round(p - (high - low), 2),
    }


def _score(row, rs_top, rs_bottom, climax_up, climax_down, regime):
    score = regime
    reasons = []
    buildup = row.get("buildup")
    points = {"Long buildup": 2, "Short buildup": -2,
              "Short covering": 1, "Long unwinding": -1}.get(buildup, 0)
    if points:
        score += points
        reasons.append(f"{buildup} ({points:+d})")
    z = row.get("basis_z")
    if z is not None and z >= 1.5:
        score -= 1
        reasons.append(f"Extreme premium z {z:+.2f} (-1)")
    elif z is not None and z <= -1.5:
        score += 1
        reasons.append(f"Extreme discount z {z:+.2f} (+1)")
    symbol = row["symbol"]
    if symbol in rs_top:
        score += 1
        reasons.append("RS 1M top 20 (+1)")
    elif symbol in rs_bottom:
        score -= 1
        reasons.append("RS 1M bottom 20 (-1)")
    if symbol in climax_up:
        score += 2
        reasons.append(f"Volume climax up {climax_up[symbol]:.1f}x (+2)")
    elif symbol in climax_down:
        score -= 2
        reasons.append(f"Volume climax down {climax_down[symbol]:.1f}x (-2)")
    if regime:
        reasons.append(f"Breadth regime ({regime:+d})")
    return score, reasons


def _action(score):
    if score >= 3:
        return "BUY", "Up"
    if score <= -3:
        return "SHORT SELL", "Down"
    if score >= 1:
        return "BUY ON DIP", "Mild up"
    if score <= -1:
        return "SELL ON RISE", "Mild down"
    return "HOLD", "Sideways"


class TradePlan13108:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, sector=None):
        positioning = Positioning13106(self.db_path).report()
        signals = Signals13107(self.db_path).report()
        if positioning.get("status") != "OK":
            return {"status": "NO_DATA", "as_of": None, "rows": []}
        as_of = positioning["as_of"]
        rs = (positioning.get("relative_strength") or {}).get("1m") or {}
        rs_top = {r["symbol"] for r in rs.get("top") or []}
        rs_bottom = {r["symbol"] for r in rs.get("bottom") or []}
        vs = signals.get("volume_signals") or {}
        climax_up = {r["symbol"]: r["ratio"] for r in vs.get("climax_up") or []}
        climax_down = {r["symbol"]: r["ratio"] for r in vs.get("climax_down") or []}
        thrust = (signals.get("breadth") or {}).get("thrust_10")
        regime = -1 if (thrust is not None and thrust < 0) else (1 if thrust else 0)

        rows = {r["symbol"]: dict(r) for r in positioning["rows"]}
        for symbol in list(climax_up) + list(climax_down):
            rows.setdefault(symbol, {"symbol": symbol, "buildup": None,
                                     "basis_z": None, "contract": None})
        out = []
        sectors = []
        with get_connection(self.db_path) as c:
            # Muhammad, 17 Dec 2026: sector filter beside Search/Action.
            # Selecting a sector shows ALL symbols of that sector (full
            # company list, never selected-companies), each with plan
            # levels from its latest session; default view unchanged.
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
            sector_of = {}
            if sel:
                sectors = [r[0] for r in c.execute(
                    "SELECT DISTINCT sector FROM company_reference "
                    "WHERE list_name=? AND sector IS NOT NULL "
                    "AND TRIM(sector)<>'' ORDER BY sector", (sel,))]
                sector_of = {r[0]: r[1] for r in c.execute(
                    "SELECT symbol, sector FROM company_reference "
                    "WHERE list_name=?", (sel,))}
            if sector:
                members = [sym for sym, sec in sector_of.items()
                           if sec == sector]
                rows = {sym: rows.get(sym, {"symbol": sym,
                                            "buildup": None,
                                            "basis_z": None,
                                            "contract": None})
                        for sym in members}
            # v1.3.176 speed: one batched bar query (was 1 per symbol).
            bars = {}
            if rows:
                syms = list(rows)
                ph = ",".join("?" for _ in syms)
                if sector:
                    lo = (date.fromisoformat(str(as_of)[:10])
                          - timedelta(days=45)).isoformat()
                    q = ("SELECT e.symbol, e.high, e.low, e.close "
                         "FROM equity_ohlcv e JOIN (SELECT symbol, "
                         "MAX(trade_date) AS md FROM equity_ohlcv WHERE "
                         f"symbol IN ({ph}) AND trade_date<=? AND close>0 "
                         "AND trade_date>=? GROUP BY symbol) m "
                         "ON m.symbol=e.symbol AND m.md=e.trade_date")
                    args = [*syms, as_of, lo]
                else:
                    q = ("SELECT symbol, high, low, close FROM equity_ohlcv "
                         f"WHERE symbol IN ({ph}) AND trade_date=?")
                    args = [*syms, as_of]
                for r in c.execute(q, args):
                    d = dict(r)
                    bars[d.pop("symbol")] = d
            for symbol, row in rows.items():
                bar = bars.get(symbol)
                if not bar:
                    continue
                bar = dict(bar)
                if not all(_good(bar[k]) and bar[k] > 0 for k in ("high", "low", "close")):
                    continue
                piv = _pivots(bar["high"], bar["low"], bar["close"])
                score, reasons = _score(row, rs_top, rs_bottom,
                                        climax_up, climax_down, regime)
                action, expected = _action(score)
                out.append({
                    "symbol": symbol,
                    "sector": sector_of.get(symbol),
                    "contract": row.get("contract"),
                    "close": bar["close"],
                    "action": action,
                    "score": score,
                    "expected_move": expected,
                    "buy_entry": piv["s1"],
                    "profit_book": piv["r1"],
                    "profit_book_2": piv["r2"],
                    "stop_loss": piv["s2"],
                    "short_sell": piv["r1"],
                    "short_cover": piv["s1"],
                    "short_stop": piv["r2"],
                    "pivot": piv["pivot"],
                    "basis_z": row.get("basis_z"),
                    "buildup": row.get("buildup"),
                    "reasons": reasons,
                })
        order = {"BUY": 0, "SHORT SELL": 1, "BUY ON DIP": 2,
                 "SELL ON RISE": 3, "HOLD": 4}
        out.sort(key=lambda r: (order[r["action"]], -abs(r["score"]), r["symbol"]))
        return {"status": "OK", "as_of": as_of, "thrust_10": thrust,
                "regime": regime, "sector": sector,
                "sectors": sectors, "rows": out}
