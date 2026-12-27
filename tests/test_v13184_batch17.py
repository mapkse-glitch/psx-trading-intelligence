from pathlib import Path
R=Path(__file__).resolve().parents[1]
def read(p): return (R/p).read_text()
def test_version():
    assert 'content="1.3.187"' in read('psx_app/static/index.html')
    assert 'version="1.3.187"' in read('psx_app/main.py')
def test_ledger_total_colour():
    t=read('psx_app/static/brokerStatement1382.js')
    assert "Statement Total as printed: <span" in t and "'pos'" in t and "'neg'" in t
def test_notes_removed():
    assert 'Price limits are close-based estimates' not in read('psx_app/static/insights1328.js')
    assert 'r.index_note' not in read('psx_app/static/insights1328.js')
    a=read('psx_app/static/analytics1335.js')
    assert 'Index summary uses the exact' not in a
    assert 'Monthly close vs previous calendar' not in a
    assert 'vs previous close' not in read('psx_app/static/marketWrap1399.js')
    assert 'Estimated using imported prices' not in read('psx_app/static/records1339.js')
def test_xaxis_every_date_and_default():
    t=read('psx_app/static/volumeIndex1339.js')
    assert 'x-date13184' in t and 'i%step' not in t and 'rotate(-45' in t
    assert 'e.setMonth(e.getMonth()-2)' in t
def test_alignment_css():
    c=read('psx_app/static/styles.css')
    for s in ['.symbol-filter-row1317 .filter-bar','.kse100-filters1381{flex-wrap:nowrap','.sc-filters13184{flex-wrap:nowrap','.ipo-filter13180{flex-wrap:nowrap','.volume-layout13184{','.volume-charts13184{grid-area:charts','.analytic-label-high1337{fill:#03D815;font-weight:800','.analytic-label-low1337{fill:#F63131;font-weight:800']:
        assert s in c,s
def test_speed_cache():
    t=read('psx_app/services/result_cache.py')
    assert 'DAY_INDEPENDENT' in t and "day='' if qual in DAY_INDEPENDENT" in t
    assert '300000' in read('psx_app/static/market1321.js')
