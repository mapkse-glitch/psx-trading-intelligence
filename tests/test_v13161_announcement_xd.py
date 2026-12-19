import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'

def test_announcement_xd_tab_last_in_records():
    records = (STATIC / 'records1339.js').read_text()
    assert records.index('finresults') < records.index('announcementxd')
    assert 'Announcement & XD Dates' in records
    assert 'renderAnnouncementXd13161' in records

def test_announcement_xd_filters_no_year():
    js = (STATIC / 'announcementXd13161.js').read_text()
    for label in ['Company', 'Period', 'Annual', 'First Quarter', 'Half Year', 'Third Quarter']:
        assert label in js
    assert 'Filter by year' not in js
    for col in ['Symbol', 'Year Ended', 'Announcement Date', 'XD Date']:
        assert col in js
    assert "'N/A'" in js

def test_announcement_xd_data_last_3_years():
    txt = (STATIC / 'announcementXdData13161.js').read_text()
    rows = json.loads(re.search(r'=\s*(\[.*\])\s*;?\s*$', txt, re.S).group(1))
    assert len(rows) == 1385
    assert all('2024-01-01' <= r['announcement_date'] <= '2026-12-31' for r in rows)
    periods = {r['period'] for r in rows}
    assert {'Annual', 'First Quarter', 'Half Year', 'Third Quarter'} <= periods
    assert sum(1 for r in rows if r['xd_date']) == 353
    assert all(r['xd_date'] is None or r['xd_date'] > r['announcement_date'] for r in rows)

def test_version_13161():
    assert '1.3.169' in (ROOT / 'psx_app' / 'main.py').read_text()
    index = (STATIC / 'index.html').read_text()
    assert 'announcementXd13161.js?v=1.3.169' in index
    assert 'v1.3.169' in index
