"""v1.3.107: Market Signals — breadth (idea 6), volume climax/dry-up
(idea 7), lock-streak follow-through (idea 8). Muhammad approved all
three on 12 Dec 2026."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_signals_service_shape():
    src = (ROOT / 'psx_app' / 'services' / 'signals13107.py').read_text()
    for key in ('breadth', 'volume_signals', 'lock_follow_through',
                'thrust_10', 'pct_above_50dma', 'climax_up',
                'climax_down', 'dry_up', 'ad_line'):
        assert key in src


def test_signals_route_and_tab():
    routes = (ROOT / 'psx_app' / 'upgrade_routes.py').read_text()
    assert "'/market/signals'" in routes
    tabs = (STATIC / 'market1321.js').read_text()
    assert "['signals','Market Signals']" in tabs
    assert tabs.index("'positioning'") < tabs.index("'signals'") < tabs.index("'dailySummary'")
    upgrade = (STATIC / 'upgrade139.js').read_text()
    assert "m.tab==='signals'" in upgrade
    index = (STATIC / 'index.html').read_text()
    assert '/signals13107.js?v=1.3.107' in index
    assert 'psx-build-version" content="1.3.107' in index
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.107"') == 6
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.signals13107.Signals13107.report': '1.3.107'" in cache


def test_lock_side_estimate():
    from psx_app.services.signals13107 import _lock_side
    assert _lock_side(110.0, 100.0) == 'upper'   # 10% limit
    assert _lock_side(90.0, 100.0) == 'lower'
    assert _lock_side(105.0, 100.0) is None
    assert _lock_side(6.0, 5.0) == 'upper'       # PKR 1 floor
    assert _lock_side(4.0, 5.0) == 'lower'
    assert _lock_side(None, 100.0) is None
