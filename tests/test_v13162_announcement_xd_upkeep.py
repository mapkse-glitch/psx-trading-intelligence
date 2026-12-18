import collections, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'

def _rows():
    txt = (STATIC / 'announcementXdData13161.js').read_text()
    return json.loads(re.search(r'=\s*(\[.*\])\s*;?\s*$', txt, re.S).group(1))

def test_duplicates_cleaned_except_ssgc_restatement():
    rows = _rows()
    assert len(rows) == 1385
    c = collections.Counter((r['symbol'], r['period'], r['year_ended']) for r in rows if r['period'])
    dups = {k: v for k, v in c.items() if v > 1}
    assert dups == {('SSGC', 'Third Quarter', '2024-03-31'): 2}
    ssgc = sorted(r['announcement_date'] for r in rows if r['symbol'] == 'SSGC' and r['period'] == 'Third Quarter' and r['year_ended'] == '2024-03-31')
    assert ssgc == ['2024-04-30', '2025-02-24']

def test_earliest_announcement_kept():
    rows = _rows()
    luck = [r for r in rows if r['symbol'] == 'LUCK' and r['period'] == 'Annual' and r['year_ended'] == '2026-06-30']
    assert len(luck) == 1 and luck[0]['announcement_date'] == '2026-08-10' and luck[0]['xd_date'] == '2026-09-17'

def test_version_13162():
    assert '1.3.167' in (ROOT / 'psx_app' / 'main.py').read_text()
    index = (STATIC / 'index.html').read_text()
    assert 'announcementXdData13161.js?v=1.3.167' in index
    assert 'v1.3.167' in index
