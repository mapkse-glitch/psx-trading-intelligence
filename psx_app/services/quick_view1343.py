"""Symbol quick view over imported cash records and estimated lock touches."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
import sys
import json
import math
from psx_app.database.schema import get_connection
from psx_app.services.futures_service import contract_last_friday
from psx_app.services.market_explorer import delta
from psx_app.services.result_cache import persisted_result
from psx_app.services.split_adjust import adjust_price
from psx_app.services.sector_reference import BUNDLED
from psx_app.services.technical_service import TechnicalService, wilder_rsi_series, ema_series
from psx_app.services.quick_structure1349 import analyze_structure
from psx_app.services import symbol_alias

METRICS = [('max_high','high',True),('max_close','close',True),('min_low','low',False),('min_close','close',False),('max_average','avg_price',True),('min_average','avg_price',False),('max_volume','volume',True),('min_volume','volume',False)]

def _good(x, price=True):
    try:
        n=float(x)
        return math.isfinite(n) and (n>0 if price else n>=0)
    except (ValueError,TypeError,OverflowError):
        return False

def _rsi_zone(rsi):
    """RSI signal label, same bands as the Stock Screener (app.js screenerRsiZone1351)."""
    if rsi is None:return None
    try:rsi=float(rsi)
    except (ValueError,TypeError,OverflowError):return None
    if not math.isfinite(rsi):return None
    if rsi<=30:return 'OVERSOLD'
    if rsi<45:return 'WEAK'
    if rsi<55:return 'NEUTRAL'
    if rsi<70:return 'STRONG'
    return 'OVERBOUGHT'

def _lock_limits(previous):
    """Estimated upper/lower lock prices from the previous close.

    Same 10%-or-PKR-1 rule as the Price Limit Checker; rounded to paisa.
    Returns (upper, lower) or (None, None) when the reference is unusable.
    Exchange-specific limits and historical exceptions are not in the database.
    """
    if not _good(previous):return (None,None)
    try:
        ref=Decimal(str(previous))
        upper=max(ref*Decimal('1.10'),ref+Decimal('1')).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
        lower=min(ref*Decimal('.90'),ref-Decimal('1')).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
        u,l=float(upper),float(lower)
        if not math.isfinite(u) or not math.isfinite(l):return (None,None)
        return u,l
    except (InvalidOperation,ValueError,TypeError,OverflowError):return (None,None)

def _estimated_touch_flags(row):
    """Use the checker's 10%-or-PKR-1 thresholds on intraday highs/lows.

    Imported pr_close is the checker reference; a missing value is not silently
    replaced with another date. Thresholds are rounded to paisa before comparison.
    """
    u,l=_lock_limits(row.get('pr_close'))
    if u is None:return (None,None)
    def touch(field,limit,above):
        value=row.get(field)
        if not _good(value):return None
        value=float(value)
        epsilon=sys.float_info.epsilon*max(1,abs(value),abs(u),abs(l))*8
        return value>=limit-epsilon if above else value<=limit+epsilon
    return touch('high',u,True),touch('low',l,False)

def _lock_analysis(bars,scan=30):
    """Consecutive lock touches and unusual price moves for one symbol.

    A lock touch is the existing estimated intraday touch: the session high
    reached the upper lock or the session low reached the lower lock. Close
    direction is measured against pr_close. Price data only; volume is never
    used here. A session whose lock status cannot be assessed breaks a streak
    instead of being bridged.
    """
    if not bars:return {'streaks':[],'ended':None,'latest':None,'unusual':[],'scanned':0,'last_upper':None,'last_lower':None}
    flags=[]
    for row in bars:
        upper,lower=_estimated_touch_flags(row)
        u,l=_lock_limits(row.get('pr_close'))
        close=row.get('close');previous=row.get('pr_close')
        change=None
        if _good(close) and _good(previous) and float(previous)>0:
            change=(float(close)-float(previous))*100/float(previous)
        flags.append({'date':row['trade_date'],'upper':upper,'lower':lower,'upper_limit':u,'lower_limit':l,
                      'high':float(row['high']) if _good(row.get('high')) else None,
                      'low':float(row['low']) if _good(row.get('low')) else None,
                      'close':float(close) if _good(close) else None,
                      'previous':float(previous) if _good(previous) else None,'change_pct':change})
    def streak(side):
        count=0;idx=len(flags)-1
        while idx>=0 and flags[idx][side] is True:count+=1;idx-=1
        if not count:return None
        return {'side':side,'count':count,'start':flags[idx+1]['date'],'end':flags[-1]['date'],'partial':idx<0}
    streaks=[s for s in (streak('upper'),streak('lower')) if s]
    ended=None
    if not streaks and len(flags)>1:
        # A run that ended on the previous session, if it lasted 2+ sessions.
        for side in ('upper','lower'):
            if flags[-2][side] is not True:continue
            count=0;idx=len(flags)-2
            while idx>=0 and flags[idx][side] is True:count+=1;idx-=1
            if count>=2:ended={'side':side,'count':count,'start':flags[idx+1]['date'],'end':flags[-2]['date'],'partial':idx<0}
    unusual=[]
    window=flags[-scan:]
    for i,row in enumerate(window):
        absolute=len(flags)-len(window)+i
        date=row['date']
        if row['upper'] is True and row['lower'] is True:
            unusual.append({'kind':'both_locks','date':date,'upper_limit':row['upper_limit'],'lower_limit':row['lower_limit'],'high':row['high'],'low':row['low']})
        elif row['upper'] is True and row['change_pct'] is not None and row['change_pct']<0:
            unusual.append({'kind':'upper_lock_negative_close','date':date,'upper_limit':row['upper_limit'],'close':row['close'],'previous':row['previous'],'change_pct':row['change_pct']})
        elif row['lower'] is True and row['change_pct'] is not None and row['change_pct']>0:
            unusual.append({'kind':'lower_lock_positive_close','date':date,'lower_limit':row['lower_limit'],'close':row['close'],'previous':row['previous'],'change_pct':row['change_pct']})
        if absolute>0:
            prev=flags[absolute-1]
            single=lambda x:(x['upper'] is True) ^ (x['lower'] is True)
            if single(row) and single(prev):
                side='upper' if row['upper'] is True else 'lower'
                prev_side='upper' if prev['upper'] is True else 'lower'
                if side!=prev_side:
                    unusual.append({'kind':'lock_flip','date':date,'side':side,'previous_date':prev['date'],'previous_side':prev_side})
    unusual.reverse()
    def last_touch(side):
        # Most recent touch of one side in the full available history
        # (no 30-session limit — only the last-lock lines use this).
        price_key='high' if side=='upper' else 'low'
        limit_key='upper_limit' if side=='upper' else 'lower_limit'
        for row in reversed(flags):
            if row[side] is True:
                return {'date':row['date'],price_key:row[price_key],limit_key:row[limit_key]}
        return None
    return {'streaks':streaks,'ended':ended,
            'latest':{'date':flags[-1]['date'],'upper':flags[-1]['upper'],'lower':flags[-1]['lower'],'change_pct':flags[-1]['change_pct']},
            'unusual':unusual[:4],'scanned':len(window),
            'last_upper':last_touch('upper'),'last_lower':last_touch('lower')}


def _ref_rank(row):
    name=''.join(ch for ch in row['list_name'].lower() if ch.isalnum())
    return (0 if 'sectorwise' in name else 1 if name=='complist' else 2,row['list_name'])

def _refs(rows):
    result={}
    for r in rows:
        sym=r['symbol'].strip().upper()
        if sym and (sym not in result or ((not bool((r.get('company') or '').strip()),_ref_rank(r)) < (not bool((result[sym].get('company') or '').strip()),_ref_rank(result[sym])))): result[sym]=r
    return result

def _bundled():
    try:return {r['symbol'].upper():r for r in json.loads(BUNDLED.read_text()).get('COMP_LIST',[]) if r.get('symbol')}
    except (OSError,ValueError,TypeError):return {}

def _company(sym,refs,bundled):
    r=refs.get(sym) or bundled.get(sym) or {}
    return (r.get('company') or '').strip() or None

def _year_start(d):
    # Inclusive trailing year, including the anchor date.
    try:previous=d.replace(year=d.year-1)
    except ValueError:previous=d.replace(year=d.year-1,day=28)
    return previous+timedelta(days=1)

def _windows(anchor):
    return [(f'{n} Days',(anchor-timedelta(days=n-1)).isoformat()) for n in (7,14,30,90,180)]+[
        ('1 Year',_year_start(anchor).isoformat()),('All-Time High Since 1 October 2023','2023-10-01'),('All-Time High Since 27 February 2026','2026-02-27')]

def _summarize_ranges(bars,anchor):
    """Accumulate reverse-chronological ranges once; ties keep latest dates."""
    windows=_windows(anchor)
    results=[None]*len(windows)
    metrics={name:{'value':None,'date':None} for name,_,_ in METRICS}
    counts=[0,0];checked=[0,0];total=0;idx=len(bars)-1
    for original,(label,start) in sorted(enumerate(windows),key=lambda x:x[1][1],reverse=True):
        while idx>=0 and bars[idx]['trade_date']>=start:
            row=bars[idx];idx-=1;total+=1
            for name,key,maximum in METRICS:
                value=row.get(key)
                if not _good(value,key!='volume'):continue
                old=metrics[name]['value']
                if old is None or (value>old if maximum else value<old):
                    metrics[name]={'value':value,'date':row['trade_date']}
            for side,flag in enumerate(_estimated_touch_flags(row)):
                if flag is not None:
                    checked[side]+=1
                    if flag:counts[side]+=1
        coverage=[{'count':counts[i] if checked[i] else None,'checked':checked[i],'total':total} for i in (0,1)]
        results[original]={'label':label,'start':start,'end':anchor.isoformat(),'metrics':{k:v.copy() for k,v in metrics.items()},
                           'upper_lock_count':coverage[0]['count'],'lower_lock_count':coverage[1]['count'],
                           'upper_lock_coverage':coverage[0],'lower_lock_coverage':coverage[1]}
    return results

def _breakouts(bars):
    """Latest session versus preceding imported sessions; no partial extrema."""
    names=[(f'{n} Sessions',n) for n in (7,14,30,90,180)]+[('1 Year',None)]
    if not bars:return [{'range':name,'high':None,'low':None} for name,_ in names]
    last=bars[-1]; prior=bars[:-1]; anchor=date.fromisoformat(last['trade_date'])
    output=[]
    for name,n in names:
        if n is None:
            start=_year_start(anchor).isoformat()
            complete=bool(prior) and prior[0]['trade_date']<=start
            window=[(i,r) for i,r in enumerate(prior) if r['trade_date']>=start]
        else:
            complete=len(prior)>=n
            start_index=max(0,len(prior)-n)
            window=list(enumerate(prior[start_index:],start_index))
        sides={}
        for field,is_high in (('high',True),('low',False)):
            # An unknown observation can hide a more extreme price. Do not
            # assert either a breakout or a negative result for that side.
            def valid_side(row):
                if not _good(row.get(field)):return False
                # Reject a contradictory high/low pair instead of treating
                # a corrupted bar as a historical price record.
                if _good(row.get('high')) and _good(row.get('low')) and float(row['high'])<float(row['low']):return False
                return True
            close=last.get('close')
            valid_close=_good(close) and not (_good(last.get('high')) and float(close)>float(last['high'])) and not (_good(last.get('low')) and float(close)<float(last['low']))
            if not complete or not window or not valid_close or not valid_side(last) or any(not valid_side(r) for _,r in window):
                sides[field]=None; continue
            if is_high:
                idx,record=max(window,key=lambda x:(float(x[1][field]),x[0]))
                hit=float(close)>float(record[field])
            else:
                idx,record=min(window,key=lambda x:(float(x[1][field]),-x[0]))
                hit=float(close)<float(record[field])
            sides[field]={'hit':hit,'previous':record[field],'previous_date':record['trade_date'],
                          'current':close,'current_date':last['trade_date'],'elapsed_sessions':len(bars)-1-idx}
        output.append({'range':name,**sides})
    return output

def movement_for(bars, latest, start):
    """Week/month-to-date movement for one price series.

    The period start (Monday / 1st of the month) comes from the GLOBAL
    market date, so the Ready and Futures cards cover identical periods.
    Baseline is the series' last stored close strictly before the period
    start; current is the series' latest close, but only when dated inside
    the period — otherwise the whole movement is missing, never zero.
    """
    older = next((r for r in reversed(bars) if r['trade_date'] < start), None)
    current = latest['close'] if latest['trade_date'] >= start else None
    return delta(current, older['close'] if older and _good(older['close']) else None) if _good(current) else {'change': None, 'pct': None}


_CONTRACT_MONTH_NUMBERS = {name: i for i, name in enumerate(
    ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'), 1)}


def _contract_month_number(contract_month):
    """Calendar month (1-12) named by a contract_month token, or None.

    Variant letters and explicit years are ignored: DEC, DECB and DEC26
    are all December. Same token grammar as contract_last_friday in
    futures_service (month + variant letters + optional explicit year).
    """
    token = re.sub(r'[-_/\s]', '', str(contract_month or '').upper())
    match = re.fullmatch(r'(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)([A-Z]*)(\d{4}|\d{2})?([A-Z]*)', token)
    if not match:
        return None
    return _CONTRACT_MONTH_NUMBERS[match[1]]


def _contract_month_year(contract_month, anchor):
    """(year, month) a contract_month token refers to, or None.

    An explicit year wins (DEC26 is December 2026, JAN27 January 2027).
    A yearless token means its next occurrence from the market date,
    including the current month: in December 2026, DEC is Dec 2026 and
    JAN/FEB are Jan/Feb 2027 (year rollover), while AUG would resolve
    to Aug 2027 — the forward-distance cap in _select_futures_contracts
    is what keeps a past August contract (AGHA-AUG in December) out.
    Variant letters are ignored (DECB is December), same token grammar
    as contract_last_friday in futures_service.
    """
    token = re.sub(r'[-_/\s]', '', str(contract_month or '').upper())
    match = re.fullmatch(r'(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)([A-Z]*)(\d{4}|\d{2})?([A-Z]*)', token)
    if not match:
        return None
    month = _CONTRACT_MONTH_NUMBERS[match[1]]
    explicit = match[3]
    if explicit:
        year = int(explicit) if len(explicit) == 4 else 2000 + int(explicit)
    else:
        year = anchor.year + (month < anchor.month)
    if not 1900 <= year <= 2199:
        return None
    return year, month


# How far forward a yearless/explicit contract month may sit and still
# count as a live forward month rather than a past month wearing next
# year's name. PSX futures trade a few months out (December market:
# December, January, February); six months is generous headroom while
# keeping e.g. AUG/NOV tokens seen in December (8/11 months "forward")
# excluded as the past contracts they are.
_MAX_FORWARD_MONTHS1390 = 6
# A contract's own trading cycle: sessions count towards "trading has
# happened" (and towards the card's series/baselines) only from six
# months before its contract month. Yearless tokens repeat every year
# (PSO-JAN traded in Jan 2026 and again for Jan 2027 under the same
# contract_symbol), so without this window last year's January volume
# would conjure a January card this December before the new contract
# has traded at all.
_CYCLE_MONTHS1390 = 6


def _select_futures_contracts(rows, as_of):
    """Pick one futures contract per month, current month forward.

    NEW RULE (v1.3.90 — Muhammad, 8 Dec 2026 evening; supersedes the
    v1.3.88 current-month-only rule): every month from the CURRENT
    calendar month forward in which trading has happened gets its own
    card — December, January, February, … — in chronological order
    from the market date (in December, JAN/FEB are next year and sort
    after DEC, never by month number alone). Past months stay
    excluded: an explicit past year (DEC26 in January 2027) is out,
    and a yearless token more than _MAX_FORWARD_MONTHS1390 months
    "forward" (AUG or NOV seen in December) is a past contract, not a
    far-forward one. Months need not be consecutive (December +
    February with no January is two cards). One contract per month:
    variant letters/explicit years name the same month (DEC, DECB and
    DEC26 are all December 2026). Within a month the variant that
    traded MOST RECENTLY wins (v1.3.105 — Muhammad, 11 Dec 2026):
    HUBC-DEC has a single 29 Oct 2026 session while HUBC-DECB trades
    every day, and the old alphabetical tie-break picked the stale DEC
    variant, so under the v1.3.104 latest-day rule the card vanished
    entirely; FFC-DEC (one 28 Oct session) did the same to FFC-DECB.
    Recency is the latest trade date with volume > 0 inside the
    contract's cycle, falling back to the latest session at all, then
    nearest last-Friday rule date, then contract_symbol (rows without
    a trade date carry no activity and keep the old tie-break). A
    current-month contract past its last Friday
    (expired) is STILL selected — the card's `stale` flag marks it.
    Returns a list of {'contract_symbol', 'contract_month',
    'contract_year', 'contract_month_number', 'rule_date'} dicts,
    chronological; empty when no current/forward month exists.
    Whether trading actually happened in the selected contract is
    tested by _futures_cards, not here.
    """
    anchor = date.fromisoformat(as_of)
    groups = {}
    for contract_symbol, contract_month in {(r['contract_symbol'], r['contract_month']) for r in rows}:
        resolved = _contract_month_year(contract_month, anchor)
        if resolved is None:
            continue
        year, month = resolved
        offset = (year - anchor.year) * 12 + (month - anchor.month)
        if offset < 0 or offset > _MAX_FORWARD_MONTHS1390:
            continue
        rule = contract_last_friday(contract_month, as_of)
        if rule.get('rule_date') is None:
            continue
        cycle_start = _cycle_start1390(year, month)
        variant_rows = [r for r in rows
                        if r['contract_symbol'] == contract_symbol
                        and r.get('trade_date') and r['trade_date'] >= cycle_start]
        traded = [r['trade_date'] for r in variant_rows
                  if _good(r.get('volume'), False) and float(r['volume']) > 0]
        latest = max(traded) if traded else max(
            (r['trade_date'] for r in variant_rows), default='')
        groups.setdefault((year, month), []).append(
            (latest, rule['rule_date'], contract_symbol, contract_month))
    selected = []
    for year, month in sorted(groups):
        # Most recent trading first; rule date, then symbol, break ties.
        variants = sorted(
            groups[(year, month)],
            key=lambda v: (-(date.fromisoformat(v[0]).toordinal() if v[0] else 0),
                           v[1], v[2]))
        latest, rule_date, contract_symbol, contract_month = variants[0]
        selected.append({'contract_symbol': contract_symbol, 'contract_month': contract_month,
                         'contract_year': year, 'contract_month_number': month,
                         'rule_date': rule_date})
    return selected


def _cycle_start1390(year, month):
    """First date of a contract's trading cycle (see _CYCLE_MONTHS1390)."""
    total = year * 12 + (month - 1) - _CYCLE_MONTHS1390
    return date(total // 12, total % 12 + 1, 1).isoformat()


def _futures_cards(symbol, company, rows, market_date, ready_volume_by_date):
    """Build the Quick View Futures cards for one base symbol.

    One card per month from the current month forward in which trading
    has happened (v1.3.90 rule), chronological; empty list when none.
    Each card mirrors the Ready card row-for-row from its contract's
    futures series (futures_ohlcv, queried directly — no rolling-
    window filter), exactly as the single December card did. "Trading
    has happened" means the month's SELECTED contract has at least
    one session with volume > 0 inside its trading cycle (from
    _CYCLE_MONTHS1390 months before its contract month, so a previous
    year's same-named contract cannot count); a listed-but-untraded
    forward month (all volumes zero/missing) gets no card. The card
    series is likewise restricted to the cycle, so WTD/MTD baselines
    never reach back into last year's contract. WTD/MTD use the SAME
    global market-date anchor as the Ready card. Volume % is the
    latest-session futures volume divided by the ready volume on that
    SAME trade date; it is missing ("—") when either volume is
    missing or zero, never 0%.
    """
    if not rows or not market_date:
        return []
    anchor = date.fromisoformat(market_date)
    monday = (anchor - timedelta(days=anchor.weekday())).isoformat()
    month_start = anchor.replace(day=1).isoformat()
    cards = []
    for chosen in _select_futures_contracts(rows, market_date):
        cycle_start = _cycle_start1390(chosen['contract_year'], chosen['contract_month_number'])
        bars = [r for r in rows
                if r['contract_symbol'] == chosen['contract_symbol']
                and r['trade_date'] >= cycle_start]
        if not bars:
            continue
        if not any(_good(r.get('volume'), False) and float(r['volume']) > 0 for r in bars):
            continue
        latest = bars[-1]
        # v1.3.104 (Muhammad, 11 Dec 2026): only show a futures card
        # when the contract actually traded on the LATEST market date.
        # A contract whose latest session is older (e.g. PRL-JAN last
        # traded 9 Dec while the market date is 10 Dec) gets no card
        # at all — no stale card. Volume 0 on the latest date is also
        # no trade.
        if latest['trade_date'] != market_date:
            continue
        if not _good(latest.get('volume'), False) or float(latest['volume']) <= 0:
            continue
        change = delta(latest['close'] if _good(latest['close']) else None,
                       latest['pr_close'] if _good(latest['pr_close']) else None)
        fut_volume = latest['volume'] if _good(latest.get('volume'), False) else None
        ready_volume = ready_volume_by_date.get(latest['trade_date'])
        ready_volume = ready_volume if _good(ready_volume, False) else None
        volume_pct = None
        if fut_volume is not None and float(fut_volume) > 0 and ready_volume is not None and float(ready_volume) > 0:
            volume_pct = float(fut_volume) / float(ready_volume) * 100
        cards.append({'symbol': chosen['contract_symbol'], 'contract_symbol': chosen['contract_symbol'],
                'contract_month': chosen['contract_month'], 'contract_year': chosen['contract_year'],
                'rule_date': chosen['rule_date'],
                'company': company or 'Company unavailable', 'trade_date': latest['trade_date'],
                'stale': bool(latest['trade_date'] < market_date), 'status': 'OK',
                'close': latest['close'] if _good(latest['close']) else None,
                'high': latest['high'] if _good(latest['high']) else None,
                'low': latest['low'] if _good(latest['low']) else None,
                'avg_price': latest['avg_price'] if _good(latest['avg_price']) else None,
                'volume': fut_volume, **change,
                'week': movement_for(bars, latest, monday),
                'month': movement_for(bars, latest, month_start),
                'volume_pct': volume_pct})
    return cards


def _volume_comparison(bars):
    latest=bars[-1] if bars else None
    previous=bars[-2] if len(bars)>1 else None
    lv=latest.get('volume') if latest and _good(latest.get('volume'),False) else None
    pv=previous.get('volume') if previous and _good(previous.get('volume'),False) else None
    change=(float(lv)-float(pv))*100/float(pv) if lv is not None and pv is not None and float(pv)>0 else None
    return {'latest':lv,'latest_date':latest['trade_date'] if latest else None,
            'previous':pv,'previous_date':previous['trade_date'] if previous else None,'difference':(lv-pv) if lv is not None and pv is not None else None,'change_pct':change}

class QuickView:
    def __init__(self,db_path=None):self.db_path=db_path

    @persisted_result
    def metadata(self):
        with get_connection(self.db_path) as c:
            references=[dict(r) for r in c.execute('SELECT list_name,symbol,company,sector FROM company_reference')]
            symbols={r[0] for r in c.execute('SELECT DISTINCT symbol FROM equity_ohlcv')}
        priced=set(symbols);refs=_refs(references);symbols.update(refs);bundled=_bundled()
        return {'symbols':[{'symbol':s,'company':_company(s,refs,bundled),'has_history':s in priced} for s in sorted(symbols) if s]}

    @persisted_result
    def report(self,symbol):
        if not str(symbol).strip() or len(str(symbol))>80:raise ValueError('Invalid symbol')
        info=symbol_alias.resolve(symbol);symbol=info['current'];symbols=info['symbols']
        with get_connection(self.db_path) as c:
            bars=symbol_alias.dedupe_bars([dict(r) for r in c.execute('SELECT symbol,trade_date,open,high,low,close,pr_close,avg_price,volume FROM equity_ohlcv WHERE symbol IN ('+symbol_alias.placeholders(symbols)+') ORDER BY trade_date',tuple(symbols))],info)
            alias=symbol_alias.alias_info(c,info)
            # Futures series, queried directly from futures_ohlcv so the
            # rolling window that filters Futures views never truncates it.
            futures_rows=[dict(r) for r in c.execute('SELECT trade_date,contract_symbol,contract_month,open,high,low,close,pr_close,avg_price,volume FROM futures_ohlcv WHERE base_symbol IN ('+symbol_alias.placeholders(symbols)+') ORDER BY trade_date',tuple(symbols))]
            refs=_refs([dict(r) for r in c.execute('SELECT list_name,symbol,company,sector FROM company_reference WHERE symbol IN ('+symbol_alias.placeholders(symbols)+')',tuple(symbols))])
            market_date=c.execute('SELECT MAX(trade_date) FROM equity_ohlcv WHERE volume>0').fetchone()[0]
            top=[dict(r) for r in c.execute('SELECT symbol,volume FROM equity_ohlcv WHERE trade_date=? AND volume>0 ORDER BY volume DESC,symbol ASC LIMIT 10',(market_date or '',))]
            top5_rows=[dict(r) for r in c.execute('''SELECT trade_date,ticker,rank,rate,volume,trades FROM top5_volume_records WHERE ticker=? AND trade_date IN (SELECT DISTINCT trade_date FROM top5_volume_records WHERE ticker=? ORDER BY trade_date DESC LIMIT 4) ORDER BY trade_date DESC,rank ASC''',(symbol,symbol))]
            toprefs=_refs([dict(r) for r in c.execute('SELECT list_name,symbol,company,sector FROM company_reference WHERE symbol IN ('+','.join('?' for _ in top)+')',tuple(x['symbol'] for x in top))]) if top else {}
        bundled=_bundled();company=_company(symbol,refs,bundled) or (alias['eras'][-1]['company'] if alias else None)
        for i,row in enumerate(top):row.update(rank=i+1,company=_company(row['symbol'],toprefs,bundled))
        recognition=next((r for r in top if r['symbol']==symbol),None)
        top5_blocks=[]
        for row in top5_rows:
            day=row['trade_date']
            if not top5_blocks or top5_blocks[-1]['trade_date']!=day:
                top5_blocks.append({'ticker':symbol,'trade_date':day,'title':f"{symbol} — Top 5 Volume Trades ({date.fromisoformat(day).strftime('%d-%m-%Y')})",'rows':[],'max_volume':0})
            block=top5_blocks[-1]
            block['rows'].append(row)
            block['max_volume']=max(block['max_volume'],row['volume'] or 0)
        base={'alias_info':alias,'top5_block':top5_blocks[0] if top5_blocks else None,'top5_blocks':top5_blocks,'symbol':symbol,'company':company,'market_date':market_date,'top5':top[:5],'top10':recognition,'first':bars[0]['trade_date'] if bars else None,'last':bars[-1]['trade_date'] if bars else None,
              'closes':[[r['trade_date'],float(r['close']) if _good(r.get('close')) else None] for r in bars],
              # v1.3.97: last 500 sessions' high/low/close/average for the
              # Ready card's Session Related High Low row, driven by the
              # Number of Sessions filter. None where a value is invalid.
              'session_bars':[[r['trade_date'],
                               float(r['high']) if _good(r.get('high')) else None,
                               float(r['low']) if _good(r.get('low')) else None,
                               float(r['close']) if _good(r.get('close')) else None,
                               float(r['avg_price']) if _good(r.get('avg_price')) else None]
                              for r in bars[-500:]],
              'breakouts':_breakouts(bars),'volume_comparison':_volume_comparison(bars),'structure':analyze_structure(bars),
              'lock_analysis':_lock_analysis(bars)}
        if not bars:return {**base,'status':'NO_DATA','ranges':[],'card':{'symbol':symbol,'company':company or 'Company unavailable','status':'NO_DATA'},'futures_cards':[],'technical':None}
        anchor=date.fromisoformat(bars[-1]['trade_date'])
        ranges=_summarize_ranges(bars,anchor)
        latest=bars[-1]; market_anchor=date.fromisoformat(market_date) if market_date else anchor
        monday=(market_anchor-timedelta(days=market_anchor.weekday())).isoformat(); month=market_anchor.replace(day=1).isoformat()
        change=delta(latest['close'] if _good(latest['close']) else None,latest['pr_close'] if _good(latest['pr_close']) else None)
        card={'symbol':symbol,'company':company or 'Company unavailable','trade_date':latest['trade_date'],'stale':bool(market_date and latest['trade_date']<market_date),'status':'OK','close':latest['close'] if _good(latest['close']) else None,'high':latest['high'] if _good(latest['high']) else None,'low':latest['low'] if _good(latest['low']) else None,'avg_price':latest['avg_price'] if _good(latest['avg_price']) else None,'volume':latest['volume'] if _good(latest['volume'],False) else None,**change,'week':movement_for(bars,latest,monday),'month':movement_for(bars,latest,month)}
        # One Futures card per traded month from the current month
        # forward (v1.3.90 rule), chronological; empty when the symbol
        # has no traded current/forward-month futures contract.
        futures_cards=_futures_cards(symbol,company,futures_rows,market_date,{r['trade_date']:r.get('volume') for r in bars})
        # RSI follows the existing full-history engine. Invalid closes are not
        # silently skipped. Daily classic pivots require genuine high/low/close.
        technical={'rsi':None,'rsi_zone':None,'ema200':None,'pivots':None}
        if all(_good(b.get('close')) for b in bars):
            closes=[adjust_price(symbol,float(b['close']),str(b.get('trade_date') or ''),str(bars[-1].get('trade_date') or '')) for b in bars]
            try:
                technical_service=TechnicalService(self.db_path)
                period=int(technical_service.repo.get_settings().get('rsi_period',14))
                technical['rsi']=wilder_rsi_series(closes,period)[-1]
            except (ValueError,TypeError,OverflowError,ZeroDivisionError):pass
            technical['rsi_zone']=_rsi_zone(technical['rsi'])
            # EMA 200 uses the engine's recursive helper; it is only meaningful
            # with at least 200 closes, otherwise it stays unavailable.
            if len(closes)>=200:
                try:technical['ema200']=ema_series(closes,200)[-1]
                except (ValueError,TypeError,OverflowError,ZeroDivisionError):pass
        if all(_good(latest.get(k)) for k in ('high','low','close')) and latest['low']<=latest['close']<=latest['high']:
            technical['pivots']=TechnicalService.compute_classic_fib_camarilla_pivots(latest['high'],latest['low'],latest['close'])['classic']
        return {**base,'status':'OK','ranges':ranges,'card':card,'futures_cards':futures_cards,'technical':technical}
