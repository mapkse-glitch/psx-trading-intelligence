import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'

def test_jdws_final_dividend_added():
    txt = (STATIC / 'dividendsData1339.js').read_text()
    rows = json.loads(txt.split('const DIVIDENDS_1339=', 1)[1].strip()[:-1])
    assert len(rows) == 1414
    jdws = [r for r in rows if r['symbol'] == 'JDWS' and r['announcement_date'] == '2026-12-18']
    assert len(jdws) == 1
    r = jdws[0]
    assert r['type'] == 'Final' and r['dps'] == 10.0 and r['cash_pct'] == 100.0
    assert r['ex_date'] == '2027-01-11' and r['fy_ended'] == '2026-09-30'
    assert r['price_before_ex'] is None and r['price_after_ex'] is None
    assert 'provisional' in r['note']

def test_jdws_mirks_announcements_added():
    txt = (STATIC / 'announcementXdData13161.js').read_text()
    rows = json.loads(re.search(r'=\s*(\[.*\])\s*;?\s*$', txt, re.S).group(1))
    assert len(rows) == 1385
    assert rows[0] == {'symbol': 'JDWS', 'company': 'JDW Sugar Mills Limited', 'period': 'Annual', 'year_ended': '2026-09-30', 'announcement_date': '2026-12-18', 'xd_date': '2027-01-11', 'cash_pct': 100.0}
    assert rows[1] == {'symbol': 'MIRKS', 'company': 'Mirpurkhas Sugar Mills Limited', 'period': 'Annual', 'year_ended': '2026-09-30', 'announcement_date': '2026-12-18', 'xd_date': None, 'cash_pct': None}

def test_version_13164():
    assert '1.3.170' in (ROOT / 'psx_app' / 'main.py').read_text()
    index = (STATIC / 'index.html').read_text()
    assert 'dividendsData1339.js?v=1.3.170' in index
    assert 'announcementXdData13161.js?v=1.3.170' in index
    assert 'v1.3.170' in index
