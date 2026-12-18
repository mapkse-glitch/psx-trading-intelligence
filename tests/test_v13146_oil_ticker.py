import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()

def test_ticker_wired_in_topbar():
    html = read('psx_app/static/index.html')
    assert 'id="oilTicker13146"' in html and 'id="oilTickerTrack13146"' in html
    # ticker sits between topbar-left and the controls (topbar-right)
    assert html.index('topbar-left') < html.index('oilTicker13146') < html.index('topbar-right')
    assert '<script src="/oilTicker13146.js?v=1.3.156"></script>' in html
    assert 'psx-build-version" content="1.3.156' in html
    assert 'Trading workspace · v1.3.156' in html

def test_ticker_css_static_flip_and_colours():
    css = read('psx_app/static/styles.css')
    # v1.3.153 static rows, flip on update; marquee CSS kept for revert
    assert '.static-ticker13152' in css and '@keyframes flip13152' in css
    assert 'rotateX(90deg)' in css and 'prefers-reduced-motion' in css
    assert 'oilTickerScroll13146' in css  # marquee path retained
    assert '.oil-up13146{color:#03D815' in css
    assert '.oil-down13146{color:#F63131' in css
    assert '@media(max-width:650px){.oil-ticker13146{order:3;flex:1 1 100%' in css

def test_ticker_js_polls_and_never_fabricates():
    js = read('psx_app/static/oilTicker13146.js')
    assert "fetch('/api/oil-ticker'" in js
    assert 'setInterval(poll, 15000)' in js
    assert 'BRENT' in js and 'WTI' in js and "textContent = 'delayed'" not in js  # v1.3.156 label removed
    assert 'Not available' in js and 'flip13152' in js

def test_backend_endpoint_and_parse():
    main = read('psx_app/main.py')
    assert '@app.get("/api/oil-ticker")' in main
    assert '"BZ=F"' in main and '"CL=F"' in main
    assert main.count('"1.3.156"') == 6
    from psx_app.main import _parse_oil_quote
    fixture = {"chart": {"result": [{"meta": {
        "regularMarketPrice": 87.37, "previousClose": 87.71,
        "regularMarketTime": 1797569190}}]}}
    q = _parse_oil_quote(fixture)
    assert q["price"] == 87.37 and q["prev_close"] == 87.71
    assert q["change"] == -0.34 and q["change_pct"] == -0.39
    assert _parse_oil_quote({"chart": {"result": []}}) is None
    assert _parse_oil_quote(None) is None
    zero = {"chart": {"result": [{"meta": {"regularMarketPrice": 0, "previousClose": 80}}]}}
    assert _parse_oil_quote(zero) is None
