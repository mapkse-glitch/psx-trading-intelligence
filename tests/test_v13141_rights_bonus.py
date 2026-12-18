import json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()
def rows():
    s = read('psx_app/static/rightsBonusData13141.js')
    return json.loads(s[s.index('['):s.rindex(']') + 1])
def test_dataset_count_and_types():
    r = rows(); assert len(r) == 74
    assert sum(x['type'] == 'Rights' for x in r) == 43
    assert sum(x['type'] == 'Bonus' for x in r) == 31
def test_gcil_row():
    g = [x for x in rows() if x['symbol'] == 'GCIL']
    assert len(g) == 1 and g[0]['ratio_pct'] == '20.40%'
    assert g[0]['issue_price_rs'] == 10
    assert g[0]['entitlement_date'] == '2026-12-23'
    assert g[0]['book_closure'] == '2026-12-24'
def test_tab_wired_after_financials():
    rec = read('psx_app/static/records1339.js')
    assert "['rightsbonus','Rights & Bonus Issues']" in rec
    assert rec.index("'financials'") < rec.index("'rightsbonus'") < rec.index("'finresults'")
    assert 'renderRightsBonus13141' in rec
    html = read('psx_app/static/index.html')
    assert '<script src="/rightsBonusData13141.js?v=1.3.142"></script>' in html
    assert '<script src="/rightsBonus13141.js?v=1.3.142"></script>' in html
def test_version():
    assert read('psx_app/main.py').count('"1.3.152"') >= 6
