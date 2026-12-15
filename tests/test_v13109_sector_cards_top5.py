"""v1.3.109: Sector Cards tab + Top5 accumulated tables.
Muhammad asked 13 Dec 2026 with a KPI-card reference image."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_sector_cards_wiring():
    routes = (ROOT / 'psx_app' / 'upgrade_routes.py').read_text()
    assert "'/market/sector-cards'" in routes
    tabs = (STATIC / 'market1321.js').read_text()
    assert "['sectorCards','Sector Cards']" in tabs
    assert tabs.index("'tradePlan'") < tabs.index("'sectorCards'") < tabs.index("'dailySummary'")
    index = (STATIC / 'index.html').read_text()
    assert '/sectorCards13109.js?v=1.3.119' in index
    assert 'psx-build-version" content="1.3.120' in index
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.120"') == 6
    css = (STATIC / 'styles.css').read_text()
    assert 'grid-template-columns:repeat(4,1fr)' in css  # max 4 per row
    assert 'sc-up13109' in css and 'sc-down13109' in css


def test_top5_accumulated():
    svc = (ROOT / 'psx_app' / 'services' / 'top5_service.py').read_text()
    assert 'def get_accumulated' in svc
    assert 'GROUP BY rate' in svc
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert '/api/top5/accumulated/{ticker}' in main
    app = (STATIC / 'app.js').read_text()
    assert 'Top 5 Single Volumes' in app
    assert 'Top 5 Accumulated Rates' in app
    assert 'start_date=2026-08-12' in app
