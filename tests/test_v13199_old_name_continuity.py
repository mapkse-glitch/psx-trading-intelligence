import sqlite3, sys
sys.path.insert(0, '.')
from psx_app.services import symbol_alias
from psx_app.services.market_explorer import MarketExplorer
from psx_app.services.symbol_insights import SymbolInsights
from psx_app.services.market_analytics1335 import MarketAnalytics1335

def _db(tmp_path):
    db = str(tmp_path / 't.db'); c = sqlite3.connect(db)
    c.executescript('''
    CREATE TABLE equity_ohlcv(id INTEGER PRIMARY KEY,trade_date TEXT,symbol TEXT,volume INTEGER,
      pr_close REAL,open REAL,high REAL,low REAL,close REAL,avg_price REAL);
    CREATE TABLE index_ohlcv(id INTEGER PRIMARY KEY,trade_date TEXT,volume INTEGER,
      pr_close REAL,open REAL,high REAL,low REAL,close REAL);
    CREATE TABLE company_reference(list_name TEXT,symbol TEXT,company TEXT,sector TEXT);
    CREATE TABLE futures_ohlcv(id INTEGER PRIMARY KEY,trade_date TEXT,contract_symbol TEXT,
      base_symbol TEXT,contract_month TEXT,volume INTEGER,pr_close REAL,open REAL,high REAL,
      low REAL,close REAL,avg_price REAL);
    CREATE TABLE top5_volume_records(trade_date TEXT,ticker TEXT,rank INTEGER,rate REAL,volume INTEGER,trades INTEGER);
    ''')
    rows = [
        ('2026-12-24','ACPL',240),('2026-12-28','ACPL',245),('2026-12-29','FALCON',246),('2026-12-30','FALCON',248),
        ('2026-12-28','LSEVL',2.1),('2026-12-29','MVL',2.07),
        ('2026-11-27','LOTCHEM',30),('2026-11-30','NOVENTRA',31),
        ('2026-12-30','PPL',196.43),
    ]
    for d,s,close in rows:
        c.execute('INSERT INTO equity_ohlcv(trade_date,symbol,volume,pr_close,open,high,low,close,avg_price) VALUES (?,?,?,?,?,?,?,?,?)',
                  (d,s,1000,close-1,close,close+1,close-1,close,close))
        c.execute('INSERT OR IGNORE INTO index_ohlcv(trade_date,volume,pr_close,open,high,low,close) VALUES (?,0,100,100,101,99,100)',(d,))
    c.commit(); return db

def test_resolve_old_name_and_symbol():
    assert symbol_alias.resolve('Attock Cement')['current'] == 'FALCON'
    assert symbol_alias.resolve('ACPL')['symbols'] == ['ACPL','FALCON']
    assert symbol_alias.resolve('FALCON')['symbols'] == ['ACPL','FALCON']
    assert symbol_alias.resolve('LSE Ventures')['current'] == 'MVL'
    assert symbol_alias.resolve('PPL')['changed'] is False
    assert symbol_alias.resolve('ZZZZ')['current'] == 'ZZZZ'

def test_explorer_union_and_date_filter(tmp_path):
    db = _db(tmp_path); ex = MarketExplorer(db)
    r = ex.symbol('Attock Cement', n=50)
    assert r['symbol'] == 'FALCON' and r['count'] == 4
    assert [x['symbol'] for x in reversed(r['rows'])] == ['ACPL','ACPL','FALCON','FALCON']
    assert r['alias_info']['eras'][0]['first_record'] == '2026-12-24'
    assert r['alias_info']['eras'][0]['last_record'] == '2026-12-28'
    assert r['company']['name'] == 'Falcon Cement Limited'
    before = ex.symbol('ACPL', n=50, end='2026-12-28')
    assert before['count'] == 2 and before['last'] == '2026-12-28'
    after = ex.symbol('FALCON', n=1, end='2026-12-30')
    assert after['count'] == 1 and after['rows'][0]['symbol'] == 'FALCON'

def test_insights_and_analytics_union(tmp_path):
    db = _db(tmp_path)
    r = SymbolInsights(db).report('ACPL', sessions=50)
    assert r['symbol'] == 'FALCON' and r['windows']['all']['count'] == 4
    assert r['alias_info']['steps'][-1]['date'] == '2026-12-29'
    a = MarketAnalytics1335(db).symbol_chart('Lotte Chemical', sessions=50)
    assert a['symbol'] == 'NOVENTRA' and len(a['rows']) == 2
    h = MarketAnalytics1335(db).high_low('MVL')
    assert h['first'] == '2026-12-28' and h['alias_info']['eras'][0]['symbol'] == 'LSEVL'
