import sqlite3, sys
sys.path.insert(0,'.')
from psx_app.services.market_performance import MarketPerformance, ALLSHARE_YEAR_END_CLOSES

def test_official_values():
    assert ALLSHARE_YEAR_END_CLOSES=={
        2021:('2021-12-31',30726.52),2022:('2022-12-30',27533.00),
        2023:('2023-12-29',41916.27),2024:('2024-12-31',72170.67),
        2025:('2025-12-31',104614.51),2026:('2026-12-31',100769.66)}

def _db(tmp_path):
    db=str(tmp_path/'t.db'); c=sqlite3.connect(db)
    c.executescript('''CREATE TABLE equity_ohlcv(symbol TEXT,trade_date TEXT,close REAL,volume INTEGER);
    CREATE TABLE index_ohlcv(trade_date TEXT,close REAL);
    CREATE TABLE company_reference(list_name TEXT,symbol TEXT,company TEXT,sector TEXT);''')
    for d,close in [('2024-12-31',100),('2025-12-31',120),('2026-06-30',130),('2026-12-29',140)]:
        c.execute('INSERT INTO equity_ohlcv VALUES (?,?,?,?)',('AAA',d,close,1000))
        c.execute('INSERT INTO index_ohlcv VALUES (?,?)',(d,1000))
    c.execute('INSERT INTO company_reference VALUES (?,?,?,?)',('COMP_LIST','AAA','AAA','Cement'))
    c.execute('INSERT INTO company_reference VALUES (?,?,?,?)',('KSE100','AAA','AAA','Cement'))
    c.commit(); return db

def test_yearly_calendar_2025_real_change(tmp_path):
    r=MarketPerformance(_db(tmp_path)).report('yearly',key='CY2025',basis='calendar',index='allshare')
    assert r['index']['close']==104614.51 and r['index']['date']=='2025-12-31'
    assert r['index']['baseline']==72170.67 and r['index']['baseline_date']=='2024-12-31'
    assert abs(r['index']['change']-32443.84)<0.01
    assert abs(r['index']['pct']-44.956)<0.01
    assert 'PSX 5 Years' in r['index']['source']

def test_2026_official_close(tmp_path):
    r=MarketPerformance(_db(tmp_path)).report('yearly',key='CY2026',basis='calendar',index='allshare')
    assert r['index']['close']==100769.66 and r['index']['date']=='2026-12-31'
    assert r['index']['baseline']==104614.51
    assert abs(r['index']['change']-(-3844.85))<0.01
    assert abs(r['index']['pct']-(-3.675))<0.01

def test_other_periods_stay_na(tmp_path):
    db=_db(tmp_path)
    for kind in ('daily','monthly','halfyear','ninemonth'):
        r=MarketPerformance(db).report(kind,basis='calendar',index='allshare')
        assert r['index']['close'] is None, kind
    r=MarketPerformance(db).report('yearly',basis='fiscal',index='allshare')
    assert r['index']['close'] is None
