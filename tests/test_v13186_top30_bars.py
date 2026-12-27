import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding='utf-8', errors='ignore')


def test_version_and_wiring():
    assert 'content="1.3.188"' in read('psx_app/static/index.html')
    assert 'version="1.3.188"' in read('psx_app/main.py')
    assert 'top30Bars13186.js?v=1.3.188' in read('psx_app/static/index.html')
    assert "'top30Gainers','Top 10 Gainers & Losers'" in read(
        'psx_app/static/market1321.js')
    assert 'renderTop30Bars13186' in read('psx_app/static/upgrade139.js')
    assert "/market/top30-bars" in read('psx_app/upgrade_routes.py')
    assert 'Top30Bars13186.report' in read(
        'psx_app/services/result_cache.py')
    js = read('psx_app/static/top30Bars13186.js')
    for label in ('Day over Day', 'Week over Week', 'Month over Month',
                  'Quarter over Quarter', 'Year over Year',
                  'Specific Period', 'All Sectors', 'upcomingHeld13143'):
        assert label in js


def _db(tmp_path):
    db = tmp_path / 't.db'
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE equity_ohlcv (symbol TEXT, trade_date TEXT,"
              " open REAL, high REAL, low REAL, close REAL,"
              " avg_price REAL, volume REAL)")
    c.execute("CREATE TABLE company_reference (list_name TEXT,"
              " symbol TEXT, company TEXT, sector TEXT)")
    rows = [
        # AAA +10% DoD, BBB +5%, CCC -2% excluded, DDD split case
        ('AAA', '2026-12-23', 100), ('AAA', '2026-12-24', 110),
        ('BBB', '2026-12-23', 50), ('BBB', '2026-12-24', 52.5),
        ('CCC', '2026-12-23', 100), ('CCC', '2026-12-24', 98),
        ('AAA', '2026-11-24', 80), ('BBB', '2026-11-24', 50),
        ('CCC', '2026-11-24', 90),
    ]
    c.executemany("INSERT INTO equity_ohlcv VALUES (?,?,0,0,0,?,0,1000)",
                  rows)
    c.executemany("INSERT INTO company_reference VALUES ('SECTOR_WISE',"
                  "?,?,?)",
                  [('AAA', 'A Co', 'Cement'), ('BBB', 'B Co', 'Banks'),
                   ('CCC', 'C Co', 'Cement')])
    c.commit()
    c.close()
    return str(db)


def test_dod_ranking_and_sector(tmp_path, monkeypatch):
    monkeypatch.setenv('PSX_CACHE_DISABLE', '1')
    from psx_app.services.top30bars13186 import Top30Bars13186
    svc = Top30Bars13186(_db(tmp_path))
    r = svc.report('dod', 'ALL')
    assert [x['symbol'] for x in r['rows']] == ['AAA', 'BBB']
    assert [x['symbol'] for x in r['gainers']] == ['AAA', 'BBB']
    assert [x['symbol'] for x in r['losers']] == ['CCC']
    assert r['losers'][0]['pct'] == -2.0 and r['losers'][0]['rank'] == 1
    assert r['rows'][0]['pct'] == 10.0 and r['rows'][0]['rank'] == 1
    assert r['sectors'] == ['Banks', 'Cement']
    r2 = svc.report('dod', 'Banks')
    assert [x['symbol'] for x in r2['rows']] == ['BBB']
    r3 = svc.report('mom', 'ALL')
    assert r3['rows'][0]['symbol'] == 'AAA'
    assert r3['rows'][0]['pct'] == 37.5
    r4 = svc.report('specific', 'ALL', '2026-11-24', '2026-12-24')
    assert r4['rows'][0]['pct'] == 37.5


def test_months_before():
    from datetime import date
    from psx_app.services.top30bars13186 import _months_before
    assert _months_before(date(2026, 12, 24), 1) == date(2026, 11, 24)
    assert _months_before(date(2026, 12, 24), 12) == date(2025, 12, 24)
    assert _months_before(date(2026, 1, 31), 1) == date(2025, 12, 31)
    assert _months_before(date(2026, 3, 31), 1) == date(2026, 2, 28)
