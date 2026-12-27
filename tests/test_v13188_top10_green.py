"""v1.3.188 Top 10: tables removed, gainers green shades dark->light."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
JS = (ROOT/"psx_app/static/top30Bars13186.js").read_text()

def test_no_table_markup():
    assert "<table" not in JS and "table-wrap" not in JS and "top30-table" not in JS

def test_gainers_green_shades_dark_to_light():
    m = re.search(r":\[\[([0-9,\[\]]+)\]\]", JS)
    stops = [tuple(map(int, s.split(","))) for s in m.group(1).split("],[")]
    assert len(stops) == 10
    for r, g, b in stops:  # green dominant family only
        assert g > r and g > b
    lum = [0.2126*r + 0.7152*g + 0.0722*b for r, g, b in stops]
    assert lum == sorted(lum) and lum[0] < lum[-1]  # rank1 darkest -> rank10 lightest
    assert (3, 216, 21) in stops  # dashboard green #03D815 in family

def test_losers_red_and_held_beside_symbol_and_version():
    assert "[127,29,29]" in JS
    assert "top10-sym13187\">${h(x.symbol)}${top30Held13186(x.symbol)}" in JS
    assert 'version="1.3.188"' in (ROOT/"psx_app/main.py").read_text()
    assert "1.3.188" in (ROOT/"psx_app/static/index.html").read_text()
