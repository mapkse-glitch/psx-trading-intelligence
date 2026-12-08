"""Quick View Ready vs Futures card alignment (v1.3.88).

Root cause (verified by track arithmetic from the declared CSS values):
the Futures card carries one extra volume-% row, so its content is one
metric row (~88px) taller than the Ready card's. The grid already stretches
both cards to the row height (`.quick-cards1343 {align-items:stretch}`),
so the card borders aligned — the CONTENT bottoms did not: the Week/Month
to date rows ended one row apart and the Ready card showed a longer empty
tail. The fix bottom-anchors the last metric row in both cards (flex
column + margin-top:auto), so the shared rows align at the top and the
Week/Month to date rows sit flush at the same bottom, in the >=1400px
three-column layout and in the <1400px two-card top row alike.

The "Based on Selected Sessions" section is NOT a contributor: it is hidden
in Quick View (hideSelectedSessions:true) for both cards, so both cards end
with the Week/Month to date row and :last-child is that row.

No content, labels, figures or colours change; the rules are scoped to the
futures grid (`.quick-has-futures1387`), so the no-futures layout is
byte-identical. No headless render was available in this environment
(Chrome is blocked by the Hatch WebGL domain-policy gate), so the geometry
is asserted from the stylesheet rules plus the rendered row structure.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'


def _node_render(expression):
    source = (STATIC / 'upgrade139.js').read_text() + '\n' + (STATIC / 'market1321.js').read_text()
    setup = (
        "const vm=require('node:vm');const context={state:{technical:{},market:{tab:'smallcards',card_sessions:14}},VIEW_TITLES:{},"
        "escapeHtml:x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('\"','&quot;'),"
        "fmtDate:x=>String(x),fmtNum:x=>x==null?'Not available':Number(x).toFixed(2),fmtInt:x=>String(x),"
        "fmtPct:x=>x==null?'Not available':Number(x).toFixed(2)+'%',"
        "plural1339:(n,singular,plural)=>Number(n)===1?singular:(plural||singular+'s'),"
        "pnlClass:x=>x>0?'pos':x<0?'neg':'',"
        "document:{addEventListener:()=>{},querySelectorAll:()=>[],getElementById:()=>null,body:{}},"
        "MutationObserver:class{observe(){}}};vm.createContext(context);"
    )
    code = setup + 'vm.runInContext(' + json.dumps(source) + ',context);console.log(JSON.stringify(vm.runInContext(' + json.dumps(expression) + ',context)));'
    return json.loads(subprocess.check_output(['node', '-e', code], text=True))


_READY = {'symbol': 'PSO', 'company': 'Pakistan State Oil Company Limited', 'trade_date': '2026-12-07',
          'stale': False, 'status': 'OK', 'close': 352.03, 'change': -1.50, 'pct': -0.42,
          'high': 355.10, 'low': 350.20, 'avg_price': 352.80, 'volume': 1534025,
          'week': {'change': 4.10, 'pct': 1.18}, 'month': {'change': -8.25, 'pct': -2.29}}
_FUT = {**_READY, 'symbol': 'PSO-DECB', 'close': 354.63, 'change': -1.16, 'pct': -0.33,
        'high': 357.00, 'low': 353.10, 'avg_price': 355.20, 'volume': 678000, 'volume_pct': 44.20}


def test_both_cards_end_with_the_same_last_row_and_differ_by_one_row_only():
    ready = _node_render('smallSymbolCard1321(' + json.dumps(_READY) + ', {}, {hideSelectedSessions:true})')
    fut = _node_render('smallSymbolCard1321(' + json.dumps(_FUT) + ', {}, {hideSelectedSessions:true,futuresCard:true})')
    # Four metric rows (Ready) vs five (Futures): the ONLY structural
    # difference is the extra volume-% row.
    assert ready.count('small-metric-row1321') == 4
    assert fut.count('small-metric-row1321') == 5
    # Both end with the Week/Month to date row, so the bottom-anchored row
    # is the same row in both cards; the Selected Sessions section is
    # hidden in Quick View for both.
    assert ready.rstrip().endswith('</article>') and 'Week to date' in ready
    assert fut.rstrip().endswith('</article>') and 'Week to date' in fut
    assert 'Based on Selected Sessions' not in ready and 'Based on Selected Sessions' not in fut
    ready_last = ready.rsplit('<div class="small-metric-row1321">', 1)[1]
    fut_last = fut.rsplit('<div class="small-metric-row1321">', 1)[1]
    assert 'Week to date' in ready_last and 'Month to date' in ready_last
    assert 'Week to date' in fut_last and 'Month to date' in fut_last
    # The shared rows appear in the same order in both cards.
    for label in ('Latest close', 'DoD change', 'Latest high', 'Latest low', 'Average', 'Volume'):
        assert ready.index(label) < ready.index('Week to date')
        assert fut.index(label) < fut.index('Week to date')


def test_equal_height_grid_and_bottom_anchored_last_row():
    css = (STATIC / 'styles.css').read_text()
    # The grid already stretches both cards to the row height (equal outer
    # heights); the fix aligns the content bottoms inside them.
    assert '.quick-cards1343 {align-items:stretch}' in css
    # Flex column + margin-top:auto on the last metric row, scoped to the
    # futures grid only so the no-futures layout is untouched.
    assert '.quick-cards1343.quick-has-futures1387 .small-symbol-card1321{display:flex;flex-direction:column}' in css
    assert '.quick-cards1343.quick-has-futures1387 .small-symbol-card1321 .small-metric-row1321:last-child{margin-top:auto}' in css
    # No other card renderer is touched: the flex rule is not applied to
    # the shared .small-symbol-card1321 class or to the sector cards grid.
    assert '\n.small-symbol-card1321{display:flex' not in css
    assert '.sector-cards1321{display:grid' in css


def test_even_gap_and_both_breakpoint_layouts_unchanged():
    css = (STATIC / 'styles.css').read_text()
    # One even 16px gap between the cards at every width: the futures grid
    # rule sets it once and neither breakpoint overrides it.
    assert '.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(250px,300px) minmax(250px,300px) minmax(0,1fr);gap:16px}' in css
    assert '@media(max-width:1400px){.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(250px,1fr) minmax(250px,1fr)}.quick-cards1343.quick-has-futures1387 .quick-side1347{grid-column:1/-1}}' in css
    assert '@media(max-width:650px){.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(0,1fr)}.quick-cards1343.quick-has-futures1387 .quick-side1347{grid-column:auto}}' in css
    # The plain two-column grid (no-futures layout) is untouched.
    assert '.quick-cards1343 {display:grid;grid-template-columns:minmax(250px,360px) minmax(0,1fr);gap:20px;margin-bottom:20px;align-items:start}' in css
    # Colours are untouched.
    assert '--pos-green: #03D815' in css and '--neg-red: #F63131' in css


def test_styles_pin_bumped_to_1388_only():
    html = (STATIC / 'index.html').read_text()
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.88" />' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.87" />' not in html
