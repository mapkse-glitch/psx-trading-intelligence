"""Quick View Futures card (v1.3.87).

The Quick View gains a Futures card beside the Ready card, built from the
chosen contract's futures series and rendered only when the symbol has
futures. Contract rule (NEW — for Muhammad to confirm): "the" futures
series is the contract with the nearest non-expired last-Friday rule date
(contract_last_friday) as of the global market date; OCT/OCTB are
distinct contracts; expired contracts are excluded; no non-expired
contract means no card. WTD/MTD use the SAME global market-date anchor
as the Ready card. Volume % is the latest-session futures volume divided
by the ready volume on that SAME trade date; missing or zero on either
side shows as missing, never 0%.

Fixtures are seeded to end on 2026-11-26 (one session before the suite's
global market date 2026-11-27) so the 27 Nov heat-map counts and top-10
lists other tests assert are untouched; the file is self-contained and
also passes alone (market date 2026-11-26 then). All expected figures
below are hand-computed from the seeded bars.
"""
import json
import subprocess
from pathlib import Path

import pytest

from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.quick_view1343 import (
    QuickView,
    _futures_card,
    _select_futures_contract,
    movement_for,
)

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'


def _ebar(c, sym, d, o, h, l, cl, pr, vol):
    c.execute('INSERT OR IGNORE INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
              (d, sym, o, h, l, cl, pr, (h + l) / 2, vol))


def _fbar(c, sym, month, d, o, h, l, cl, pr, vol):
    c.execute('INSERT OR IGNORE INTO futures_ohlcv(trade_date,contract_symbol,base_symbol,contract_month,volume,pr_close,high,low,open,close,avg_price) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
              (d, f'{sym}-{month}', sym, month, vol, pr, h, l, o, cl, (h + l) / 2))


def _seed():
    with get_connection(DB_PATH) as c:
        for sym, comp in [('FUT', 'Futures Test Ltd'), ('EXP', 'Expired Futures Test Ltd'),
                          ('FUTZERO', 'Zero Futures Volume Test Ltd'), ('READYONLY', 'Ready Only Test Ltd')]:
            c.execute("INSERT OR IGNORE INTO company_reference(list_name,symbol,company,sector) VALUES ('SEL_COMP_LIST',?,?,'Futures Test')",
                      (sym, comp))
        # FUT ready bars. Latest 2026-11-26 (stale by one session vs the
        # 2026-11-27 market date); Monday 2026-11-23, month start 2026-11-01.
        for args in [
            ('FUT', '2026-10-30', 99, 101, 99, 100, 99, 10000),
            ('FUT', '2026-11-20', 105, 112, 104, 110, 105, 20000),
            ('FUT', '2026-11-23', 110, 113, 110, 112, 110, 21000),
            ('FUT', '2026-11-24', 112, 116, 111, 115, 112, 22000),
            ('FUT', '2026-11-25', 115, 116, 112, 113, 115, 23000),
            ('FUT', '2026-11-26', 113, 119, 113, 118, 113, 24000),
        ]:
            _ebar(c, *args)
        # FUT-DECB is the nearest non-expired contract as of 2026-11-27
        # (last Friday 25 Dec 2026); FUT-JAN is further out (29 Jan 2027).
        for args in [
            ('FUT', 'DECB', '2026-10-30', 101, 103, 100, 102, 101, 1000),
            ('FUT', 'DECB', '2026-11-20', 108, 114, 107, 112, 108, 2000),
            ('FUT', 'DECB', '2026-11-23', 112, 115, 111, 114, 112, 2100),
            ('FUT', 'DECB', '2026-11-24', 114, 118, 113, 117, 114, 2200),
            ('FUT', 'DECB', '2026-11-25', 117, 118, 114, 115, 117, 2300),
            ('FUT', 'DECB', '2026-11-26', 115, 121, 115, 120, 115, 2400),
            ('FUT', 'JAN', '2026-11-25', 120, 122, 119, 121, 120, 500),
            ('FUT', 'JAN', '2026-11-26', 121, 123, 120, 122, 121, 600),
        ]:
            _fbar(c, *args)
        # EXP has ready bars but only an expired contract (OCT26: last
        # Friday 30 Oct 2026, before the 2026-11-27 market date).
        for args in [
            ('EXP', '2026-11-25', 49, 51, 49, 50, 49, 5000),
            ('EXP', '2026-11-26', 50, 52, 50, 51, 50, 6000),
        ]:
            _ebar(c, *args)
        _fbar(c, 'EXP', 'OCT26', '2026-11-25', 49, 51, 49, 50, 49, 100)
        _fbar(c, 'EXP', 'OCT26', '2026-11-26', 50, 52, 50, 51, 50, 200)
        # FUTZERO: latest futures volume is 0, so the volume % is missing.
        for args in [
            ('FUTZERO', '2026-11-25', 49, 51, 49, 50, 49, 5000),
            ('FUTZERO', '2026-11-26', 50, 53, 50, 52, 50, 6000),
        ]:
            _ebar(c, *args)
        _fbar(c, 'FUTZERO', 'DECB', '2026-11-25', 50, 52, 50, 51, 50, 100)
        _fbar(c, 'FUTZERO', 'DECB', '2026-11-26', 51, 54, 51, 53, 51, 0)
        # READYONLY has ready bars but no futures rows at all.
        for args in [
            ('READYONLY', '2026-11-25', 29, 31, 29, 30, 29, 7000),
            ('READYONLY', '2026-11-26', 30, 32, 30, 31, 30, 8000),
        ]:
            _ebar(c, *args)
        c.commit()


_seed()


def test_futures_card_mirrors_ready_card_with_hand_computed_figures():
    r = QuickView(DB_PATH).report('FUT')
    # The market date is 2026-11-27 in the full suite and 2026-11-26 when
    # this file runs alone; both sit in the same week (Monday 23 Nov) and
    # month, so the hand-computed WTD/MTD below hold either way.
    assert r['market_date'] in ('2026-11-26', '2026-11-27')
    # Ready card is unchanged by this round: latest 118 vs pr_close 113.
    card = r['card']
    assert card['close'] == 118 and card['change'] == 5
    assert card['week'] == {'change': 8, 'pct': pytest.approx(8 / 110 * 100), 'baseline': 110}
    assert card['month'] == {'change': 18, 'pct': pytest.approx(18.0), 'baseline': 100}
    # Futures card: nearest non-expired contract FUT-DECB (rule date
    # 25 Dec 2026). Latest futures close 120 vs pr_close 115.
    fut = r['futures_card']
    assert fut is not None
    assert fut['symbol'] == 'FUT-DECB' and fut['contract_symbol'] == 'FUT-DECB'
    assert fut['contract_month'] == 'DECB' and fut['rule_date'] == '2026-12-25'
    assert fut['company'] == 'Futures Test Ltd'
    assert fut['trade_date'] == '2026-11-26'
    assert fut['stale'] == (fut['trade_date'] < r['market_date'])
    assert fut['close'] == 120 and fut['high'] == 121 and fut['low'] == 115
    assert fut['avg_price'] == 118 and fut['volume'] == 2400
    assert fut['change'] == 5 and fut['pct'] == pytest.approx(5 / 115 * 100)
    # WTD: baseline is the last DECB close before Monday 23 Nov (112 on
    # 20 Nov); MTD: baseline is the last DECB close before 1 Nov (102).
    assert fut['week'] == {'change': 8, 'pct': pytest.approx(8 / 112 * 100), 'baseline': 112}
    assert fut['month'] == {'change': 18, 'pct': pytest.approx(18 / 102 * 100), 'baseline': 102}
    # Volume % by hand: latest futures volume 2,400 / ready volume on the
    # SAME date 24,000 x 100 = 10.0%.
    assert fut['volume_pct'] == pytest.approx(10.0)


def test_futures_card_absent_without_futures():
    # READYONLY has ready bars only: no card, no placeholder.
    r = QuickView(DB_PATH).report('READYONLY')
    assert r['futures_card'] is None
    assert r['card']['status'] == 'OK'


def test_futures_card_absent_when_only_expired_contract():
    r = QuickView(DB_PATH).report('EXP')
    assert r['card']['status'] == 'OK'
    assert r['futures_card'] is None


def test_futures_volume_pct_missing_when_futures_volume_zero():
    fut = QuickView(DB_PATH).report('FUTZERO')['futures_card']
    assert fut is not None and fut['symbol'] == 'FUTZERO-DECB'
    assert fut['volume'] == 0 and fut['volume_pct'] is None
    # No baseline before the week/month starts for FUTZERO, so both
    # movements are missing rather than zero.
    assert fut['week']['change'] is None and fut['week']['pct'] is None
    assert fut['month']['change'] is None and fut['month']['pct'] is None


def test_no_data_symbol_has_no_futures_card():
    r = QuickView(DB_PATH).report('NOFUT')
    assert r['status'] == 'NO_DATA' and r['futures_card'] is None


def test_futures_volume_pct_missing_when_ready_volume_zero():
    rows = [{'trade_date': '2026-11-26', 'contract_symbol': 'X-DECB', 'contract_month': 'DECB',
             'open': 10, 'high': 11, 'low': 9, 'close': 10, 'pr_close': 9, 'avg_price': 10, 'volume': 100}]
    card = _futures_card('X', 'X Ltd', rows, '2026-11-27', {'2026-11-26': 0})
    assert card is not None and card['volume_pct'] is None
    card = _futures_card('X', 'X Ltd', rows, '2026-11-27', {})
    assert card is not None and card['volume_pct'] is None


def test_movement_for_week_month_baselines_and_nulls():
    bars = [
        {'trade_date': '2026-10-30', 'close': 100.0},
        {'trade_date': '2026-11-20', 'close': 110.0},
        {'trade_date': '2026-11-23', 'close': 112.0},
        {'trade_date': '2026-11-26', 'close': 118.0},
    ]
    latest = bars[-1]
    # Monday 23 Nov: baseline is the 20 Nov close (110). Month start
    # 1 Nov: baseline is the 30 Oct close (100).
    assert movement_for(bars, latest, '2026-11-23') == {'change': 8, 'pct': pytest.approx(8 / 110 * 100), 'baseline': 110}
    assert movement_for(bars, latest, '2026-11-01') == {'change': 18, 'pct': pytest.approx(18.0), 'baseline': 100}
    # Stale symbol: latest bar (20 Nov) is before the Monday start.
    stale = bars[:2]
    assert movement_for(stale, stale[-1], '2026-11-23') == {'change': None, 'pct': None}
    # Missing baseline: no bar before the period start.
    assert movement_for(bars[2:], bars[-1], '2026-11-23') == {'change': None, 'pct': None, 'baseline': None}
    # Invalid latest close is missing, never zero.
    assert movement_for([{'trade_date': '2026-11-23', 'close': 0}], {'trade_date': '2026-11-26', 'close': 0}, '2026-11-23') == {'change': None, 'pct': None}


def test_select_futures_contract_nearest_non_expired():
    rows = [{'contract_symbol': 'X-JAN', 'contract_month': 'JAN'},
            {'contract_symbol': 'X-DECB', 'contract_month': 'DECB'},
            {'contract_symbol': 'X-OCT26', 'contract_month': 'OCT26'}]
    chosen = _select_futures_contract(rows, '2026-11-27')
    assert chosen == {'contract_symbol': 'X-DECB', 'contract_month': 'DECB', 'rule_date': '2026-12-25'}
    # OCT and OCTB are distinct contracts with the same rule month; the
    # tie breaks on contract_symbol, so OCT wins over OCTB.
    rows = [{'contract_symbol': 'X-OCTB', 'contract_month': 'OCTB'},
            {'contract_symbol': 'X-OCT', 'contract_month': 'OCT'}]
    assert _select_futures_contract(rows, '2026-11-27')['contract_symbol'] == 'X-OCT'
    # Only an expired contract (last Friday 30 Oct 2026) as of 28 Dec 2026.
    rows = [{'contract_symbol': 'X-DEC', 'contract_month': 'DEC'}]
    assert _select_futures_contract(rows, '2026-12-28') is None
    assert _select_futures_contract([], '2026-11-27') is None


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


_FUT_CARD = {'symbol': 'FUT-DECB', 'company': 'Futures Test Ltd', 'trade_date': '2026-11-26', 'stale': True,
             'status': 'OK', 'close': 120, 'change': 5, 'pct': 5 / 115 * 100, 'high': 121, 'low': 115,
             'avg_price': 118, 'volume': 2400, 'week': {'change': 8, 'pct': 8 / 112 * 100},
             'month': {'change': 18, 'pct': 18 / 102 * 100}, 'volume_pct': 10.0}


def test_futures_card_renders_mirrored_rows_and_volume_pct():
    html = _node_render('smallSymbolCard1321(' + json.dumps(_FUT_CARD) + ', {}, {hideSelectedSessions:true,futuresCard:true})')
    assert '<h3 class="pos">FUT-DECB <span class="quick-futures-tag1387">Futures</span></h3>' in html
    assert 'Futures Test Ltd' in html and '2026-11-26' in html
    labels = ['Latest close', 'DoD change', 'DoD change (%)', 'Latest high', 'Latest low',
              'Average', 'Volume', 'Futures volume as % of Ready volume (latest day)',
              'Week to date', 'Month to date']
    assert [html.index(label) for label in labels] == sorted(html.index(label) for label in labels)
    assert '10.00%' in html and '2400' in html
    assert html.count('small-metric1321') == 10
    assert 'Based on Selected Sessions' not in html


def test_futures_volume_pct_missing_shows_not_available_never_zero():
    card = {**_FUT_CARD, 'volume_pct': None}
    html = _node_render('smallSymbolCard1321(' + json.dumps(card) + ', {}, {hideSelectedSessions:true,futuresCard:true})')
    assert 'Futures volume as % of Ready volume (latest day)' in html
    assert 'Not available' in html and '0.00%' not in html


def test_ready_card_unchanged_without_futures_option():
    card = {'symbol': 'FUT', 'company': 'Futures Test Ltd', 'trade_date': '2026-11-26', 'stale': True,
            'status': 'OK', 'close': 118, 'change': 5, 'pct': 5 / 113 * 100, 'high': 119, 'low': 113,
            'avg_price': 116, 'volume': 24000, 'week': {'change': 8, 'pct': 8 / 110 * 100},
            'month': {'change': 18, 'pct': 18.0}}
    html = _node_render('smallSymbolCard1321(' + json.dumps(card) + ', {}, {hideSelectedSessions:true})')
    assert 'quick-futures-tag1387' not in html
    assert 'Futures volume as % of Ready volume' not in html
    assert html.count('small-metric1321') == 9


def test_quick_view_composition_renders_futures_card_only_when_present():
    src = (STATIC / 'quickView1343.js').read_text()
    assert 'quick-has-futures1387' in src
    assert "r.futures_card?smallSymbolCard1321(r.futures_card,{},{hideSelectedSessions:true,futuresCard:true}):''" in src
    assert "smallSymbolCard1321(r.card,{}, {hideSelectedSessions:true})" in src


def test_futures_layout_grid_and_tightening():
    css = (STATIC / 'styles.css').read_text()
    # Three columns only when futures exist; the plain two-column grid
    # (and therefore the no-futures layout) is untouched.
    assert '.quick-cards1343 {display:grid;grid-template-columns:minmax(250px,360px) minmax(0,1fr);gap:20px;margin-bottom:20px;align-items:start}' in css
    assert '.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(250px,300px) minmax(250px,300px) minmax(0,1fr);gap:16px}' in css
    assert '@media(max-width:1400px){.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(250px,1fr) minmax(250px,1fr)}.quick-cards1343.quick-has-futures1387 .quick-side1347{grid-column:1/-1}}' in css
    assert '@media(max-width:650px){.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(0,1fr)}.quick-cards1343.quick-has-futures1387 .quick-side1347{grid-column:auto}}' in css
    assert '.quick-futures-tag1387{' in css
    # Modest tightening only: right-hand gaps and the Technical grid.
    assert '.quick-side1347{gap:14px}' in css
    assert '.quick-tech1343{gap:12px;grid-template-columns:repeat(auto-fit,minmax(100px,1fr))}' in css
    # Colours are untouched.
    assert '--pos-green: #03D815' in css and '--neg-red: #F63131' in css


def test_version_and_pins():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.87"') == 6
    assert '"1.3.86"' not in main
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.87' in html
    assert 'Trading workspace · v1.3.87' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.87" />' in html
    assert '<script src="/market1321.js?v=1.3.87"></script>' in html
    assert '<script src="/quickView1343.js?v=1.3.87"></script>' in html
    # app.js is unchanged this round, so its pin stays at v1.3.86.
    assert '<script src="/app.js?v=1.3.86"></script>' in html
