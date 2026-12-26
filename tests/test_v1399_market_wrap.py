"""v1.3.99 Market Wrap tab (Muhammad, 10 Dec 2026).

Reference: PSX "Market Wrap: KSE-100 Daily Performance Update"
graphic (9 Dec 2026). Index OHLC, change points/%, constituent
volume, FYTD/CYTD, top 5 pullers & draggers — all from imported data.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_market_wrap_tab_wired():
    market = (STATIC / 'market1321.js').read_text()
    assert "['marketWrap','Market Wrap']" in market
    # Sits after KSE 100 Index Point Contribution, before Daily Summary.
    assert (market.index("['kse100contrib'")
            < market.index("['marketWrap','Market Wrap']")
            < market.index("['dailySummary'"))
    upgrade = (STATIC / 'upgrade139.js').read_text()
    assert "if(m.tab==='marketWrap'){await renderMarketWrap1399(container,ticket);return;}" in upgrade
    html = (STATIC / 'index.html').read_text()
    assert '<script src="/marketWrap1399.js?v=1.3.174"></script>' in html
    routes = (ROOT / 'psx_app' / 'upgrade_routes.py').read_text()
    assert "@router.get('/market/market-wrap')" in routes


def test_market_wrap_frontend_contents():
    src = (STATIC / 'marketWrap1399.js').read_text()
    for label in ('Market Wrap: KSE-100 Daily Performance Update',
                  "'Open'", "'High'", "'Low'", "'Close'",
                  "'Change in Points'", "'% Change'",
                  "'Index Constituent Volume (Mn)'", "'FYTD'", "'CYTD'",
                  'Pullers &amp; Draggers: KSE-100 Index',
                  "'Pullers'", "'Draggers'"):
        assert label in src, label
    assert "/api/v139/market/market-wrap" in src


def test_market_wrap_backend_shape():
    src = (ROOT / 'psx_app' / 'services' / 'market_wrap1399.py').read_text()
    assert 'class MarketWrap1399' in src
    assert 'Kse100Contribution' in src
    assert 'constituent_volume_mn' in src
    assert 'fytd_pct' in src and 'cytd_pct' in src
    assert '"pullers"' in src and '"draggers"' in src


def test_version_and_pins():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.174"') == 6
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.174' in html
    assert 'Trading workspace · v1.3.174' in html
    assert '<script src="/market1321.js?v=1.3.174"></script>' in html
    assert '<script src="/upgrade139.js?v=1.3.174"></script>' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.174" />' in html
    assert '<script src="/brokerStatement1382.js?v=1.3.174"></script>' in html


def test_market_wrap_icons_and_fytd_points():
    src = (STATIC / 'marketWrap1399.js').read_text()
    assert 'WRAP_ICONS1399' in src
    for icon in ("open:", "high:", "low:", "close:", "points:", "pct:",
                 "volume:", "calendar:"):
        assert icon in src, icon
    assert 'fytd_points' in src and 'cytd_points' in src
    assert 'points</span>' in src
    backend = (ROOT / 'psx_app' / 'services' / 'market_wrap1399.py').read_text()
    assert '"fytd_points"' in backend and '"cytd_points"' in backend
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.market_wrap1399.MarketWrap1399.report': '1.3.101'" in cache


def test_market_wrap_filter_aligned():
    src = (STATIC / 'marketWrap1399.js').read_text()
    assert 'class="wrap-filters1399"' in src
    css = (STATIC / 'styles.css').read_text()
    assert '.wrap-filters1399{display:flex;align-items:center;justify-content:center' in css


def test_constituent_volume_previous_day():
    src = (STATIC / 'marketWrap1399.js').read_text()
    assert 'prev_constituent_volume_mn' in src
    assert 'constituent_volume_change_pct' in src
    backend = (ROOT / 'psx_app' / 'services' / 'market_wrap1399.py').read_text()
    assert '"prev_constituent_volume_mn"' in backend
    assert '"constituent_volume_change_pct"' in backend


def test_high_low_points_vs_previous_close():
    src = (STATIC / 'marketWrap1399.js').read_text()
    assert 'wrapSigned1399(idx.high-idx.prev_close)' in src
    assert 'wrapSigned1399(idx.low-idx.prev_close)' in src
    assert 'vs previous close' not in src  # v1.3.184 removed


def test_open_points_and_bigger_headers():
    src = (STATIC / 'marketWrap1399.js').read_text()
    assert 'wrapSigned1399(idx.open-idx.prev_close)' in src
    css = (STATIC / 'styles.css').read_text()
    assert '.wrap-kpi1399 .kpi-label{font-size:15px' in css
    assert '.wrap-icon1399{width:40px;height:40px' in css
