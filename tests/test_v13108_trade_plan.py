"""v1.3.108: Trade Plan — next-day entry/profit-book/short/cover
levels combining all the ideas. Muhammad asked 13 Dec 2026."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_trade_plan_shape():
    src = (ROOT / 'psx_app' / 'services' / 'tradeplan13108.py').read_text()
    for key in ('buy_entry', 'profit_book', 'stop_loss', 'short_sell',
                'short_cover', 'expected_move', 'reasons'):
        assert f'"{key}"' in src
    routes = (ROOT / 'psx_app' / 'upgrade_routes.py').read_text()
    assert "'/market/trade-plan'" in routes
    tabs = (STATIC / 'market1321.js').read_text()
    assert "['tradePlan','Trade Plan']" in tabs
    assert tabs.index("'signals'") < tabs.index("'tradePlan'") < tabs.index("'dailySummary'")
    index = (STATIC / 'index.html').read_text()
    assert '/tradePlan13108.js?v=1.3.170' in index
    assert 'psx-build-version" content="1.3.170' in index
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.170"') == 6
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.tradeplan13108.TradePlan13108.report': '1.3.139'" in cache


def test_pivots_and_actions():
    from psx_app.services.tradeplan13108 import _action, _pivots
    piv = _pivots(110.0, 100.0, 105.0)
    assert piv['pivot'] == 105.0
    assert piv['r1'] == 110.0 and piv['s1'] == 100.0
    assert piv['r2'] == 115.0 and piv['s2'] == 95.0
    assert _action(3)[0] == 'BUY'
    assert _action(-3)[0] == 'SHORT SELL'
    assert _action(1)[0] == 'BUY ON DIP'
    assert _action(-1)[0] == 'SELL ON RISE'
    assert _action(0)[0] == 'HOLD'


def test_held_badge_logic_synthetic():
    """v1.3.144: held-symbol badge on Trade Plan rows (Muhammad
    17 Dec 2026), live holdings, never baked."""
    import subprocess
    js = (STATIC / 'tradePlan13108.js').read_text()
    assert "panelGet1322('/api/broker-statements')" in js  # live at render
    assert 'tp-held-row13144' in js and 'Held in' in js
    css = (STATIC / 'styles.css').read_text()
    assert '.tp-held-badge13144{background:#03D815' in css
    harness = """
const h=s=>String(s), fmtInt=n=>Number(n).toLocaleString('en-US');
""" + js.split('function tradePlanSearch13108')[0] + """
const data={'91404':{dates:[{holdings:[{s:'PSO',q:10500},{s:'DGKC',q:5000}]}]},
            '91269':{dates:[{holdings:[{s:'PSO',q:11000},{s:'SAZEW',q:500}]}]}};
const held=tpHeld13144(data);
console.log(JSON.stringify(held));
console.log(tpHeldBadges13144({symbol:'PSO'},held));
console.log(tpHeldBadges13144({symbol:'UBL'},held)==='');
console.log(tpHeldBadges13144({symbol:'PSO'},null)==='');
"""
    out = subprocess.run(['node', '-e', harness], capture_output=True,
                         text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert '"PSO":[{"account":"91404","q":10500},{"account":"91269","q":11000}]' in out.stdout
    assert 'Held in 91404 — 10,500 shares' in out.stdout
    assert 'Held in 91269 — 11,000 shares' in out.stdout
    assert out.stdout.strip().endswith('true\ntrue')


def test_filter_bar_compact_one_line():
    """v1.3.153: three filter boxes smaller, one line at all widths,
    identical structure (no visible labels to misalign)."""
    js = (STATIC / 'tradePlan13108.js').read_text()
    bar = js[js.index('<div class="tp-filters13140">'):]
    bar = bar[:bar.index('</div>')]
    assert '<label' not in bar
    assert 'pos-filters13106' not in bar
    assert 'placeholder="Search Symbol"' in bar
    assert 'aria-label="Sector"' in bar and '>All Sectors<' in bar
    assert 'aria-label="Action"' in bar and '>All Actions (' in bar
    assert bar.count('<input') == 1 and bar.count('<select') == 2
    css = (STATIC / 'styles.css').read_text()
    block = css[css.index('.tp-filters13140{'):css.index('/* v1.3.142')]
    assert 'flex-wrap:nowrap' in block and 'min-width:0' in block
    assert 'height:34px' in block and 'height:32px' in block
    assert 'font-size:13px' in block
