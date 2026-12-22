import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'

def _rows():
    txt = (STATIC / 'announcementXdData13161.js').read_text()
    return json.loads(re.search(r'=\s*(\[.*\])\s*;?\s*$', txt, re.S).group(1))

def test_mrns_row_added_universe_widened():
    rows = _rows()
    assert len(rows) == 1385
    mrns = [r for r in rows if r['symbol'] == 'MRNS']
    assert mrns == [{'symbol': 'MRNS', 'company': 'Mehran Sugar Mills Limited', 'period': 'Annual', 'year_ended': '2026-09-30', 'announcement_date': '2026-12-16', 'xd_date': '2027-01-18', 'cash_pct': 20.0}]
    assert rows[2]['symbol'] == 'MRNS'  # JDWS/MIRKS 18 Dec 2026 are newer

def test_version_13163():
    assert '1.3.174' in (ROOT / 'psx_app' / 'main.py').read_text()
    index = (STATIC / 'index.html').read_text()
    assert 'announcementXdData13161.js?v=1.3.174' in index
    assert 'v1.3.174' in index
