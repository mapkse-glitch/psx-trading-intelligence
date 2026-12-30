import sqlite3, sys
sys.path.insert(0,'.')
from psx_app.services.market_performance import MarketPerformance, period_for
from datetime import date

def test_calendar_periods():
    assert period_for('2026-12-29','yearly','calendar')[:3]==('CY2026',date(2026,1,1),date(2026,12,31))
    assert period_for('2026-12-29','yearly','fiscal')[0]=='FY2027'
    assert period_for('2026-05-01','halfyear','calendar')[:3]==('CY2026-H1',date(2026,1,1),date(2026,6,30))
    assert period_for('2026-08-01','halfyear','calendar')[0]=='CY2026-H2'
    assert period_for('2026-09-01','ninemonth','calendar')[:3]==('CY2026-9M',date(2026,1,1),date(2026,9,30))
    assert period_for('2026-11-01','ninemonth','calendar') is None

def _db(tmp_path):
    db=str(tmp_path/'t.db'); c=sqlite3.connect(db)
    c.executescript('''CREATE TABLE equity_ohlcv(symbol TEXT,trade_date TEXT,close REAL,volume INTEGER);
    CREATE TABLE index_ohlcv(trade_date TEXT,close REAL);
    CREATE TABLE company_reference(list_name TEXT,symbol TEXT,company TEXT,sector TEXT);''')
    for sym,base,last in [('AAA',100,120),('BBB',50,40),('CCC',10,15)]:
        c.execute('INSERT INTO equity_ohlcv VALUES (?,?,?,?)',(sym,'2025-12-31',base,1000))
        c.execute('INSERT INTO equity_ohlcv VALUES (?,?,?,?)',(sym,'2026-12-29',last,2000))
    c.executemany('INSERT INTO index_ohlcv VALUES (?,?)',[('2025-12-31',1000),('2026-12-29',1100)])
    for lst,syms in [('KSE100',['AAA','BBB']),('COMP_LIST',['AAA','BBB','CCC'])]:
        for s in syms: c.execute('INSERT INTO company_reference VALUES (?,?,?,?)',(lst,s,s,'Cement'))
    c.commit(); return db

def test_calendar_year_kse100(tmp_path):
    r=MarketPerformance(_db(tmp_path)).report('yearly',basis='calendar',index='kse100')
    assert (r['selected'],r['start'],r['end'])==('CY2026','2026-01-01','2026-12-31')
    assert r['index']['pct']==10.0 and r['coverage']['eligible']==2

def test_allshare_universe_index_na(tmp_path):
    r=MarketPerformance(_db(tmp_path)).report('yearly',basis='calendar',index='allshare')
    assert r['index']['close'] is None and r['index']['pct'] is None
    assert r['coverage']['eligible']==3 and 'All Share' in r['index_name']
    assert any('N/A' in w for w in r['warnings'])

def test_fiscal_unchanged(tmp_path):
    r=MarketPerformance(_db(tmp_path)).report('yearly')
    assert r['selected']=='FY2027' and r['start']=='2026-07-01'
