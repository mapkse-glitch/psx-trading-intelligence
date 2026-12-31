"""Old-name / old-symbol data continuity (v1.3.199).

Single source: static/symbolChangesData1339.js (180 verified changes, same
dataset Records tab + self-check maintain). A renamed company keeps one
continuous price history: queries union the real stored rows of every era
symbol in the chain, each row labelled by its era symbol, selected date
filters apply across eras. No rows invented, no price adjustment invented.
Same-date overlap (old + new both stored) prefers the era symbol valid on
that date (old before effective date, new from effective date).
"""
import json, re
from datetime import date
from functools import lru_cache
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / 'static' / 'symbolChangesData1339.js'

def _norm(s):
    return ''.join(ch for ch in str(s or '').lower() if ch.isalnum())

@lru_cache(maxsize=1)
def changes():
    try:
        text = _DATA.read_text(encoding='utf-8')
    except OSError:
        return ()
    rows = []
    for line in text.splitlines():
        line = line.strip().rstrip(',')
        if line.startswith('{') and 'old:' in line:
            row = {}
            for key in ('old', 'nw', 'date', 'oldCompany', 'newCompany'):
                m = re.search(key + r':"((?:[^"\\]|\\.)*)"', line)
                if m:
                    try:
                        row[key] = json.loads('"' + m.group(1) + '"')
                    except ValueError:
                        row[key] = m.group(1)
            if row.get('old') and row.get('nw') and row.get('date'):
                rows.append(row)
    return tuple(rows)

def _chain_steps(seed_symbol):
    """All change steps connected to seed_symbol, oldest first."""
    data = changes()
    by_old = {r['old'].upper(): r for r in data}
    by_new = {r['nw'].upper(): r for r in data}
    start = by_old.get(seed_symbol) or by_new.get(seed_symbol)
    if not start:
        return []
    steps, seen = [start], {id(start)}
    cur = start
    while by_new.get(cur['old'].upper()) and id(by_new[cur['old'].upper()]) not in seen:
        cur = by_new[cur['old'].upper()]; steps.insert(0, cur); seen.add(id(cur))
    cur = start
    while by_old.get(cur['nw'].upper()) and id(by_old[cur['nw'].upper()]) not in seen:
        cur = by_old[cur['nw'].upper()]; steps.append(cur); seen.add(id(cur))
    return sorted(steps, key=lambda r: r['date'])

def resolve(query, today=None):
    """Resolve symbol or company name (old or new) to continuity info.

    Returns dict: requested, current, symbols (era order), steps, eras
    [{symbol, company, from_date, to_date}] where from/to are the era
    validity bounds from effective dates (None = open), changed (bool).
    Unknown input returns itself, changed=False.
    """
    raw = str(query or '').strip()
    today = today or date.today().isoformat()
    seed = raw.upper()
    data = changes()
    if seed not in {r['old'].upper() for r in data} | {r['nw'].upper() for r in data}:
        q = _norm(raw)
        hit = None
        if len(q) >= 6:
            for r in data:
                if q in _norm(r.get('oldCompany')) or q in _norm(r.get('newCompany')):
                    hit = r; break
        if hit is None:
            return {'requested': raw, 'current': seed, 'symbols': [seed] if seed else [],
                    'steps': [], 'eras': [{'symbol': seed, 'company': None,
                    'from_date': None, 'to_date': None}] if seed else [], 'changed': False}
        seed = hit['nw'].upper()
    steps = _chain_steps(seed)
    if not steps:
        return {'requested': raw, 'current': seed, 'symbols': [seed], 'steps': [],
                'eras': [{'symbol': seed, 'company': None, 'from_date': None, 'to_date': None}],
                'changed': False}
    # Current = walk forward through steps already in effect.
    current = steps[0]['old'].upper()
    for r in steps:
        if r['date'] <= today and r['old'].upper() == current:
            current = r['nw'].upper()
    symbols, eras = [], []
    first = steps[0]
    eras.append({'symbol': first['old'].upper(), 'company': first.get('oldCompany'),
                 'from_date': None, 'to_date': first['date']})
    for r in steps:
        eras.append({'symbol': r['nw'].upper(), 'company': r.get('newCompany'),
                     'from_date': r['date'], 'to_date': None})
    for i in range(len(eras) - 1):
        eras[i]['to_date'] = eras[i + 1]['from_date']
    for e in eras:
        if e['symbol'] not in symbols:
            symbols.append(e['symbol'])
    return {'requested': raw, 'current': current, 'symbols': symbols,
            'steps': [{'old': r['old'].upper(), 'new': r['nw'].upper(), 'date': r['date'],
                       'old_company': r.get('oldCompany'), 'new_company': r.get('newCompany')}
                      for r in steps],
            'eras': eras, 'changed': len(symbols) > 1}

def placeholders(symbols):
    return ','.join('?' for _ in symbols)

def dedupe_bars(rows, info):
    """Rows (dicts with symbol+trade_date) -> one row per date, era-correct
    symbol preferred on overlap, sorted by trade_date ascending."""
    eras = info.get('eras') or []
    def era_rank(row):
        day, sym = row.get('trade_date') or '', str(row.get('symbol') or '').upper()
        for i, e in enumerate(eras):
            if e['symbol'] != sym:
                continue
            if (e['from_date'] is None or day >= e['from_date']) and \
               (e['to_date'] is None or day < e['to_date']):
                return 0
            return 1
        return 2
    best = {}
    for row in rows:
        day = row.get('trade_date')
        if day not in best or era_rank(row) < era_rank(best[day]):
            best[day] = row
    return [best[d] for d in sorted(best)]

def alias_info(conn, info):
    """Banner payload with real stored range per era (None when no rows)."""
    if not info.get('changed'):
        return None
    eras = []
    for e in info['eras']:
        row = conn.execute(
            'SELECT MIN(trade_date),MAX(trade_date),COUNT(*) FROM equity_ohlcv WHERE symbol=?',
            (e['symbol'],)).fetchone()
        eras.append({**e, 'first_record': row[0], 'last_record': row[1], 'records': row[2]})
    return {'requested': info['requested'], 'current': info['current'],
            'symbols': info['symbols'], 'steps': info['steps'], 'eras': eras}
