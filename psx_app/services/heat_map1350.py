"""Market heat map: close-to-close price change for one date or period.

Scopes are KSE All (every symbol with a bar on the chosen date), the imported
KSE100 membership list, or one sector from the imported sector reference.
Periods are calendar-based and end on the chosen date: Day uses pr_close,
Week/Month/Quarter/Year use the last stored close on or before 7 days /
1 month / 3 months / 12 months earlier. A missing baseline close is shown as
no data, never estimated from another date. Price change only; volume is not
used for the change, but each member also carries its volume (today's traded
shares on the chosen date) and value (volume x avg_price, falling back to
close when avg_price is missing) so the treemap can size tiles by volume or
by value traded. KSE100 membership is the user-imported static list;
historical reconstitutions are not modelled.
"""
from datetime import date, timedelta
import math
from psx_app.database.schema import get_connection
from psx_app.services.result_cache import persisted_result

PERIODS = {'day': 'Day', 'week': 'Week', 'month': 'Month', 'quarter': 'Quarter', 'year': 'Year'}
SCOPES = {'all': 'KSE All', 'kse100': 'KSE-100', 'sector': 'Sector'}


def _good(x, price=True):
    try:
        n = float(x)
        return math.isfinite(n) and (n > 0 if price else n >= 0)
    except (ValueError, TypeError, OverflowError):
        return False


def _months_ago(d, months):
    month = d.month - months
    year = d.year
    while month <= 0:
        month += 12
        year -= 1
    day = min(d.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return date(year, month, day)


def _baseline_date(as_of, period):
    if period == 'week':
        return as_of - timedelta(days=7)
    if period == 'month':
        return _months_ago(as_of, 1)
    if period == 'quarter':
        return _months_ago(as_of, 3)
    if period == 'year':
        return _months_ago(as_of, 12)
    return as_of


def _ref_rank(row):
    name = ''.join(ch for ch in row['list_name'].lower() if ch.isalnum())
    return (0 if 'sectorwise' in name else 1 if name == 'complist' else 2, row['list_name'])


def _reference_map(c):
    """Best company/sector record per symbol across reference lists."""
    result = {}
    for r in c.execute('SELECT list_name,symbol,company,sector FROM company_reference'):
        r = dict(r)
        sym = r['symbol'].strip().upper()
        if sym and (sym not in result or ((not bool((r.get('company') or '').strip()), _ref_rank(r)) < (not bool((result[sym].get('company') or '').strip()), _ref_rank(result[sym])))):
            result[sym] = r
    return result


def _baselines(c, symbols, baseline_date):
    """Last stored close on or before the baseline date, per symbol.

    One indexed seek per symbol, in chunks, following the small-cards pattern:
    a scalar subquery finds the baseline date, then one IN lookup fetches the
    closes. No window sort over the whole history.
    """
    found = {}
    limit = baseline_date.isoformat()
    keys = []
    for offset in range(0, len(symbols), 50):
        chunk = symbols[offset:offset + 50]
        branches, params = [], []
        for sym in chunk:
            branches.append('SELECT ? AS symbol,(SELECT trade_date FROM equity_ohlcv WHERE symbol=? AND trade_date<=? ORDER BY trade_date DESC LIMIT 1) AS baseline_date')
            params.extend([sym, sym, limit])
        for row in c.execute(' UNION ALL '.join(branches), params):
            if row['baseline_date']:
                keys.append((row['symbol'], row['baseline_date']))
    for offset in range(0, len(keys), 100):
        pairs = keys[offset:offset + 100]
        sql = 'SELECT symbol,trade_date,close FROM equity_ohlcv WHERE (symbol,trade_date) IN (' + ','.join('(?,?)' for _ in pairs) + ')'
        for row in c.execute(sql, tuple(v for pair in pairs for v in pair)):
            if _good(row['close']):
                found[row['symbol']] = {'close': float(row['close']), 'date': row['trade_date']}
    return found


class HeatMap:
    def __init__(self, db_path=None):
        self.db_path = db_path

    @persisted_result
    def report(self, on_date=None, period='day', scope='all', sector=None):
        if period not in PERIODS:
            raise ValueError('Period must be Day, Week, Month, Quarter or Year.')
        if scope not in SCOPES:
            raise ValueError('Scope must be KSE All, KSE-100 or Sector.')
        if scope == 'sector' and not (sector or '').strip():
            raise ValueError('Choose a sector for the sector heat map.')
        requested = None
        if on_date:
            try:
                requested = date.fromisoformat(on_date)
            except ValueError:
                raise ValueError('Enter the date as YYYY-MM-DD.')
        with get_connection(self.db_path) as c:
            dates = [r[0] for r in c.execute('SELECT DISTINCT trade_date FROM equity_ohlcv ORDER BY trade_date')]
            if not dates:
                return {'status': 'NO_DATA', 'as_of': None, 'requested': on_date, 'first': None, 'last': None,
                        'period': period, 'scope': scope, 'sector': sector, 'sectors': [], 'members': [],
                        'counts': {'total': 0, 'with_data': 0, 'up': 0, 'down': 0, 'unchanged': 0, 'no_data': 0}}
            first, last = dates[0], dates[-1]
            if requested is None or requested.isoformat() > last:
                as_of = last
            elif requested.isoformat() < first:
                as_of = first
            else:
                as_of = max(d for d in dates if d <= requested.isoformat())
            anchor = date.fromisoformat(as_of)
            refs = _reference_map(c)
            # Sector list and sector membership come from the full company
            # reference, not the selected-companies list: a sector heat map
            # shows the whole sector, not just its KSE-100 members.
            sector_counts = {}
            for r in refs.values():
                sec = (r.get('sector') or '').strip()
                if sec:
                    sector_counts[sec] = sector_counts.get(sec, 0) + 1
            sectors = [{'sector': sec, 'symbols': sector_counts[sec]} for sec in sorted(sector_counts)]
            if scope == 'kse100':
                members = [dict(r) for r in c.execute(
                    "SELECT symbol,company,sector FROM company_reference WHERE list_name='KSE100' ORDER BY symbol")]
                membership = len(members)
            elif scope == 'sector':
                if not refs:
                    return {'status': 'NO_REFERENCE', 'as_of': as_of, 'requested': on_date, 'first': first, 'last': last,
                            'period': period, 'scope': scope, 'sector': sector, 'sectors': [], 'members': [],
                            'counts': {'total': 0, 'with_data': 0, 'up': 0, 'down': 0, 'unchanged': 0, 'no_data': 0}}
                want = (sector or '').strip().upper()
                members = [{'symbol': sym, 'company': r.get('company'), 'sector': r.get('sector')}
                           for sym, r in sorted(refs.items())
                           if (r.get('sector') or '').strip().upper() == want]
                membership = len(members)
            else:
                members = []
                membership = None
            end_rows = {r['symbol']: dict(r) for r in c.execute(
                'SELECT symbol,close,pr_close,volume,avg_price FROM equity_ohlcv WHERE trade_date=?', (as_of,))}
            if scope == 'all':
                members = [{'symbol': sym, 'company': (refs.get(sym) or {}).get('company'),
                            'sector': (refs.get(sym) or {}).get('sector')} for sym in sorted(end_rows)]
                membership = len(members)
            symbols = [m['symbol'] for m in members]
            if period == 'day':
                baselines = {}
            else:
                baselines = _baselines(c, symbols, _baseline_date(anchor, period))
            out = []
            for m in members:
                sym = m['symbol']
                end = end_rows.get(sym)
                close = float(end['close']) if end and _good(end.get('close')) else None
                if period == 'day':
                    base = float(end['pr_close']) if end and _good(end.get('pr_close')) else None
                    base_date = None
                else:
                    base_row = baselines.get(sym)
                    base = base_row['close'] if base_row else None
                    base_date = base_row['date'] if base_row else None
                pct = change = None
                if close is not None and base is not None and base > 0:
                    change = close - base
                    pct = change * 100 / base
                # Today's traded shares and value traded, for treemap sizing.
                volume = None
                value = None
                if end is not None and end.get('volume') is not None and _good(end.get('volume'), price=False):
                    volume = int(end['volume'])
                    unit = float(end['avg_price']) if _good(end.get('avg_price')) else close
                    if unit is not None:
                        value = volume * unit
                out.append({'symbol': sym, 'company': m.get('company'), 'sector': m.get('sector'),
                            'close': close, 'baseline_close': base, 'baseline_date': base_date,
                            'change': change, 'pct': pct, 'volume': volume, 'value': value})
            out.sort(key=lambda x: (x['pct'] is None, -(x['pct'] or 0), x['symbol']))
            # Direction follows the displayed 2-decimal value: a move smaller
            # than half a paisa of a percent (e.g. -0.001%) shows as 0.00%
            # and counts as unchanged, not down.
            def _direction(pct):
                if pct is None:
                    return 'no_data'
                if pct >= 0.005:
                    return 'up'
                if pct <= -0.005:
                    return 'down'
                return 'unchanged'
            counts = {'total': len(out), 'with_data': sum(1 for x in out if x['pct'] is not None),
                      'up': sum(1 for x in out if _direction(x['pct']) == 'up'),
                      'down': sum(1 for x in out if _direction(x['pct']) == 'down'),
                      'unchanged': sum(1 for x in out if _direction(x['pct']) == 'unchanged'),
                      'no_data': sum(1 for x in out if x['pct'] is None)}
            return {'status': 'OK', 'as_of': as_of, 'requested': on_date, 'first': first, 'last': last,
                    'period': period, 'scope': scope, 'sector': sector, 'sectors': sectors,
                    'membership': membership, 'baseline_label': _baseline_date(anchor, period).isoformat() if period != 'day' else None,
                    'members': out, 'counts': counts}
