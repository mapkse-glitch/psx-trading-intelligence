"""v1.3.190 Sector Cards heading small Sector label removed, filters up."""
import pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def test_small_sector_label_under_heading_gone():
    js=(ROOT/"psx_app/static/sectorCards13109.js").read_text()
    assert "<label>Sector <select" not in js
    assert 'aria-label="Sector"' in js
    assert "Sector Cards - ${h(r.sector" in js  # main heading kept
    assert "sc-company" not in js  # v189 card label stays removed
def test_filters_moved_up():
    css=(ROOT/"psx_app/static/styles.css").read_text()
    assert ".sc-wrap13189 .card-header{margin-bottom:2px;padding-bottom:4px}" in css
    assert ".sc-wrap13189 .sc-filters13184{margin-top:0" in css
    assert ".sc-wrap13189{padding:12px 16px 16px}" in css  # v189 kept
def test_version():
    assert 'version="1.3.190"' in (ROOT/"psx_app/main.py").read_text()
    assert "1.3.190" in (ROOT/"psx_app/static/index.html").read_text()
