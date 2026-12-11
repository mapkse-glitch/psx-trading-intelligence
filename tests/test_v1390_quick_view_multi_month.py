"""Quick View multi-month Futures cards (v1.3.90).

Muhammad, 8 Dec 2026 evening: "if the Future contract is for a further
forward month, January or February, and trading has happened in it,
mention that too, exactly as it is, like you mentioned the December
one… if three cards result, keep the alignment and width of those
cards correct, and if space falls short, bring the other cards — the
Technical Analysis one and the card beside it — down below."

So: one Futures card per traded month from the current month forward
(December, January, February, …), chronological across the year
rollover, each exactly like the December card; past months excluded;
"trading has happened" = the month's selected contract has a session
with volume > 0 in its trading cycle. Payload: `futures_cards` list
(replacing the single `futures_card`), cache namespace '1.3.90'.
Layout: Ready + N futures at equal widths; Technical Analysis +
Unusual Movement beside the symbol cards only in the 2-symbol-card
layout, below the symbol-cards row with 3+ symbol cards.

Live-data shapes verified 8 Dec 2026 against /api/futures/last-data
are mirrored with synthetic bars: BOP-DEC + BOP-JAN, PIAHCLA-DEC +
PIAHCLA-JAN, UBL-DECB + UBL-FEB (no January), PSO-DECB only, AABS
none. All expected figures are hand-computed from the seeded bars.
"""
import json
import subprocess
from pathlib import Path

import pytest

from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.quick_view1343 import (
    QuickView,
    _contract_month_year,
    _futures_cards,
    _select_futures_contracts,
)
from psx_app.services.result_cache import CACHE_VERSION_OVERRIDES
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'
MARKET = '2026-12-07'  # Monday 7 Dec 2026, as verified live
READY = {'2026-11-30': 10000, '2026-12-04': 20000, '2026-12-07': 24000}


def _frow(sym, month, d, cl, pr, vol, hi=None, lo=None):
    hi = cl + 1 if hi is None else hi
    lo = cl - 1 if lo is None else lo
    return {'trade_date': d, 'contract_symbol': f'{sym}-{month}', 'contract_month': month,
            'open': pr, 'high': hi, 'low': lo, 'close': cl, 'pr_close': pr,
            'avg_price': (hi + lo) / 2, 'volume': vol}


def _symbols(cards):
    return [c['symbol'] for c in cards]


# --- Live-data shapes (8 Dec 2026), synthetic bars ---------------------

def test_bop_december_and_january_two_futures_cards():
    rows = [
        _frow('BOP', 'DEC', '2026-12-04', 10.50, 10.20, 2000000),
        _frow('BOP', 'DEC', '2026-12-07', 10.80, 10.50, 2108500),
        _frow('BOP', 'JAN', '2026-12-07', 11.00, 10.90, 500),
    ]
    cards = _futures_cards('BOP', 'The Bank of Punjab', rows, MARKET, READY)
    assert _symbols(cards) == ['BOP-DEC', 'BOP-JAN']
    assert cards[1]['volume'] == 500 and cards[1]['contract_year'] == 2027
    assert cards[1]['volume_pct'] == pytest.approx(500 / 24000 * 100)


def test_piahcla_december_and_january_two_futures_cards():
    rows = [
        _frow('PIAHCLA', 'DEC', '2026-12-07', 25.10, 24.80, 900000),
        _frow('PIAHCLA', 'JAN', '2026-12-07', 25.60, 25.40, 1200),
    ]
    cards = _futures_cards('PIAHCLA', 'PIA Holding Company Limited', rows, MARKET, READY)
    assert _symbols(cards) == ['PIAHCLA-DEC', 'PIAHCLA-JAN']


def test_ubl_december_and_february_non_consecutive_months():
    # No January contract traded: December + February, in that order.
    rows = [
        _frow('UBL', 'FEB', '2026-12-07', 390.00, 388.00, 3000),
        _frow('UBL', 'DECB', '2026-12-07', 385.00, 383.00, 500000),
    ]
    cards = _futures_cards('UBL', 'United Bank Limited', rows, MARKET, READY)
    assert _symbols(cards) == ['UBL-DECB', 'UBL-FEB']
    assert [c['contract_year'] for c in cards] == [2026, 2027]
    assert cards[1]['rule_date'] == '2027-02-26'


def test_pso_december_only_unchanged():
    rows = [_frow('PSO', 'DECB', '2026-12-07', 354.63, 355.79, 678000)]
    cards = _futures_cards('PSO', 'Pakistan State Oil Company Limited', rows, MARKET, READY)
    assert _symbols(cards) == ['PSO-DECB']
    assert cards[0]['close'] == 354.63 and cards[0]['stale'] is False


def test_aabs_no_futures_no_cards():
    assert _futures_cards('AABS', 'Al-Abbas Sugar Mills Limited', [], MARKET, READY) == []


# --- Selection rule ------------------------------------------------------

def test_forward_only_month_shown_when_current_month_untraded():
    # January traded, December listed but never traded (zero volume):
    # only the January card.
    rows = [
        _frow('FWD', 'DEC', '2026-12-07', 50, 49, 0),
        _frow('FWD', 'JAN', '2026-12-07', 52, 51, 700),
    ]
    assert _symbols(_futures_cards('FWD', 'Forward Ltd', rows, MARKET, READY)) == ['FWD-JAN']
    # And with no December contract at all, January still shows.
    assert _symbols(_futures_cards('FWD', 'Forward Ltd', rows[1:], MARKET, READY)) == ['FWD-JAN']


def test_past_month_only_no_card():
    # AGHA-AUG in December: a past contract, never a card.
    rows = [_frow('AGHA', 'AUG', '2026-08-27', 30, 29, 5000)]
    assert _futures_cards('AGHA', 'Agha Ltd', rows, MARKET, READY) == []
    # Explicit past year: DEC26 seen in January 2027.
    rows = [_frow('X', 'DEC26', '2026-12-24', 30, 29, 5000)]
    assert _futures_cards('X', 'X Ltd', rows, '2027-01-05', READY) == []
    # Previous month yearless: NOV seen in December.
    rows = [_frow('X', 'NOV', '2026-11-26', 30, 29, 5000)]
    assert _futures_cards('X', 'X Ltd', rows, MARKET, READY) == []


def test_zero_volume_forward_contract_no_card():
    rows = [
        _frow('Z', 'DEC', '2026-12-07', 50, 49, 1000),
        _frow('Z', 'JAN', '2026-12-04', 52, 51, 0),
        _frow('Z', 'JAN', '2026-12-07', 52, 52, 0),
        _frow('Z', 'FEB', '2026-12-07', 54, 53, None),
    ]
    assert _symbols(_futures_cards('Z', 'Z Ltd', rows, MARKET, READY)) == ['Z-DEC']


def test_previous_year_same_named_contract_does_not_count_as_trading():
    # PSO-JAN traded in Jan 2026 (last year's contract, same symbol);
    # the Jan 2027 contract has only zero-volume December rows. No
    # January card may be conjured from last year's volume, and the
    # December card is unaffected.
    rows = [
        _frow('PSO', 'JAN', '2026-01-28', 300, 298, 400000),
        _frow('PSO', 'JAN', '2026-12-07', 360, 359, 0),
        _frow('PSO', 'DECB', '2026-12-07', 354.63, 355.79, 678000),
    ]
    assert _symbols(_futures_cards('PSO', 'Pakistan State Oil', rows, MARKET, READY)) == ['PSO-DECB']
    # Once the new January contract actually trades, its card appears
    # and its series/baselines come from this cycle only.
    rows[1] = _frow('PSO', 'JAN', '2026-12-07', 360, 359, 250)
    cards = _futures_cards('PSO', 'Pakistan State Oil', rows, MARKET, READY)
    assert _symbols(cards) == ['PSO-DECB', 'PSO-JAN']
    jan = cards[1]
    assert jan['close'] == 360 and jan['volume'] == 250
    # No January bar before Monday 7 Dec / 1 Dec in THIS cycle, so the
    # movements are missing — never baselined on Jan 2026's close.
    assert jan['week'] == {'change': None, 'pct': None, 'baseline': None}
    assert jan['month'] == {'change': None, 'pct': None, 'baseline': None}


def test_variant_selection_within_a_month_one_card_per_month():
    # DEC, DECB and DEC26 are all December 2026: one December card,
    # tie-break nearest rule date then contract_symbol (DEC wins).
    rows = [
        _frow('V', 'DECB', '2026-12-07', 61, 60, 900),
        _frow('V', 'DEC26', '2026-12-07', 62, 60, 800),
        _frow('V', 'DEC', '2026-12-07', 60, 59, 1000),
        _frow('V', 'JANB', '2026-12-07', 64, 63, 500),
        _frow('V', 'JAN', '2026-12-07', 63, 62, 600),
    ]
    cards = _futures_cards('V', 'Variant Ltd', rows, MARKET, READY)
    assert _symbols(cards) == ['V-DEC', 'V-JAN']
    assert cards[0]['close'] == 60 and cards[1]['close'] == 63


def test_december_to_january_year_rollover_ordering():
    # Shuffled input; output chronological from the market date:
    # Dec 2026, Jan 2027, Feb 2027 — never month-number order.
    rows = [
        _frow('R', 'FEB', '2026-12-07', 54, 53, 100),
        _frow('R', 'JAN', '2026-12-07', 52, 51, 200),
        _frow('R', 'DEC', '2026-12-07', 50, 49, 300),
    ]
    cards = _futures_cards('R', 'Rollover Ltd', rows, MARKET, READY)
    assert _symbols(cards) == ['R-DEC', 'R-JAN', 'R-FEB']
    assert [c['contract_year'] for c in cards] == [2026, 2027, 2027]
    # Explicit years resolve the same way.
    assert _contract_month_year('JAN27', date(2026, 12, 7)) == (2027, 1)
    assert _contract_month_year('JAN', date(2026, 12, 7)) == (2027, 1)
    assert _contract_month_year('DEC26', date(2027, 1, 5)) == (2026, 12)
    assert _contract_month_year('DECB', date(2026, 12, 7)) == (2026, 12)
    assert _contract_month_year('FOO', date(2026, 12, 7)) is None


def test_each_card_carries_the_full_single_card_shape():
    rows = [
        _frow('S', 'DEC', '2026-11-30', 102, 101, 1000, hi=103, lo=100),
        _frow('S', 'DEC', '2026-12-07', 120, 115, 2400, hi=121, lo=115),
        _frow('S', 'JAN', '2026-12-04', 121, 120, 500),
        _frow('S', 'JAN', '2026-12-07', 122, 121, 600),
    ]
    dec, jan = _futures_cards('S', 'Shape Ltd', rows, MARKET, READY)
    for card in (dec, jan):
        assert set(card) == {'symbol', 'contract_symbol', 'contract_month', 'contract_year',
                             'rule_date', 'company', 'trade_date', 'stale', 'status', 'close',
                             'high', 'low', 'avg_price', 'volume', 'change', 'pct', 'baseline',
                             'week', 'month', 'volume_pct'}
        assert card['status'] == 'OK' and card['company'] == 'Shape Ltd'
    assert dec['week'] == {'change': 18, 'pct': pytest.approx(18 / 102 * 100), 'baseline': 102}
    assert jan['volume_pct'] == pytest.approx(600 / 24000 * 100)


def test_payload_key_and_cache_namespace_together():
    # Shape change + namespace bump are one regression: the report
    # carries futures_cards (a list) and never futures_card, and the
    # persisted-result namespace is '1.3.90' so no pre-change payload
    # can be served under the new code (v1.3.88 stale-cache lesson).
    assert CACHE_VERSION_OVERRIDES['psx_app.services.quick_view1343.QuickView.report'] == '1.3.105'
    r = QuickView(DB_PATH).report('MM1390NONE')
    assert r['status'] == 'NO_DATA'
    assert r['futures_cards'] == [] and 'futures_card' not in r


def test_report_level_multi_month_cards():
    # Seeded to end 2026-11-26 like the v1.3.87 fixtures, so suite
    # market-date assertions elsewhere are untouched; December and
    # January are forward months from November.
    with get_connection(DB_PATH) as c:
        c.execute("INSERT OR IGNORE INTO company_reference(list_name,symbol,company,sector) VALUES ('SEL_COMP_LIST','MM1390','Multi Month Test Ltd','Futures Test')")
        for d, cl, pr, vol in [('2026-11-25', 49, 48, 5000), ('2026-11-26', 50, 49, 6000), ('2026-11-27', 51, 50, 7000)]:
            c.execute('INSERT OR IGNORE INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
                      (d, 'MM1390', pr, cl + 1, cl - 1, cl, pr, cl, vol))
        # v1.3.104: cards show only when traded on the latest market
        # date (27 Nov in the full suite), so DEC/JAN trade on the 27th.
        for month, cl, vol in [('DEC', 52, 700), ('JAN', 53, 400), ('FEB', 54, 0)]:
            c.execute('INSERT OR IGNORE INTO futures_ohlcv(trade_date,contract_symbol,base_symbol,contract_month,volume,pr_close,high,low,open,close,avg_price) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                      ('2026-11-27', f'MM1390-{month}', 'MM1390', month, vol, cl - 1, cl + 1, cl - 1, cl - 1, cl, cl))
        c.commit()
    r = QuickView(DB_PATH).report('MM1390')
    # February is listed but untraded (volume 0): no February card.
    assert _symbols(r['futures_cards']) == ['MM1390-DEC', 'MM1390-JAN']
    assert r['card']['symbol'] == 'MM1390'


# --- Frontend composition + layout ---------------------------------------

def _node_render(expression):
    source = ((STATIC / 'upgrade139.js').read_text() + '\n'
              + (STATIC / 'market1321.js').read_text() + '\n'
              + (STATIC / 'quickView1343.js').read_text())
    setup = (
        "const vm=require('node:vm');const context={state:{technical:{},market:{tab:'quickView',card_sessions:14}},VIEW_TITLES:{},"
        "escapeHtml:x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('\"','&quot;'),"
        "h:x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('\"','&quot;'),"
        "fmtDate:x=>String(x),fmtNum:x=>x==null?'Not available':Number(x).toFixed(2),fmtInt:x=>String(x),"
        "fmtPct:x=>x==null?'Not available':Number(x).toFixed(2)+'%',"
        "plural1339:(n,singular,plural)=>Number(n)===1?singular:(plural||singular+'s'),"
        "pnlClass:x=>x>0?'pos':x<0?'neg':'',"
        "document:{addEventListener:()=>{},querySelectorAll:()=>[],getElementById:()=>null,body:{}},"
        "MutationObserver:class{observe(){}}};vm.createContext(context);"
    )
    code = setup + 'vm.runInContext(' + json.dumps(source) + ',context);console.log(JSON.stringify(vm.runInContext(' + json.dumps(expression) + ',context)));'
    return json.loads(subprocess.check_output(['node', '-e', code], text=True))


def _card(symbol, close, volume_pct=None):
    card = {'symbol': symbol, 'company': 'Test Ltd', 'trade_date': '2026-12-07', 'stale': False,
            'status': 'OK', 'close': close, 'change': 1, 'pct': 1.0, 'high': close + 1,
            'low': close - 1, 'avg_price': close, 'volume': 1000,
            'week': {'change': 2, 'pct': 2.0}, 'month': {'change': 3, 'pct': 3.0}}
    if volume_pct is not None:
        card['volume_pct'] = volume_pct
    return card


def _report(futures):
    return {'symbol': 'BOP', 'card': _card('BOP', 10.5), 'futures_cards': futures,
            'technical': {'rsi': 55, 'rsi_zone': 'STRONG', 'ema200': 9.5,
                          'pivots': {'P': 10.5, 'R1': 11, 'R2': 11.5, 'R3': 12,
                                     'S1': 10, 'S2': 9.5, 'S3': 9}},
            'closes': [['2026-12-04', 10.2], ['2026-12-07', 10.5]],
            'lock_analysis': None,
            'volume_comparison': {'latest': 24000, 'latest_date': '2026-12-07',
                                  'previous': 20000, 'previous_date': '2026-12-04',
                                  'difference': 4000, 'change_pct': 20.0}}


def test_three_symbol_cards_render_ready_then_months_then_side_below():
    # BOP shape: Ready + DEC + JAN = 3 symbol cards, then the side
    # column (Technical Analysis + Unusual Movement) after them in the
    # grid, which CSS places below the symbol-cards row.
    r = _report([_card('BOP-DEC', 10.8, 10.0), _card('BOP-JAN', 11.0, 2.5)])
    html = _node_render('quickCardsHtml1390(' + json.dumps(r) + ')')
    assert html.startswith('<div class="quick-cards1343 quick-has-futures1387 quick-cards-count1390-3">')
    order = ['>BOP<', 'BOP-DEC', 'BOP-JAN', 'Technical Analysis', 'Unusual Movement', 'Volume Change']
    assert [html.index(x) for x in order] == sorted(html.index(x) for x in order)
    assert html.count('quick-futures-tag1387') == 2
    assert html.count('Futures volume as % of Ready volume (latest day)') == 2
    # Shared rows top-aligned, v1.3.89 order in every symbol card.
    labels = ['Latest close', 'Week to date', 'Month to date', 'Average', 'Volume']
    first_card = html.split('BOP-DEC')[0]
    assert [first_card.index(x) for x in labels] == sorted(first_card.index(x) for x in labels)


def test_two_and_four_symbol_card_counts_and_no_futures():
    two = _node_render('quickCardsHtml1390(' + json.dumps(_report([_card('PSO-DECB', 354.63, 44.2)])) + ')')
    assert 'quick-cards-count1390-2' in two and two.count('quick-futures-tag1387') == 1
    four = _node_render('quickCardsHtml1390(' + json.dumps(_report(
        [_card('R-DEC', 50, 1.0), _card('R-JAN', 52, 1.0), _card('R-FEB', 54, 1.0)])) + ')')
    assert 'quick-cards-count1390-4' in four and four.count('quick-futures-tag1387') == 3
    none = _node_render('quickCardsHtml1390(' + json.dumps(_report([])) + ')')
    assert none.startswith('<div class="quick-cards1343">')
    assert 'quick-has-futures1387' not in none and 'quick-futures-tag1387' not in none


def test_multi_month_layout_css_equal_widths_side_below():
    css = (STATIC / 'styles.css').read_text()
    # 3 symbol cards: three equal tracks; 4: four equal tracks; the
    # side column spans the full width below them at every width.
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-3{grid-template-columns:repeat(3,minmax(250px,1fr));gap:16px}' in css
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-4{grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}' in css
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-3 .quick-side1347,' in css
    assert '.quick-cards1343.quick-has-futures1387.quick-cards-count1390-many .quick-side1347{grid-column:1/-1}' in css
    # Tight widths wrap instead of overflowing; one column on small.
    assert '@media(max-width:1250px){.quick-cards1343.quick-has-futures1387.quick-cards-count1390-4{grid-template-columns:repeat(2,minmax(250px,1fr))}}' in css
    assert '@media(max-width:1100px){.quick-cards1343.quick-has-futures1387.quick-cards-count1390-3' in css
    assert '@media(max-width:900px){.quick-cards1343.quick-has-futures1387.quick-cards-count1390-3' in css
    # The 2-symbol-card and no-futures layouts are byte-identical.
    assert '.quick-cards1343 {display:grid;grid-template-columns:minmax(250px,360px) minmax(0,1fr);gap:20px;margin-bottom:20px;align-items:start}' in css
    assert '.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(250px,300px) minmax(250px,300px) minmax(0,1fr);gap:16px}' in css
    assert '@media(max-width:1400px){.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(250px,1fr) minmax(250px,1fr)}.quick-cards1343.quick-has-futures1387 .quick-side1347{grid-column:1/-1}}' in css
    # Equal-height borders + top-aligned shared rows still apply (the
    # flex-column rule is scoped to the futures grid, any count).
    assert '.quick-cards1343 {align-items:stretch}' in css
    assert '.quick-cards1343.quick-has-futures1387 .small-symbol-card1321{display:flex;flex-direction:column}' in css
    # Colours untouched.
    assert '--pos-green: #03D815' in css and '--neg-red: #F63131' in css


def test_sector_small_cards_untouched_by_multi_month():
    # The shared renderer call for sector cards passes no options, so
    # it cannot opt into Quick View rows or the Futures tag.
    src = (STATIC / 'market1321.js').read_text()
    assert 'r.cards.map(c=>smallSymbolCard1321(c,r))' in src
    assert 'quick-cards-count1390' not in src
