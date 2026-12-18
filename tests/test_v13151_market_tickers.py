import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()

def test_three_ticker_rows_stacked():
    html = read('psx_app/static/index.html')
    assert 'ticker-stack13151' in html and html.count('static-ticker13152') == 3
    assert html.index('oilTicker13146') < html.index('goldBtcTicker13151') < html.index('indicesTicker13151') < html.index('topbar-right')
    assert '<script src="/marketTickers13151.js?v=1.3.156"></script>' in html
    assert 'psx-build-version" content="1.3.156' in html
    assert 'Trading workspace · v1.3.156' in html

def test_css_stack_and_colours():
    css = read('psx_app/static/styles.css')
    assert '.ticker-stack13151' in css and 'flex-direction:column' in css
    assert '.mkt-ticker13151' in css and '.indices-row13152' in css and '.flip13152' in css
    assert '.oil-up13146{color:#03D815' in css and '.oil-down13146{color:#F63131' in css

def test_js_labels_and_polling():
    js = read('psx_app/static/marketTickers13151.js')
    assert "fetch('/api/market-tickers'" in js and 'setInterval(poll, 15000)' in js
    for label in ['GOLD','BITCOIN','S&P 500','DOW','HANG SENG','NIKKEI 225','BSE SENSEX','FTSE 100','Not available']:
        assert label in js
    # Muhammad's order: Bitcoin before Gold; flip only on change
    assert js.index("'BITCOIN'") < js.index("'GOLD'")
    assert 'flip13152' in js and 'prev[key] !== text' in js

def test_indices_row_fit_v13153():
    # v1.3.153 (Muhammad): smaller compact stack at right of top bar,
    # indices 3 per line / two lines, abbreviated labels, no delayed
    css = read('psx_app/static/styles.css')
    assert '.ticker-stack13151{order:2;flex:0 1 680px;max-width:680px;margin:0 0 0 auto;gap:3px}' in css
    assert '.idx-break13153{flex:1 1 100%;height:0}' in css
    assert '.idx-full13153{display:none}' in css
    assert '.indices-row13152{font-size:11.5px' in css  # v1.3.156 enlarged for readability
    assert '.static-ticker13152{padding:3px 12px;font-size:12.5px}' in css
    js = read('psx_app/static/marketTickers13151.js')
    for abbr in ["'S&P'", "'NIKKEI'", "'BSE'", "'FTSE'"]:
        assert abbr in js
    assert 'idx-break13153' in js and "textContent = 'delayed'" not in js
    html = read('psx_app/static/index.html')
    assert 'delayed' not in html

def test_backend_symbols_and_version():
    main = read('psx_app/main.py')
    assert '@app.get("/api/market-tickers")' in main
    for sym in ['"GC=F"','"BTC-USD"','"^GSPC"','"^DJI"','"^HSI"','"^N225"','"^BSESN"','"^FTSE"']:
        assert sym in main
    assert main.count('"1.3.156"') == 6
    assert main.count('< 15:') == 2  # 15s server cache, both tickers
    assert '"/api/market-tickers"' in main  # middleware exemption


def test_change_amount_beside_pct_v13155():
    # Muhammad: points/dollars up or down shown with the %
    mkt = read('psx_app/static/marketTickers13151.js')
    assert "typeof q.change === 'number'" in mkt
    assert "(dollar ? '$' : '')" in mkt  # $ for BTC/gold, points plain for indices
    assert "amt + '(' + pct + ')'" in mkt
    oil = read('psx_app/static/oilTicker13146.js')
    assert "typeof q.change === 'number'" in oil
    assert "'+$'" in oil and "'-$'" in oil
    assert "amt + '(' + pct + ')'" in oil
    # backend already exposes change = price - prev close on both endpoints
    main = read('psx_app/main.py')
    assert '"change": round(price - prev, 2)' in main
