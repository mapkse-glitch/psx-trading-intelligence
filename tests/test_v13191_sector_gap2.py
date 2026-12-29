"""v1.3.191 Sector Cards heading->filter gap root-cause fix."""
import pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def test_no_label_wrapper_for_enhancer():
    js=(ROOT/"psx_app/static/sectorCards13109.js").read_text()
    assert '<label><select aria-label="Sector"' not in js
    assert '</select></label>' not in js
    assert '<select aria-label="Sector"' in js
    assert "Sector Cards - ${h(r.sector" in js
    assert "companies</span>" in js
def test_gap_collapsed():
    css=(ROOT/"psx_app/static/styles.css").read_text()
    assert ".sc-wrap13189 .card-header{margin-bottom:4px;padding-bottom:2px}" in css
    assert ".sc-wrap13189 .sc-filters13184{margin-top:0;align-items:center}" in css
    assert ".sc-wrap13189 .select-search-wrap1327{gap:0}" in css
    assert ".sc-wrap13189 .select-search-wrap1327>label{display:none}" in css
    # phone: search+select one row, not stacked
    assert ".sc-wrap13189 .select-search-group1329{flex-direction:row}" in css
def test_version():
    assert 'version="1.3.192"' in (ROOT/"psx_app/main.py").read_text()
    assert "1.3.192" in (ROOT/"psx_app/static/index.html").read_text()
