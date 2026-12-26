"""v1.3.183 IPO conditional formatting: high green, low red, % pill."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_ipo_color_classes_cards_and_table():
    js = (ROOT / "psx_app/static/ipos13180.js").read_text()
    # cards + ranking both
    assert js.count("ipo-high13183") >= 2 and js.count("ipo-low13183") >= 2
    assert "ipo-pct13183" in js and "iposSignCls13183" in js
    assert "v>0?'pos ipo-up13183':v<0?'neg ipo-down13183'" in js
    assert "ipo-year13183" in js and "ipo-board13183" in js
    assert "ipo-current13183" in js and "ipo-top13183" in js
    # zero extra server call, skeleton unchanged
    assert js.count("panelGet1322('/api/v139/records/ipos')") == 1
    assert "skeleton139('Loading IPOs…')" in js

def test_ipo_exact_colors_and_version():
    css = (ROOT / "psx_app/static/styles.css").read_text()
    assert ".ipo-high13183{color:#03D815" in css
    assert ".ipo-low13183{color:#F63131" in css
    assert ".ipo-pct13183.ipo-up13183{color:#03D815" in css
    assert ".ipo-pct13183.ipo-down13183{color:#F63131" in css
    assert 'version="1.3.183"' in (ROOT / "psx_app/main.py").read_text()
    assert "1.3.183" in (ROOT / "psx_app/static/index.html").read_text()
