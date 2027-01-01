"""v1.3.201 Market Wrap breadth cards + All Share CY2026."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; STATIC=ROOT/'psx_app'/'static'

def test_breadth_cards_frontend():
    src=(STATIC/'marketWrap1399.js').read_text()
    for label in ("'Advance'","'Decline'","'Unchanged'","'Total Symbols Traded'"):
        assert label in src
    for icon in ("advance:","decline:","unchanged:","total:"):
        assert icon in src
    # Cards sit below date filter, above Open/High/Low/Close row.
    assert src.index('${filters}') < src.index('wrap-breadth-cards1399') < src.index("wrap-row5-1399")
    assert 'market_breadth' in src
    css=(STATIC/'styles.css').read_text()
    assert '.wrap-breadth-cards1399' in css and '#3B82F6' in css
    assert '--pos-green: #03D815' in css and '--neg-red: #F63131' in css

def test_breadth_backend_basis():
    src=(ROOT/'psx_app'/'services'/'market_wrap1399.py').read_text()
    assert '"market_breadth": breadth' in src
    assert 'e.volume>0' in src  # traded only, zero-volume excluded
    cache=(ROOT/'psx_app'/'services'/'result_cache.py').read_text()
    assert "'psx_app.services.market_wrap1399.MarketWrap1399.report': '1.3.201'" in cache
    assert "'psx_app.services.market_performance.MarketPerformance.report': '1.3.201'" in cache

def test_version_13201():
    main=(ROOT/'psx_app'/'main.py').read_text()
    assert '"1.3.202"' in main and '"1.3.201"' not in main
    html=(STATIC/'index.html').read_text()
    assert 'content="1.3.202"' in html and 'v1.3.202' in html
    assert 'broker2027_13185.js' in html  # tab stays, removal reversed
