"""v1.3.110: Sector Cards Daily / Month / Quarter / Year buttons with flip."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_period_buttons_and_flip():
    js = (STATIC / 'sectorCards13109.js').read_text()
    for label in ('DoD', 'WoW', 'MoM', 'QoQ', 'YoY'):
        assert label in js
    assert 'sc-flip13110' in js
    css = (STATIC / 'styles.css').read_text()
    assert '@keyframes scFlip13110' in css
    assert 'rotateY' in css
    svc = (ROOT / 'psx_app' / 'services' / 'sectorcards13109.py').read_text()
    assert '("month", 1), ("quarter", 3), ("year", 12)' in svc
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "SectorCards13109.report': '1.3.128'" in cache
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.165"') == 6


def test_stale_symbols_hidden():
    svc = (ROOT / 'psx_app' / 'services' / 'sectorcards13109.py').read_text()
    assert 'LIMIT 3' in svc  # last 3 sessions
    assert 'card["trade_date"] < cutoff' in svc
