"""v1.3.106: Basis & Positioning (ideas 1, 2, 3), Relative Strength
(idea 5) and the Muse Forecast basis input (idea 9) — Muhammad
approved all five on 12 Dec 2026."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_positioning_service_shape():
    src = (ROOT / 'psx_app' / 'services' / 'positioning13106.py').read_text()
    for key in ('basis', 'basis_pct', 'basis_z', 'implied_rate_pct',
                'spread_vs_reference', 'days_to_expiry', 'fut_share_pct',
                'fut_share_change_pp', 'buildup', 'basis_history',
                'relative_strength'):
        assert f'"{key}"' in src
    assert 'REFERENCE_RATE_PCT = 12.0' in src
    for label in ('Long buildup', 'Short buildup', 'Short covering',
                  'Long unwinding'):
        assert label in src


def test_positioning_route_and_tab():
    routes = (ROOT / 'psx_app' / 'upgrade_routes.py').read_text()
    assert "'/market/positioning'" in routes
    tabs = (STATIC / 'market1321.js').read_text()
    assert "['positioning','Basis & Positioning']" in tabs
    assert tabs.index("'marketWrap'") < tabs.index("'positioning'") < tabs.index("'dailySummary'")
    upgrade = (STATIC / 'upgrade139.js').read_text()
    assert "m.tab==='positioning'" in upgrade
    index = (STATIC / 'index.html').read_text()
    assert '/positioning13106.js?v=1.3.106' in index
    assert 'psx-build-version" content="1.3.107' in index
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.107"') == 6


def test_basis_odds_and_forecast_wiring():
    src = (ROOT / 'psx_app' / 'services' / 'positioning13106.py').read_text()
    assert 'def basis_odds' in src
    assert 'extreme premium' in src and 'extreme discount' in src
    tech = (ROOT / 'psx_app' / 'services' / 'technical_service.py').read_text()
    assert 'basis_odds' in tech and '"basis": basis' in tech
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.technical_service.TechnicalService.get_muse_forecast': '1.3.106'" in cache
    assert "'psx_app.services.positioning13106.Positioning13106.report': '1.3.106'" in cache
    app = (STATIC / 'app.js').read_text()
    assert 'Basis (z-score)' in app and 'basisCell' in app


def test_buildup_classification():
    from psx_app.services.positioning13106 import _buildup, _zscore
    assert _buildup(1.5, 3.0) == 'Long buildup'
    assert _buildup(-1.5, 3.0) == 'Short buildup'
    assert _buildup(1.5, -3.0) == 'Short covering'
    assert _buildup(-1.5, -3.0) == 'Long unwinding'
    assert _buildup(1.5, 0.05) == 'Flat'
    assert _buildup(None, 3.0) is None
    assert _zscore([1.0] * 5) is None  # too few points
    assert _zscore([0.0] * 29 + [3.0]) is not None
