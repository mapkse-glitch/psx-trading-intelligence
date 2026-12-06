"""Abnormal Behaviour: symbols with 3+ consecutive estimated lock touches.

Window: 1 Oct 2023 to the latest stored session. 1 Oct 2023 was a Sunday,
so there is no session that day; the window covers sessions after that
date. A symbol qualifies ONLY if it has a run of 3 or more consecutive
upper-lock touches or 3 or more consecutive lower-lock touches inside the
window; a 1- or 2-session run does not qualify.

Locks are the existing estimated intraday touches from quick_view1343
(the Price Limit Checker rule: the upper lock is the greater of the
previous close +10% or +PKR 1, the lower lock the greater of -10% or
-PKR 1, rounded to paisa). They are estimates from imported prices, never
official PSX lock records, and the tab says so.

Base price: the last stored close on or before 1 Oct 2023 (normally Fri
29 Sep 2023). A symbol listed later has no base price and shows
Not available for the base and the two gain columns, but still appears
when it qualifies on locks. High: the highest session high in sessions
after 1 Oct 2023; ties keep the first date. Current: the latest stored
close for that symbol. Prices are as imported, not split-adjusted — a
split after the base date makes the fall from the high look larger.
"""
from datetime import date

from psx_app.database.schema import get_connection
from psx_app.services.heat_map1350 import _baselines, _reference_map
from psx_app.services.quick_view1343 import _estimated_touch_flags
from psx_app.services.result_cache import persisted_result

BASE_DATE = date(2023, 10, 1)
MIN_STREAK = 3


def _good(x, price=True):
    try:
        n = float(x)
        return n > 0 if price else n >= 0
    except (ValueError, TypeError, OverflowError):
        return False


def _longest_runs(flags):
    """Longest consecutive True run per side over (upper, lower) flags.

    A False or None flag breaks the run; both sides are tracked
    independently, so a session touching both locks extends both runs.
    Returns {'upper': (count, start_index, end_index),
             'lower': (count, start_index, end_index)} with None indexes
    when the side was never touched.
    """
    best = {'upper': (0, None, None), 'lower': (0, None, None)}
    current = {'upper': 0, 'lower': 0}
    start = {'upper': None, 'lower': None}
    for i, (upper, lower) in enumerate(flags):
        for side, value in (('upper', upper), ('lower', lower)):
            if value is True:
                if current[side] == 0:
                    start[side] = i
                current[side] += 1
                if current[side] > best[side][0]:
                    best[side] = (current[side], start[side], i)
            else:
                current[side] = 0
    return best


def _summarize(symbol, bars, base):
    """One qualifying row for a symbol, or None when it does not qualify.

    `bars` are that symbol's sessions after 1 Oct 2023, in date order;
    `base` is the _baselines entry (last close on/before 1 Oct 2023) or
    None. A symbol with no base still qualifies on locks, with null
    base and gain figures.
    """
    if not bars:
        return None
    flags = [_estimated_touch_flags(b) for b in bars]
    runs = _longest_runs(flags)
    max_upper, max_lower = runs['upper'][0], runs['lower'][0]
    if max_upper < MIN_STREAK and max_lower < MIN_STREAK:
        return None
    highs = [(float(b['high']), b['trade_date']) for b in bars
             if _good(b.get('high'))]
    high = high_date = None
    if highs:
        high = max(v for v, _ in highs)
        high_date = next(d for v, d in highs if v == high)
    current = float(bars[-1]['close']) if _good(bars[-1].get('close')) else None
    base_close = base['close'] if base else None
    base_date = base['date'] if base else None
    gain_rs = gain_pct = None
    if high is not None and base_close is not None and base_close > 0:
        gain_rs = high - base_close
        gain_pct = gain_rs * 100 / base_close
    below_rs = below_pct = None
    if high is not None and current is not None and high > 0:
        below_rs = high - current
        below_pct = (current - high) * 100 / high
    if max_upper >= MIN_STREAK and max_lower >= MIN_STREAK:
        qualified_by = 'Both'
    elif max_upper >= MIN_STREAK:
        qualified_by = 'Upper'
    else:
        qualified_by = 'Lower'
    if max_upper >= max_lower:
        longest = runs['upper']
        longest_side = 'Upper'
    else:
        longest = runs['lower']
        longest_side = 'Lower'
    return {
        'symbol': symbol,
        'base': base_close, 'base_date': base_date,
        'high': high, 'high_date': high_date,
        'gain_rs': gain_rs, 'gain_pct': gain_pct,
        'current': current, 'current_date': bars[-1]['trade_date'],
        'below_high_rs': below_rs, 'below_high_pct': below_pct,
        'max_upper_streak': max_upper, 'max_lower_streak': max_lower,
        'max_streak': max(max_upper, max_lower),
        'qualified_by': qualified_by,
        'longest_streak': {
            'side': longest_side, 'count': longest[0],
            'start': bars[longest[1]]['trade_date'] if longest[1] is not None else None,
            'end': bars[longest[2]]['trade_date'] if longest[2] is not None else None,
        },
    }


class Abnormal1377:
    """Live Abnormal Behaviour report over the dashboard's own equity OHLCV."""

    def __init__(self, db_path=None):
        self.db_path = db_path

    @persisted_result
    def report(self):
        with get_connection(self.db_path) as c:
            dates = [r[0] for r in c.execute(
                'SELECT DISTINCT trade_date FROM equity_ohlcv ORDER BY trade_date')]
            if not dates:
                return {'status': 'NO_DATA', 'as_of': None,
                        'base_date': BASE_DATE.isoformat(), 'first_session': None,
                        'last_session': None, 'universe': 0,
                        'counts': {'total': 0, 'upper_only': 0, 'lower_only': 0, 'both': 0},
                        'rows': []}
            as_of = dates[-1]
            first_session = next((d for d in dates if d > BASE_DATE.isoformat()), None)
            symbols = [r[0] for r in c.execute('SELECT DISTINCT symbol FROM equity_ohlcv')]
            refs = _reference_map(c)
            bases = _baselines(c, symbols, BASE_DATE)
            bars = [dict(r) for r in c.execute(
                'SELECT symbol,trade_date,high,low,close,pr_close FROM equity_ohlcv '
                'WHERE trade_date>? ORDER BY symbol,trade_date', (BASE_DATE.isoformat(),))]
        rows = []
        symbol = None
        chunk = []
        for bar in bars:
            if bar['symbol'] != symbol:
                row = _summarize(symbol, chunk, bases.get(symbol)) if symbol else None
                if row:
                    row['company'] = (refs.get(symbol) or {}).get('company')
                    rows.append(row)
                symbol = bar['symbol']
                chunk = []
            chunk.append(bar)
        row = _summarize(symbol, chunk, bases.get(symbol)) if symbol else None
        if row:
            row['company'] = (refs.get(symbol) or {}).get('company')
            rows.append(row)
        rows.sort(key=lambda r: (r['gain_pct'] is None, -(r['gain_pct'] or 0), r['symbol']))
        return {
            'status': 'OK', 'as_of': as_of, 'base_date': BASE_DATE.isoformat(),
            'first_session': first_session, 'last_session': as_of,
            'universe': len(symbols),
            'counts': {
                'total': len(rows),
                'upper_only': sum(1 for r in rows if r['qualified_by'] == 'Upper'),
                'lower_only': sum(1 for r in rows if r['qualified_by'] == 'Lower'),
                'both': sum(1 for r in rows if r['qualified_by'] == 'Both'),
            },
            'rows': rows,
        }
