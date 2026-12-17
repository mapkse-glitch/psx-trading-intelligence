import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()
def rb_rows():
    s = read('psx_app/static/rightsBonusData13141.js')
    return json.loads(s[s.index('['):s.rindex(']') + 1])
def test_tab_wired_after_rightsbonus():
    rec = read('psx_app/static/records1339.js')
    assert "['upcoming','Upcoming Schedule']" in rec
    assert rec.index("'rightsbonus'") < rec.index("'upcoming'") < rec.index("'finresults'")
    assert 'renderUpcomingSchedule13142' in rec
    html = read('psx_app/static/index.html')
    assert '<script src="/upcomingSchedule13142.js?v=1.3.142"></script>' in html
    assert '<script src="/rightsBonusData13141.js?v=1.3.142"></script>' in html
def test_gcil_timetable_enriched():
    g = [x for x in rb_rows() if x['symbol'] == 'GCIL'][0]
    assert g['rights_trading_start'] == '2026-12-29'
    assert g['rights_trading_end'] == '2027-01-12'
    assert g['last_payment_date'] == '2027-01-19'
    assert g['allotment_date'] == '2027-02-02'
    assert g['total_amount'] == 'Rs 1.164 billion'
def test_upcoming_only_logic():
    js = read('psx_app/static/upcomingSchedule13142.js')
    assert 'upcomingEvents13142' in js
    assert 'DIVIDENDS_1339' in js and 'rightsBonusData13141()' in js
    assert "dates[dates.length-1]<today" in js  # drops off when all dates pass
    assert 'Important Dates' in js
def test_version():
    assert read('psx_app/main.py').count('"1.3.142"') >= 6
