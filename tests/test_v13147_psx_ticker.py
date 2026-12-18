import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()

def test_psx_ticker_removed_oil_ticker_kept():
    # v1.3.153: Muhammad removed the PSX ticker (too delayed, KSE-100
    # only); Brent/WTI oil ticker stays exactly as v1.3.146.
    html = read('psx_app/static/index.html')
    assert 'psxTicker13147' not in html
    assert 'ticker-stack13147' not in html
    assert 'id="oilTicker13146"' in html
    assert html.index('oilTicker13146') < html.index('topbar-right')
    assert '<script src="/oilTicker13146.js?v=1.3.155"></script>' in html
    assert 'psx-build-version" content="1.3.155' in html
    assert 'Trading workspace · v1.3.155' in html

def test_psx_ticker_css_and_backend_removed():
    css = read('psx_app/static/styles.css')
    assert '.psx-ticker13147' not in css
    assert '.ticker-stack13147' not in css
    assert '.oil-ticker13146' in css and 'oilTickerScroll13146' in css
    main = read('psx_app/main.py')
    assert '/api/psx-ticker' not in main
    assert '_parse_psx_indices' not in main
    assert '_parse_pucho_kse100' not in main
    assert '@app.get("/api/oil-ticker")' in main
    assert main.count('"1.3.155"') == 6
