import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text()

def test_psx_ticker_below_oil_in_topbar():
    html = read('psx_app/static/index.html')
    assert 'id="psxTicker13147"' in html and 'id="psxTickerTrack13147"' in html
    assert 'ticker-stack13147' in html
    # PSX ticker directly below oil ticker, both before the controls
    assert html.index('oilTicker13146') < html.index('psxTicker13147') < html.index('topbar-right')
    assert '<script src="/psxTicker13147.js?v=1.3.147"></script>' in html
    assert 'psx-build-version" content="1.3.147' in html
    assert 'Trading workspace · v1.3.147' in html

def test_psx_ticker_css_marquee_and_colours():
    css = read('psx_app/static/styles.css')
    assert '.psx-ticker13147' in css and 'psxTickerScroll13147' in css
    assert '.ticker-stack13147' in css and 'flex-direction:column' in css
    assert '.psx-up13147{color:#03D815' in css
    assert '.psx-down13147{color:#F63131' in css
    assert '@media(max-width:650px){.ticker-stack13147{order:3;flex:1 1 100%' in css

def test_psx_ticker_js_polls_and_never_fabricates():
    js = read('psx_app/static/psxTicker13147.js')
    assert "fetch('/api/psx-ticker'" in js
    assert 'setInterval(poll, 60000)' in js
    assert 'KSE-100' in js and 'KSE-30' in js and 'ALL SHARE' in js
    assert 'PSX: Not available' in js and 'delayed' in js

INDICES_FIXTURE = """
<div>As of Dec 18, 2026 10:00 AM</div><table><tbody>
<tr><td><a data-code="KSE100"><b>KSE100</b></a></td>
<td data-order="169316.51">169,316.51</td><td data-order="168788.84">168,788.84</td>
<td data-order="168906.1">168,906.10</td><td data-order="6.66">6.66</td>
<td data-order="0.0039">0.00%</td></tr>
<tr><td><a data-code="ALLSHR"><b>ALLSHR</b></a></td>
<td data-order="101784.87">101,784.87</td><td data-order="101473.15">101,473.15</td>
<td data-order="101534.59">101,534.59</td><td data-order="116.41">116.41</td>
<td data-order="0.1148">0.11%</td></tr>
<tr><td><a data-code="KSE30"><b>KSE30</b></a></td>
<td data-order="49050.3">49,050.30</td><td data-order="48885.54">48,885.54</td>
<td data-order="48932.56">48,932.56</td><td data-order="-24.51">-24.51</td>
<td data-order="-0.0501">-0.05%</td></tr>
</tbody></table>"""

HOME_FIXTURE = """
<div class="glide__slide" data-key="REG"><a>
<div class="markets__item__stat"><div class="markets__item__stat__label">State</div><div>Open</div></div>
<div class="markets__item__stat"><div class="markets__item__stat__label">Trades</div><div>35,906</div></div>
<div class="markets__item__stat"><div class="markets__item__stat__label">Volume</div><div>40,013,336</div></div>
<div class="markets__item__stat"><div class="markets__item__stat__label">Value</div><div>1,331,419,712.22</div></div>
</a></div><div class="glide__slide" data-key="SHARIAH"></div>"""

def test_backend_endpoint_and_parse():
    main = read('psx_app/main.py')
    assert '@app.get("/api/psx-ticker")' in main
    assert 'dps.psx.com.pk/indices' in main
    assert main.count('"1.3.147"') == 6
    from psx_app.main import _parse_psx_indices, _parse_psx_market
    idx = _parse_psx_indices(INDICES_FIXTURE)
    assert idx['as_of_text'] == 'Dec 18, 2026 10:00 AM'
    assert idx['kse100']['level'] == 168906.10 and idx['kse100']['change'] == 6.66
    assert idx['kse30']['change'] == -24.51 and idx['kse30']['change_pct'] == -0.05
    assert idx['allshare']['level'] == 101534.59
    mkt = _parse_psx_market(HOME_FIXTURE)
    assert mkt['state'] == 'Open' and mkt['volume'] == 40013336
    assert mkt['value'] == 1331419712.22
    # garbage in -> nulls out, never fabricated
    bad = _parse_psx_indices('<html>nope</html>')
    assert bad['kse100'] is None and bad['as_of_text'] is None
    assert _parse_psx_market('<html>nope</html>')['volume'] is None
