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
    assert '<script src="/upcomingSchedule13142.js?v=1.3.143"></script>' in html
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
    assert read('psx_app/main.py').count('"1.3.147"') >= 6
def test_held_flag_logic_synthetic():
    import subprocess
    js = read('psx_app/static/upcomingSchedule13142.js')
    assert "panelGet1322('/api/broker-statements')" in js  # live at render
    assert 'Held in' in js and 'up-held13143' in js
    harness = """
const h=s=>String(s), fmtInt=n=>Number(n).toLocaleString('en-US');
""" + js.split('function upcomingDates13142')[0].split('const upcomingSchedule13142')[1].join(['const upcomingSchedule13142','']) + """
const data={'91404':{dates:[{holdings:[{s:'GCIL',q:5000},{s:'PSO',q:10500}]}]},
            '91269':{dates:[{holdings:[{s:'GCIL',q:2000}]}]}};
const held=upcomingHeld13143(data);
console.log(JSON.stringify(held));
console.log(upcomingHeldBadges13143({symbol:'GCIL'},held));
console.log(upcomingHeldBadges13143({symbol:'ZAL'},held)==='');
"""
    out = subprocess.run(['node','-e',harness],capture_output=True,text=True,timeout=30)
    assert out.returncode == 0, out.stderr
    assert '"GCIL":[{"account":"91404","q":5000},{"account":"91269","q":2000}]' in out.stdout
    assert 'Held in 91404 — 5,000 shares' in out.stdout
    assert 'Held in 91269 — 2,000 shares' in out.stdout
    assert out.stdout.strip().endswith('true')
