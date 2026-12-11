"""Quick View Ready vs Futures card alignment (v1.3.88, reworked v1.3.89).

The Futures card carries one extra volume-% row, so its content is one
metric row (~88px) taller than the Ready card's. The grid stretches both
cards to the row height (`.quick-cards1343 {align-items:stretch}`), so the
card borders align. In v1.3.88 the last (Week/Month to date) row was
bottom-anchored in both cards so those rows sat flush at the same bottom.

In v1.3.89 Muhammad moved Week/Month to date up (directly above
Average/Volume in BOTH cards) and the Futures volume-% row to the very
bottom of the Futures card. The shared rows must therefore align from the
TOP: the bottom-anchor is removed, both cards stay flex columns, the
shared rows line up row for row, the volume-% row sits at the Futures
card's bottom, and the Ready card carries the matching blank space below
its Average/Volume row inside the equal-height border — in the >=1400px
three-column layout and in the <1400px two-card top row alike.

The "Based on Selected Sessions" section is NOT a contributor: it is hidden
in Quick View (hideSelectedSessions:true) for both cards.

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


def test_shared_rows_align_from_top_and_futures_has_one_extra_last_row():
    ready = _node_render('smallSymbolCard1321(' + json.dumps(_READY) + ', {}, {hideSelectedSessions:true,quickViewRows:true})')
    fut = _node_render('smallSymbolCard1321(' + json.dumps(_FUT) + ', {}, {hideSelectedSessions:true,futuresCard:true,quickViewRows:true})')
    # Four metric rows (Ready) vs five (Futures): the ONLY structural
    # difference is the extra volume-% row, now LAST in the Futures card.
    assert ready.count('small-metric-row1321') == 4
    assert fut.count('small-metric-row1321') == 5
    assert 'Based on Selected Sessions' not in ready and 'Based on Selected Sessions' not in fut
    # The Ready card ends with Average/Volume; the Futures card ends with
    # the volume-% row, below its Average/Volume row.
    ready_last = ready.rsplit('<div class="small-metric-row1321">', 1)[1]
    fut_last = fut.rsplit('<div class="small-metric-row1321">', 1)[1]
    assert 'Average' in ready_last and 'Volume' in ready_last
    assert 'Futures volume as % of Ready volume (latest day)' in fut_last
    # The shared rows appear in the same order in both cards, so they line
    # up row for row from the top; Week/Month to date sit directly above
    # Average/Volume in both (v1.3.89).
    shared = ('Latest close', 'DoD change', 'Latest high', 'Latest low',
              'Week to date', 'Month to date', 'Average', 'Volume')
    assert [ready.index(label) for label in shared] == sorted(ready.index(label) for label in shared)
    assert [fut.index(label) for label in shared] == sorted(fut.index(label) for label in shared)
    assert fut.index('Volume') < fut.index('Futures volume as % of Ready volume (latest day)')


def test_equal_height_grid_and_top_aligned_rows_no_bottom_anchor():
    css = (STATIC / 'styles.css').read_text()
    # The grid stretches both cards to the row height (equal outer heights
    # and even borders); the shared rows then align from the top inside
    # them, with the Ready card's matching blank space at its bottom.
    assert '.quick-cards1343 {align-items:stretch}' in css
    # Flex column, scoped to the futures grid only so the no-futures layout
    # is untouched — and NO bottom-anchor: the v1.3.88 margin-top:auto rule
    # would push the Ready card's Average/Volume row down out of line with
    # the Futures card's, now that Week/Month to date moved up (v1.3.89).
    assert '.quick-cards1343.quick-has-futures1387 .small-symbol-card1321{display:flex;flex-direction:column}' in css
    assert '.quick-cards1343.quick-has-futures1387 .small-symbol-card1321 .small-metric-row1321:last-child{margin-top:auto}' not in css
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


def test_styles_pin_bumped_to_1389_only():
    html = (STATIC / 'index.html').read_text()
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.104" />' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.88" />' not in html


def test_multi_month_cards_equal_widths_side_column_below():
    # v1.3.90: with 3+ symbol cards (Ready + 2+ futures months) every
    # symbol card takes an equal 1fr track and the side column
    # (Technical Analysis + Unusual Movement) spans the full width
    # below the symbol-cards row; shared rows still align from the
    # top inside equal-height borders (stretch + flex column above).
    css = (STATIC / 'styles.css').read_text()
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-3{grid-template-columns:repeat(3,minmax(250px,1fr));gap:16px}' in css
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-4{grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}' in css
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-many .quick-side1347{grid-column:1/-1}' in css
    # No bottom-anchor returns for the multi-month layout either.
    assert 'quick-cards-count1390-3 .small-metric-row1321:last-child{margin-top:auto}' not in css
