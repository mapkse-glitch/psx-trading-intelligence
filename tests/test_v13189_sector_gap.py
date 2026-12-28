"""v1.3.189 Sector Cards gap minimized (Muhammad 28 Dec 2026)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT/"psx_app/static/styles.css").read_text()
JS = (ROOT/"psx_app/static/sectorCards13109.js").read_text()

def test_wrap_class_applied():
    assert 'class="card sc-wrap13189"' in JS
    assert "Sector Cards -" in JS

def test_reduced_gaps():
    assert ".sc-wrap13189{padding:12px 16px 16px}" in CSS
    assert ".sc-wrap13189 .card-header{margin-bottom:6px;padding-bottom:6px}" in CSS
    assert ".sc-wrap13189 .sc-filters13184{margin:0 0 8px}" in CSS
    assert ".sc-wrap13189 .sc-card13109{padding:10px 14px 12px}" in CSS
    assert ".sc-wrap13189 .sc-head13109{gap:8px;margin-bottom:6px}" in CSS
    assert ".sc-wrap13189 .sc-icon13109{width:32px;height:32px" in CSS

def test_phone_fit_and_version():
    assert "@media(max-width:600px){.sc-wrap13189{padding:10px 12px 12px}" in CSS
    assert 'version="1.3.189"' in (ROOT/"psx_app/main.py").read_text()
    assert "1.3.189" in (ROOT/"psx_app/static/index.html").read_text()

def test_small_sector_label_removed_main_heading_kept():
    assert "<small>" not in JS
    assert "card.company||card.sector" not in JS
    assert "Sector Cards - ${h(r.sector||'')}" in JS
