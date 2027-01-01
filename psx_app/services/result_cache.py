"""Shared PostgreSQL result cache keyed by canonical revision and Karachi day.
Expendable derived results, never a source of truth. Maximum 300 entries, 2 MiB
compressed text / 8 MiB inflated per entry, plus a bounded in-process
packed cache so repeat tab opens skip the database round trip. Cache writes never advance revision.
"""
import base64
import functools
import gzip
import hashlib
import inspect
import io
import json
import threading
from collections import OrderedDict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


# Only reports whose response shape changed need a new cache namespace.
CACHE_VERSION_OVERRIDES = {
    # v1.3.197: All Share official year-end closes, Yearly Calendar only.
    'psx_app.services.market_performance.MarketPerformance.report': '1.3.201',
    # v1.3.194: NGLEL added (53 rows); bump so cached 52-row payload expires.
    'psx_app.services.ipos13180.Ipos13180.report': '1.3.194',
    'psx_app.services.broker_strategies13185.BrokerStrategies13185.report': '1.3.191',
    'psx_app.services.top30bars13186.Top30Bars13186.report': '1.3.191',
    # v1.3.176: overview + broker-statements payloads persisted (speed fix).
    'psx_app.main._compute_overview': '1.3.176',
    'psx_app.main._compute_broker_statements': '1.3.176',
    'psx_app.main._compute_reconciliation': '1.3.178',
    'psx_app.services.account_service.AccountService.get_account_report': 'commission-pkr-v1',
    # v1.3.88: bumped for the Futures card shape — v1.3.87 added the
    # futures_card key without bumping, so reports cached the same day
    # under the same revision by pre-1.3.87 code were served live with
    # no futures_card key at all (DGKC/OGDC/UBL/MLCF/NBP/NRL/PPL/TRG,
    # 8 Dec 2026). Bump this namespace on every QuickView shape change.
    # v1.3.90: bumped again — the single futures_card became the
    # futures_cards list (one card per traded month, current month
    # forward), so a payload cached under '1.3.88' has the wrong key.
    'psx_app.services.quick_view1343.QuickView.report': '1.3.199',  # alias continuity payload
    # v1.3.101: Market Wrap payload gained FYTD/CYTD points and
    # previous-day constituent volume with its % change.
    'psx_app.services.market_wrap1399.MarketWrap1399.report': '1.3.201',
    'psx_app.services.heat_map1350.HeatMap.report': '1.3.52',
    'psx_app.services.abnormal1377.Abnormal1377.report': '1.3.77',
    # v1.3.106: Muse Forecast payload gained the basis block (idea 9).
    'psx_app.services.technical_service.TechnicalService.get_muse_forecast': '1.3.178',
    'psx_app.services.technical_service.TechnicalService.get_universe_summary': '1.3.199',
    'psx_app.services.technical_service.TechnicalService._get_full_ticker_analysis': '1.3.199',
    'psx_app.services.market_analytics1335.MarketAnalytics1335.symbol_chart': '1.3.199',
    'psx_app.services.market_analytics1335.MarketAnalytics1335.high_low': '1.3.199',
    'psx_app.services.basis_change13166.BasisChange13166.report': '1.3.178',
    'psx_app.services.positioning13106.Positioning13106.report': '1.3.184',  # v1.3.157 expiry-rule cache bust
    'psx_app.services.signals13107.Signals13107.report': '1.3.184',
    'psx_app.services.tradeplan13108.TradePlan13108.report': '1.3.184',
    'psx_app.services.sectorcards13109.SectorCards13109.report': '1.3.184',
    'psx_app.services.racechart13119.RaceChart13119.report': '1.3.128',
    'psx_app.services.racechart13119.RaceChart13119.report_years': '1.3.128',
    'psx_app.services.from52weekhigh13132.From52WeekHigh13132.report': '1.3.134',
    'psx_app.services.performance_comparison.PerformanceComparison.report': '1.3.39-ath',
    'psx_app.services.market_panels.MarketPanels.matching': '1.3.39-ath',
    # v1.3.157: bumped — v1.3.156 auto-expiry Days (and the 25 Dec -> 24 Dec
    # holiday rule in Last Data) shipped without a namespace bump, so
    # same-day/same-revision payloads cached by older code (Days=30,
    # 'Expiry: N/A', DEC expiry 25 Dec/8 days) kept serving live.
    # get_metadata added: it had no override (default '1.3.17') and its
    # stale default_days/contracts fed the comparison views.
    'psx_app.services.futures_service.FuturesService.get_metadata': '1.3.178',
    'psx_app.services.futures_service.FuturesService.get_last_data': '1.3.178',
    'psx_app.services.futures_service.FuturesService.get_comparison_rows': '1.3.178',
    'psx_app.services.futures_service.FuturesService.get_future_symbol_summary': '1.3.178',
    'psx_app.services.futures_service.FuturesService.get_date_summary': '1.3.178',
    'psx_app.services.market_explorer.MarketExplorer.symbol': '1.3.199',
    # v1.3.192: volume payload gained traded_stocks for dynamic heading.
    'psx_app.services.market_explorer.MarketExplorer.volume': '1.3.192',
    'psx_app.services.symbol_insights.SymbolInsights.report_v1333': '1.3.199',
    'psx_app.services.market_analytics1335.MarketAnalytics1335.sector_monthly': '1.3.38',
    # v1.3.158: missing-value display strings became 'N/A' in these
    # payloads; bump so same-day cached payloads do not keep serving
    # the old full wording.
    'psx_app.services.kse100_contribution1380.Kse100Contribution.report': '1.3.158',
    'psx_app.services.intelligence_service.IntelligenceService.run_automated_technical_analyst': '1.3.158',
}

# v1.3.184: these reports depend only on imported data (revision), not the
# calendar day, so the day must not force a cold recompute every morning.
DAY_INDEPENDENT = {
    'psx_app.services.positioning13106.Positioning13106.report',
    'psx_app.services.signals13107.Signals13107.report',
    'psx_app.services.tradeplan13108.TradePlan13108.report',
    'psx_app.services.sectorcards13109.SectorCards13109.report',
}
_MEM=OrderedDict(); _MEM_BYTES=0; _MEM_LOCK=threading.Lock()
_MEM_MAX_BYTES=32*1024*1024
def _mem_get(key):
    with _MEM_LOCK:
        packed=_MEM.get(key)
        if packed is not None: _MEM.move_to_end(key)
        return packed
def _mem_put(key,packed):
    global _MEM_BYTES
    with _MEM_LOCK:
        old=_MEM.pop(key,None)
        if old is not None: _MEM_BYTES-=len(old)
        _MEM[key]=packed; _MEM_BYTES+=len(packed)
        while _MEM_BYTES>_MEM_MAX_BYTES and len(_MEM)>1:
            _,v=_MEM.popitem(last=False); _MEM_BYTES-=len(v)
def _unpack(packed):
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(packed))) as f: raw=f.read(8*1024*1024+1)
    if len(raw)>8*1024*1024: raise ValueError('too large')
    return json.loads(raw)

def persisted_result(fn):
    sig=inspect.signature(fn)
    @functools.wraps(fn)
    def wrapped(*args,**kwargs):
        from psx_app.database.turso import backend_name
        if backend_name()!='postgres': return fn(*args,**kwargs)
        from psx_app.database.schema import get_connection
        bound=sig.bind(*args,**kwargs);bound.apply_defaults()
        values={k:v for k,v in bound.arguments.items() if k!='self'}
        qual=fn.__module__+'.'+fn.__qualname__
        cache_version=CACHE_VERSION_OVERRIDES.get(qual)
        day='' if qual in DAY_INDEPENDENT else datetime.now(ZoneInfo('Asia/Karachi')).date().isoformat()
        key=hashlib.sha256(json.dumps([fn.__module__,fn.__qualname__,values,cache_version or '1.3.17',day],sort_keys=True,default=str).encode()).hexdigest()
        path=getattr(args[0],'db_path',None) if args else None
        with get_connection(path) as c:
            got=c.execute("SELECT r.value,(SELECT payload_json FROM analysis_cache WHERE cache_key=? AND revision=r.value) FROM psx_runtime r WHERE r.key='revision'",(key,)).fetchone()
            rev,row=got[0],(got[1],) if got[1] else None
        mem_key=key+':'+str(rev)
        packed=_mem_get(mem_key)
        if packed is not None:
            try: return _unpack(packed)
            except (ValueError,OSError): pass
        if row:
            try:
                result=_unpack(row[0]); _mem_put(mem_key,row[0]); return result
            except (ValueError,OSError): pass
        result=fn(*args,**kwargs)
        raw=json.dumps(result,separators=(',',':'),allow_nan=False).encode()
        if len(raw)>8*1024*1024: return result
        packed=base64.b64encode(gzip.compress(raw,compresslevel=1)).decode()
        if len(packed)>2*1024*1024: return result
        with get_connection(path) as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute("SELECT value FROM psx_runtime WHERE key='revision'").fetchone()[0]==rev:
                c.execute('INSERT INTO analysis_cache(cache_key,revision,payload_json,updated_at) VALUES (?,?,?,?) ON CONFLICT(cache_key) DO UPDATE SET revision=excluded.revision,payload_json=excluded.payload_json,updated_at=excluded.updated_at',(key,rev,packed,datetime.now(timezone.utc).isoformat()))
                c.execute('DELETE FROM analysis_cache WHERE cache_key NOT IN (SELECT cache_key FROM analysis_cache ORDER BY updated_at DESC,cache_key LIMIT 300)')
        _mem_put(mem_key,packed)
        return result
    return wrapped
