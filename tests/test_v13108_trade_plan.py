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
    assert '/tradePlan13108.js?v=1.3.108' in index
    assert 'psx-build-version" content="1.3.137' in index
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.137"') == 6
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.tradeplan13108.TradePlan13108.report': '1.3.128'" in cache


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
