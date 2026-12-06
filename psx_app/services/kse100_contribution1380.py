"""KSE-100 index point contribution for a trading day.

Free-float market-cap-weighted index. For a day d, the contribution of
constituent i is the change in its free-float market capitalisation
divided by the index divisor:

    contribution_i(d) = FF_i(d) * (close_i(d) - pr_close_i(d)) / divisor
    divisor = total free-float market cap at previous close
              / index close at previous close

Weightage_i(d) = FF_i(d) * pr_close_i(d) / total free-float market cap
at previous close * 100 — the weight as of the previous close, which is
the weight that determined the day's contribution. (The PSX portal's
published IDX WTG is the weight at the current close, so it differs
slightly.)

Data:
- Prices: the dashboard's own equity_ohlcv (close, pr_close) and
  index_ohlcv. pr_close is already corporate-action-adjusted by the
  exchange feed, so close - pr_close is the true market move and the
  divisor identity FF(d) * pr_close = FF(d-1) * close(d-1) holds on
  split ex-dates.
- Free-float shares and compositions: psx_app/reference/
  kse100_contribution.json. Snapshot free-float shares are the PSX data
  portal's exact (unrounded) values as of the 4 Dec 2026 session, and
  are adjusted across split dates (divide by the split factor for each
  split effective in (d, snapshot], multiply for each split effective
  in (snapshot, d]).
- Cash dividends: the KSE-100 is a price index — PSX does not adjust
  the divisor for a cash dividend, but the dashboard's imported
  pr_close IS dividend-adjusted (AGP ex-date 13 Apr 2026: previous
  close 197.70, pr_close 191.70 = 197.70 - DPS 6.00). So on a symbol's
  dividend ex-date the base is the previous session's close, not
  pr_close; the file carries the constituent ex-dates (1 Apr - 4 Dec
  2026). On a split/bonus ex-date the base stays pr_close, which is
  action-adjusted and matches the index.
- Composition is date-effective: the Apr 2026 list (PSX/N-305) for
  1 Apr - 30 Sep 2026, the Oct 2026 list (PSX/N-1128) from 1 Oct 2026.
  Supported range starts 1 Apr 2026 — earlier dates return
  NOT_SUPPORTED, because the Oct 2025 composition is not loaded and
  bonus ex-dates for that window are not established.
- Sectors come from the dashboard's existing company reference
  (company_reference, bundled sectors.json fallback), never invented.
- Symbol renames are resolved through the data file's aliases
  (NOVENTRA bars are LOTCHEM bars before 30 Nov 2026).

Validation: on 4 Dec 2026 the formula reproduces the PSX portal's own
IDX POINT column exactly for every checked constituent (UBL -1203.68,
FFC +77.88, MEBL +242.31, FCCL -103.04) and the contributions sum to
the actual index change (-453.49, residual -0.00). The endpoint
reports the residual for every date it serves.
"""

import json
from datetime import date
from pathlib import Path

from psx_app.database.schema import get_connection
from psx_app.services.heat_map1350 import _reference_map
from psx_app.services.result_cache import persisted_result

SUPPORTED_FROM = date(2026, 4, 1)
DATA_PATH = Path(__file__).resolve().parents[1] / "reference" / "kse100_contribution.json"

_DATA = None


def _load_data():
    global _DATA
    if _DATA is None:
        with open(DATA_PATH, encoding="utf-8") as f:
            _DATA = json.load(f)
    return _DATA


def _good(x, price=True):
    try:
        n = float(x)
        return n > 0 if price else n >= 0
    except (ValueError, TypeError, OverflowError):
        return False


def _ff_on_date(data, symbol, day, snapshot):
    """Free-float shares in effect on `day`, from the snapshot value."""
    ff = data["free_float_shares"].get(symbol)
    if ff is None:
        return None
    ff = float(ff)
    for adj in data.get("split_adjustments", []):
        if adj["symbol"] != symbol:
            continue
        eff = date.fromisoformat(adj["effective_date"])
        factor = float(adj["factor"])
        if not factor or factor <= 0:
            continue
        if day < eff <= snapshot:
            ff /= factor
        elif snapshot < eff <= day:
            ff *= factor
    return ff


def _composition_on(data, day):
    """Latest composition with effective_from on or before `day`."""
    chosen = None
    for comp in data.get("compositions", []):
        eff = date.fromisoformat(comp["effective_from"])
        if eff <= day and (chosen is None or eff > date.fromisoformat(chosen["effective_from"])):
            chosen = comp
    return chosen


def _refs(c):
    """Company/sector reference: bundled sectors.json, overridden by
    company_reference rows when the table exists (a local DB copy may
    not have it — the table is created by init_db, not by
    get_connection)."""
    bundled = {}
    try:
        with open(Path(__file__).resolve().parents[1] / "reference" / "sectors.json", encoding="utf-8") as f:
            data = json.load(f)
        for lst in ("COMP_LIST", "KSE100", "SEL_COMP_LIST", "KSE30"):
            for r in data.get(lst, []):
                bundled.setdefault(
                    r["symbol"], {"company": r.get("company"), "sector": r.get("sector")}
                )
    except Exception:
        pass
    try:
        db_refs = _reference_map(c)
    except Exception:
        db_refs = {}
    merged = dict(bundled)
    merged.update(db_refs)
    return merged


class Kse100Contribution:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, on_date=None):
        data = _load_data()
        snapshot = date.fromisoformat(data["meta"]["snapshot_date"])
        requested = None
        if on_date:
            try:
                requested = date.fromisoformat(on_date)
            except ValueError:
                raise ValueError("Enter the date as YYYY-MM-DD.")
        if requested is not None and requested < SUPPORTED_FROM:
            return {
                "status": "NOT_SUPPORTED",
                "requested": on_date,
                "as_of": None,
                "supported_from": SUPPORTED_FROM.isoformat(),
                "snapshot_date": data["meta"]["snapshot_date"],
                "reason": (
                    "KSE-100 point contributions are available from 1 Apr 2026. "
                    "The Oct 2025 composition is not loaded and bonus ex-dates for "
                    "that window are not established, so earlier dates are not shown."
                ),
            }
        with get_connection(self.db_path) as c:
            index_rows = [
                dict(r)
                for r in c.execute(
                    "SELECT trade_date, close FROM index_ohlcv ORDER BY trade_date"
                )
            ]
            if not index_rows:
                return {
                    "status": "NO_DATA",
                    "requested": on_date,
                    "as_of": None,
                    "supported_from": SUPPORTED_FROM.isoformat(),
                    "snapshot_date": data["meta"]["snapshot_date"],
                    "reason": "No imported index prices are available.",
                }
            index_dates = [r["trade_date"] for r in index_rows]
            last = index_dates[-1]
            if requested is None or requested.isoformat() > last:
                as_of = last
            else:
                as_of = max(d for d in index_dates if d <= requested.isoformat())
            anchor = date.fromisoformat(as_of)
            if anchor < SUPPORTED_FROM:
                return {
                    "status": "NOT_SUPPORTED",
                    "requested": on_date,
                    "as_of": as_of,
                    "supported_from": SUPPORTED_FROM.isoformat(),
                    "snapshot_date": data["meta"]["snapshot_date"],
                    "reason": (
                        "KSE-100 point contributions are available from 1 Apr 2026; "
                        f"the nearest stored trading day ({as_of}) is before that."
                    ),
                }
            comp = _composition_on(data, anchor)
            if comp is None:
                return {
                    "status": "NOT_SUPPORTED",
                    "requested": on_date,
                    "as_of": as_of,
                    "supported_from": SUPPORTED_FROM.isoformat(),
                    "snapshot_date": data["meta"]["snapshot_date"],
                    "reason": "No KSE-100 composition is recorded for this date.",
                }
            prev_idx = index_rows[index_dates.index(as_of) - 1] if index_dates.index(as_of) > 0 else None
            if prev_idx is None or not _good(prev_idx.get("close")):
                return {
                    "status": "NO_PREVIOUS",
                    "requested": on_date,
                    "as_of": as_of,
                    "supported_from": SUPPORTED_FROM.isoformat(),
                    "snapshot_date": data["meta"]["snapshot_date"],
                    "reason": "No previous index session is stored, so the index change cannot be computed.",
                }
            index_close = float(index_rows[index_dates.index(as_of)]["close"])
            index_prev_close = float(prev_idx["close"])
            index_change = index_close - index_prev_close
            refs = _refs(c)
            symbols = list(comp["symbols"])
            # Bars for the composition plus any alias symbols (renames),
            # up to the selected date.
            alias_of = {}
            for current, aliases in (data.get("aliases") or {}).items():
                for a in aliases:
                    alias_of.setdefault(current, []).append(a)
            wanted = set(symbols)
            for current in symbols:
                for a in alias_of.get(current, []):
                    wanted.add(a["symbol"])
            placeholders = ",".join("?" for _ in wanted)
            bars = {}
            for r in c.execute(
                f"SELECT symbol, trade_date, close, pr_close FROM equity_ohlcv "
                f"WHERE symbol IN ({placeholders}) AND trade_date<=? "
                f"ORDER BY symbol, trade_date",
                (*sorted(wanted), as_of),
            ):
                bars.setdefault(r["symbol"], {})[r["trade_date"]] = dict(r)

            def resolve_bars(symbol):
                """Bars for a symbol, with alias bars filling dates <= until."""
                merged = {}
                for a in alias_of.get(symbol, []):
                    until = a["until"]
                    for d, row in bars.get(a["symbol"], {}).items():
                        if d <= until:
                            merged[d] = row
                for d, row in bars.get(symbol, {}).items():
                    merged[d] = row
                return merged

            def ref_value(symbol, key):
                ref = refs.get(symbol) or {}
                value = (ref.get(key) or "").strip() if isinstance(ref.get(key), str) else ref.get(key)
                if value:
                    return value
                for a in alias_of.get(symbol, []):
                    ref = refs.get(a["symbol"]) or {}
                    value = (ref.get(key) or "").strip() if isinstance(ref.get(key), str) else ref.get(key)
                    if value:
                        return value
                return None

            rows = []
            missing = []
            total_ffmc = 0.0
            div_map = {
                (r["symbol"], r["ex_date"]): float(r["dps"])
                for r in data.get("dividend_ex_dates", [])
            }
            split_today = {
                a["symbol"]
                for a in data.get("split_adjustments", [])
                if a["effective_date"] == as_of
            }
            ex_dividend = []
            for symbol in symbols:
                ff = _ff_on_date(data, symbol, anchor, snapshot)
                symbol_bars = resolve_bars(symbol)
                bar = symbol_bars.get(as_of)
                has_bar = bar is not None and _good(bar.get("close"))
                if has_bar:
                    close = float(bar["close"])
                    pr_close = float(bar["pr_close"]) if _good(bar.get("pr_close")) else None
                elif symbol_bars:
                    last_date = max(symbol_bars)
                    last_bar = symbol_bars[last_date]
                    close = float(last_bar["close"]) if _good(last_bar.get("close")) else None
                    pr_close = close
                else:
                    close = None
                    pr_close = None
                # Dividend ex-date: the index does not adjust for a cash
                # dividend, but the feed's pr_close is dividend-adjusted,
                # so the base is the previous session's close. On a split
                # ex-date the base stays pr_close (action-adjusted).
                base = pr_close
                ex_div_dps = None
                if has_bar and close is not None and pr_close is not None:
                    dps = div_map.get((symbol, as_of))
                    if dps is not None and symbol not in split_today:
                        prev_dates = [dd for dd in symbol_bars if dd < as_of]
                        if prev_dates:
                            prev_close = symbol_bars[max(prev_dates)].get("close")
                            if _good(prev_close):
                                base = float(prev_close)
                                ex_div_dps = dps
                                ex_dividend.append({"symbol": symbol, "dps": dps})
                company = ref_value(symbol, "company") or data["company_names"].get(symbol)
                sector = ref_value(symbol, "sector")
                row = {
                    "symbol": symbol,
                    "company": company,
                    "sector": sector,
                    "close": close,
                    "prev_close": base,
                    "pr_close_feed": pr_close,
                    "ex_dividend": ex_div_dps is not None,
                    "dps": ex_div_dps,
                    "change_rs": None,
                    "change_pct": None,
                    "weight_pct": None,
                    "contribution": None,
                    "type": None,
                }
                if close is None or base is None or ff is None:
                    missing.append(symbol)
                    rows.append(row)
                    continue
                row["change_rs"] = close - base
                row["change_pct"] = (close - base) / base * 100 if base else None
                row["ffmc_prev"] = ff * base
                row["_ff"] = ff
                total_ffmc += row["ffmc_prev"]
                rows.append(row)

            divisor = total_ffmc / index_prev_close if total_ffmc > 0 else None
            positive = 0.0
            negative = 0.0
            for row in rows:
                if row.get("ffmc_prev") is None or divisor is None:
                    continue
                row["weight_pct"] = row["ffmc_prev"] / total_ffmc * 100
                row["contribution"] = row["_ff"] * row["change_rs"] / divisor
                if row["contribution"] > 0:
                    row["type"] = "Gainer"
                    positive += row["contribution"]
                elif row["contribution"] < 0:
                    row["type"] = "Dragger"
                    negative += row["contribution"]
                else:
                    row["type"] = "Flat"
                del row["_ff"]
                del row["ffmc_prev"]
            net = positive + negative
            residual = net - index_change if divisor is not None else None
            rows.sort(key=lambda r: (r["contribution"] is None, -(r["contribution"] or 0), r["symbol"]))
            with_data = [r for r in rows if r["contribution"] is not None]
            gainers = [r for r in with_data if r["contribution"] > 0]
            draggers = [r for r in with_data if r["contribution"] < 0]
            sectors = {}
            for r in with_data:
                sec = r["sector"] or "Not available"
                bucket = sectors.setdefault(
                    sec, {"sector": sec, "points": 0.0, "gainers": 0, "draggers": 0, "flat": 0, "symbols": 0}
                )
                bucket["points"] += r["contribution"]
                bucket["symbols"] += 1
                if r["type"] == "Gainer":
                    bucket["gainers"] += 1
                elif r["type"] == "Dragger":
                    bucket["draggers"] += 1
                else:
                    bucket["flat"] += 1
            sector_rows = sorted(sectors.values(), key=lambda s: -s["points"])
            return {
                "status": "OK",
                "requested": on_date,
                "as_of": as_of,
                "first": index_dates[0],
                "last": last,
                "supported_from": SUPPORTED_FROM.isoformat(),
                "snapshot_date": data["meta"]["snapshot_date"],
                "composition": {
                    "effective_from": comp["effective_from"],
                    "source": comp["source"],
                    "symbols": len(comp["symbols"]),
                },
                "index": {
                    "close": index_close,
                    "prev_close": index_prev_close,
                    "prev_date": prev_idx["trade_date"],
                    "change": index_change,
                    "change_pct": index_change / index_prev_close * 100 if index_prev_close else None,
                },
                "divisor": divisor,
                "totals": {
                    "positive": positive,
                    "negative": negative,
                    "net": net,
                    "actual": index_change,
                    "residual": residual,
                },
                "counts": {
                    "total": len(rows),
                    "with_data": len(with_data),
                    "gainers": len(gainers),
                    "draggers": len(draggers),
                    "flat": len(with_data) - len(gainers) - len(draggers),
                    "missing": len(missing),
                },
                "rows": rows,
                "top_gainers": sorted(gainers, key=lambda r: -r["contribution"])[:10],
                "top_draggers": sorted(draggers, key=lambda r: r["contribution"])[:10],
                "sectors": sector_rows,
                "missing": missing,
                "ex_dividend": ex_dividend,
            }
