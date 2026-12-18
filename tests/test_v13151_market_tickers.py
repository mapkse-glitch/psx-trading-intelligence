import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()

def test_three_ticker_rows_stacked():
    html = read('psx_app/static/index.html')
    assert 'ticker-stack13151' in html and html.count('static-ticker13152') == 3
    assert html.index('oilTicker13146') < html.index('goldBtcTicker13151') < html.index('indicesTicker13151') < html.index('topbar-right')
    assert '<script src="/marketTickers13151.js?v=1.3.152"></script>' in html
    assert 'psx-build-version" content="1.3.152' in html
    assert 'Trading workspace · v1.3.152' in html

def test_css_stack_and_colours():
    css = read('psx_app/static/styles.css')
    assert '.ticker-stack13151' in css and 'flex-direction:column' in css
    assert '.mkt-ticker13151' in css and '.indices-row13152' in css and '.flip13152' in css
    assert '.oil-up13146{color:#03D815' in css and '.oil-down13146{color:#F63131' in css

def test_js_labels_and_polling():
    js = read('psx_app/static/marketTickers13151.js')
    assert "fetch('/api/market-tickers'" in js and 'setInterval(poll, 60000)' in js
    for label in ['GOLD','BITCOIN','S&P 500','DOW','HANG SENG','NIKKEI 225','BSE SENSEX','FTSE 100','delayed','Not available']:
        assert label in js
    # Muhammad's order: Bitcoin before Gold; flip only on change
    assert js.index("'BITCOIN'") < js.index("'GOLD'")
    assert 'flip13152' in js and 'prev[key] !== text' in js

def test_backend_symbols_and_version():
    main = read('psx_app/main.py')
    assert '@app.get("/api/market-tickers")' in main
    for sym in ['"GC=F"','"BTC-USD"','"^GSPC"','"^DJI"','"^HSI"','"^N225"','"^BSESN"','"^FTSE"']:
        assert sym in main
    assert main.count('"1.3.152"') == 6
    assert '"/api/market-tickers"' in main  # middleware exemption
