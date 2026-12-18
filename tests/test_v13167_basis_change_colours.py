"""Basis Change colours fix (v1.3.167).

Muhammad's rule: difference decreased (change < 0) = GREEN #03D815,
difference increased (change > 0) = RED #F63131. Live v1.3.166 showed
the opposite (SAZEW +0.81 green, negatives red) because the generic
sign colouring in display1311.js (enhanceDisplay1311) repainted every
table cell positive=pos/negative=neg after render, overriding the
Basis Change mapping. The Basis Change table now carries the
basis-change13167 class and enhanceDisplay1311 skips it.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "psx_app/static/app.js").read_text()
DISPLAY = (ROOT / "psx_app/static/display1311.js").read_text()
CSS = (ROOT / "psx_app/static/styles.css").read_text()
MAIN = (ROOT / "psx_app/main.py").read_text()
INDEX = (ROOT / "psx_app/static/index.html").read_text()


def test_version():
    assert MAIN.count('"1.3.167"') >= 6
    assert 'content="1.3.167"' in INDEX
    assert "/app.js?v=1.3.167" in INDEX
    assert "/display1311.js?v=1.3.167" in INDEX


def test_exact_colour_mapping():
    # change < 0 (decreased) -> pos; change > 0 (increased) -> neg; 0 neutral
    assert 'const colour = v => v == null || v === 0 ? "" : (v < 0 ? "pos" : "neg");' in APP
    assert "Green = difference decreased, red = difference increased" in APP
    # pos/neg are exactly Muhammad's colours, never changed
    assert "--pos-green: #03D815;" in CSS
    assert "--neg-red: #F63131;" in CSS
    assert ".pos {\n  color: var(--pos-green) !important;" in CSS
    assert ".neg {\n  color: var(--neg-red) !important;" in CSS


def test_generic_sign_colouring_cannot_invert_basis_change():
    # Table is marked, and the generic enhancer skips marked tables.
    assert 'class="data-table basis-change13167"' in APP
    assert "table.classList.contains('basis-change13167')" in DISPLAY
    # The generic rule that caused the inversion is still present for
    # other tables, so the exemption above is what protects this tab.
    assert "cell.classList.toggle('pos',value>0)" in DISPLAY
