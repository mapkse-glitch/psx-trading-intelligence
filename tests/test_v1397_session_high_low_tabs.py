"""v1.3.97 (Muhammad, 9 Dec 2026).

- Quick View Ready card only: "Session Related High Low" section below
  Average/Volume — the Number of Sessions filter's sessions' high, low
  and low in one row, updating live with the filter.
- Market Explorer tab order: Quick View, Symbol vs Index, Symbol
  Insights, Symbol Chart, then Heat Map.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_market_explorer_tab_order():
    src = (STATIC / 'market1321.js').read_text()
    order = ["['quickView','Quick View']", "['symbol','Symbol vs Index']",
             "['insights','Symbol Insights']", "['symbolChart','Symbol Chart']",
             "['heatMap','Heat Map']"]
    assert [src.index(x) for x in order] == sorted(src.index(x) for x in order)
    # Remaining tabs keep their relative order after Heat Map.
    rest = ["['volume','Market volume']", "['abnormal','Abnormal Behaviour']",
            "['smallcards','Small Cards']"]
    assert [src.index(x) for x in rest] == sorted(src.index(x) for x in rest)
    assert src.index("['heatMap','Heat Map']") < src.index("['volume','Market volume']")


def test_session_high_low_wiring():
    src = (STATIC / 'quickView1343.js').read_text()
    market = (STATIC / 'market1321.js').read_text()
    assert 'Session Related High Low' in src
    assert "metric1321('Session High'" in src
    assert "metric1321('Session Low'" in src
    assert "metric1321('Session Average'" not in src
    # Ready card only, via extraHtml; futures cards do not get it.
    assert src.count('extraHtml:`<section') == 1
    assert 'extraHtml' in src and 'options.extraHtml' in market
    # Live update from the Number of Sessions filter.
    assert "document.getElementById('quickSessionHighLow1397')" in src
    # Backend supplies session_bars; cache namespace bumped with payload.
    backend = (ROOT / 'psx_app' / 'services' / 'quick_view1343.py').read_text()
    assert "'session_bars'" in backend and 'bars[-500:]' in backend
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.quick_view1343.QuickView.report': '1.3.157'" in cache


def test_session_high_low_calculation():
    bars = [['2026-12-04', 360.0, 350.0, 353.46, 355.0],
            ['2026-12-07', 358.0, 348.0, 352.03, 353.0],
            ['2026-12-08', 356.0, 349.0, 351.31, None]]
    script = (
        "const fs=require('fs');"
        "eval(fs.readFileSync(process.argv[1],'utf8'));"
        "const bars=JSON.parse(process.argv[2]);"
        "console.log(JSON.stringify(["
        "quickSessionHighLow1397(bars,'1'),"
        "quickSessionHighLow1397(bars,'2'),"
        "quickSessionHighLow1397(bars,'10'),"
        "quickSessionHighLow1397(bars,'0'),"
        "quickSessionHighLow1397(bars,'x')]));"
    )
    out = subprocess.run(
        ['node', '-e', script, str(STATIC / 'quickView1343.js'),
         json.dumps(bars)], capture_output=True, text=True, check=True)
    one, two, ten, zero, bad = json.loads(out.stdout)
    # 1 session: latest high/low. No Average (Muhammad dropped it).
    assert one == {'n': 1, 'available': 1, 'high': 356.0, 'low': 349.0}
    # 2 sessions: max high, min low.
    assert two['high'] == 358.0 and two['low'] == 348.0
    # More sessions than available: honest available count.
    assert ten['n'] == 10 and ten['available'] == 3
    assert ten['high'] == 360.0 and ten['low'] == 348.0
    assert 'error' in zero and 'error' in bad


def test_version_and_pins():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.171"') == 6
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.171' in html
    assert 'Trading workspace · v1.3.171' in html
    assert '<script src="/quickView1343.js?v=1.3.105"></script>' in html
    assert '<script src="/market1321.js?v=1.3.171"></script>' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.171" />' in html
    assert '<script src="/brokerStatement1382.js?v=1.3.171"></script>' in html
