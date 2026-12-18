"""Quick View Futures cards (v1.3.87; rule revised v1.3.88, rows
reordered v1.3.89, multi-month v1.3.90).

The Quick View gains Futures cards beside the Ready card, built from
the chosen contracts' futures series and rendered only when the symbol
has traded futures. Contract rule (v1.3.90 — Muhammad, 8 Dec 2026
evening; supersedes the v1.3.88 current-month-only rule): one card per
month from the CURRENT calendar month forward in which trading has
happened — December, January, February, … — chronological from the
market date (in December JAN/FEB are next year and sort after DEC).
Past months stay excluded (explicit past years, and yearless tokens
more than six months "forward" such as AUG/NOV seen in December).
The month is parsed from contract_month ignoring variant letters (DEC
and DECB are both December) and honouring explicit years (DEC26 is
December 2026); two variants of one month tie-break on the nearest
last-Friday rule date, then contract_symbol. "Trading has happened"
means the month's selected contract has at least one session with
volume > 0 inside its trading cycle (from six months before its
contract month, so last year's same-named contract cannot count). A
current-month contract past its last Friday is STILL shown (the
card's `stale` flag marks it). WTD/MTD use the SAME global
market-date anchor as the Ready card. Volume % is the latest-session
futures volume divided by the ready volume on that SAME trade date;
missing or zero on either side shows as missing, never 0%.

Fixtures are seeded to end on 2026-11-26 (one session before the suite's
global market date 2026-11-27) so the 27 Nov heat-map counts and top-10
lists other tests assert are untouched; the file is self-contained and
also passes alone (market date 2026-11-26 then). December/January are forward months from the November market date,
so report-level tests assert the December + January cards there;
December/January market cases call _futures_cards /
_select_futures_contracts directly with explicit market dates. All
expected figures below are hand-computed from the seeded bars.
"""
import json
import subprocess
from pathlib import Path

import pytest

from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.quick_view1343 import (
    QuickView,
    _contract_month_number,
    _futures_cards,
    _select_futures_contracts,
    movement_for,
)
from psx_app.services.result_cache import CACHE_VERSION_OVERRIDES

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
        # FUT holds December (DECB) and January (JAN) contracts: from
        # the November market date both are forward months with
        # trading, so v1.3.90 shows two Futures cards (the v1.3.88
        # current-month-only rule showed none in November).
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
        # EXP has ready bars but only an October contract (OCT26: last
        # Friday 30 Oct 2026) — a past month from November, so no card.
        for args in [
            ('EXP', '2026-11-25', 49, 51, 49, 50, 49, 5000),
            ('EXP', '2026-11-26', 50, 52, 50, 51, 50, 6000),
        ]:
            _ebar(c, *args)
        _fbar(c, 'EXP', 'OCT26', '2026-11-25', 49, 51, 49, 50, 49, 100)
        _fbar(c, 'EXP', 'OCT26', '2026-11-26', 50, 52, 50, 51, 50, 200)
        # FUTZERO: December contract whose latest futures volume is 0
        # (volume % missing) — exercised directly with a December
        # market date below.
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


def _frow(sym, month, d, o, h, l, cl, pr, vol):
    return {'trade_date': d, 'contract_symbol': f'{sym}-{month}', 'contract_month': month,
            'open': o, 'high': h, 'low': l, 'close': cl, 'pr_close': pr,
            'avg_price': (h + l) / 2, 'volume': vol}


def test_ready_card_unchanged_and_forward_month_cards_in_november():
    r = QuickView(DB_PATH).report('FUT')
    # The market date is 2026-11-27 in the full suite and 2026-11-26 when
    # this file runs alone; both sit in November, and FUT holds traded
    # December and January contracts, so under the v1.3.90 rule there
    # are two Futures cards, chronological: December, then January.
    assert r['market_date'] in ('2026-11-26', '2026-11-27')
    assert 'futures_card' not in r
    # v1.3.104: a futures card shows only when the contract traded on
    # the latest market date. Both contracts last traded 26 Nov, so
    # they appear only when the market date is 26 Nov (file run alone);
    # in the full suite the market date is 27 Nov and neither shows.
    if r['market_date'] == '2026-11-26':
        assert [c['symbol'] for c in r['futures_cards']] == ['FUT-DECB', 'FUT-JAN']
    else:
        assert r['futures_cards'] == []
        return
    dec, jan = r['futures_cards']
    assert dec['contract_year'] == 2026 and jan['contract_year'] == 2027
    # DECB latest 2026-11-26 close 120, volume 2,400 of ready 24,000.
    assert dec['close'] == 120 and dec['volume'] == 2400
    assert dec['volume_pct'] == pytest.approx(10.0)
    assert dec['week'] == {'change': 8, 'pct': pytest.approx(8 / 112 * 100), 'baseline': 112}
    assert dec['month'] == {'change': 18, 'pct': pytest.approx(18 / 102 * 100), 'baseline': 102}
    # JAN latest close 122, volume 600 of ready 24,000 = 2.5%; no JAN
    # bar before Monday 23 Nov or 1 Nov, so both movements are missing.
    assert jan['close'] == 122 and jan['volume_pct'] == pytest.approx(2.5)
    assert jan['week'] == {'change': None, 'pct': None, 'baseline': None}
    assert jan['month'] == {'change': None, 'pct': None, 'baseline': None}
    # Ready card is unchanged by this round: latest 118 vs pr_close 113.
    card = r['card']
    assert card['close'] == 118 and card['change'] == 5
    assert card['week'] == {'change': 8, 'pct': pytest.approx(8 / 110 * 100), 'baseline': 110}
    assert card['month'] == {'change': 18, 'pct': pytest.approx(18.0), 'baseline': 100}


def test_futures_cards_december_and_january_both_shown_in_december():
    # Market Monday 7 Dec 2026: DEC is the current month and JAN (2027)
    # is a traded forward month — v1.3.90 shows both, DEC first.
    rows = [
        _frow('FUT', 'DEC', '2026-11-30', 101, 103, 100, 102, 101, 1000),
        _frow('FUT', 'DEC', '2026-12-04', 108, 114, 107, 112, 108, 2000),
        _frow('FUT', 'DEC', '2026-12-07', 115, 121, 115, 120, 115, 2400),
        _frow('FUT', 'JAN', '2026-12-04', 120, 122, 119, 121, 120, 500),
        _frow('FUT', 'JAN', '2026-12-07', 121, 123, 120, 122, 121, 600),
    ]
    ready = {'2026-11-30': 10000, '2026-12-04': 20000, '2026-12-07': 24000}
    cards = _futures_cards('FUT', 'Futures Test Ltd', rows, '2026-12-07', ready)
    assert [c['symbol'] for c in cards] == ['FUT-DEC', 'FUT-JAN']
    fut, jan = cards
    assert fut['symbol'] == 'FUT-DEC' and fut['contract_symbol'] == 'FUT-DEC'
    assert fut['contract_month'] == 'DEC' and fut['rule_date'] == '2026-12-24'
    assert fut['company'] == 'Futures Test Ltd'
    assert fut['trade_date'] == '2026-12-07' and fut['stale'] is False
    assert fut['close'] == 120 and fut['high'] == 121 and fut['low'] == 115
    assert fut['avg_price'] == 118 and fut['volume'] == 2400
    assert fut['change'] == 5 and fut['pct'] == pytest.approx(5 / 115 * 100)
    # WTD: baseline is the last DEC close before Monday 7 Dec (112 on
    # 4 Dec); MTD: baseline is the last DEC close before 1 Dec (102).
    assert fut['week'] == {'change': 8, 'pct': pytest.approx(8 / 112 * 100), 'baseline': 112}
    assert fut['month'] == {'change': 18, 'pct': pytest.approx(18 / 102 * 100), 'baseline': 102}
    # Volume % by hand: latest futures volume 2,400 / ready volume on the
    # SAME date 24,000 x 100 = 10.0%.
    assert fut['volume_pct'] == pytest.approx(10.0)
    # The January card is built exactly the same way: latest 122 vs
    # pr_close 121, volume 600 of ready 24,000 = 2.5%.
    assert jan['contract_month'] == 'JAN' and jan['contract_year'] == 2027
    assert jan['rule_date'] == '2027-01-29' and jan['close'] == 122
    assert jan['change'] == 1 and jan['volume_pct'] == pytest.approx(2.5)


def test_futures_card_january_contract_chosen_and_december_excluded():
    # Market Tuesday 5 Jan 2027: JAN is the current month; the DEC
    # contract is now a past month (yearless DEC would resolve to
    # Dec 2027, eleven months "forward") and must be excluded.
    rows = [
        _frow('FUT', 'JAN', '2026-12-31', 128, 131, 128, 130, 128, 700),
        _frow('FUT', 'JAN', '2027-01-04', 130, 133, 130, 132, 130, 800),
        _frow('FUT', 'JAN', '2027-01-05', 132, 135, 132, 134, 132, 900),
        _frow('FUT', 'DEC', '2027-01-05', 138, 141, 138, 140, 138, 400),
    ]
    ready = {'2026-12-31': 10000, '2027-01-04': 11000, '2027-01-05': 12000}
    cards = _futures_cards('FUT', 'Futures Test Ltd', rows, '2027-01-05', ready)
    assert [c['symbol'] for c in cards] == ['FUT-JAN']
    fut = cards[0]
    assert fut['symbol'] == 'FUT-JAN' and fut['contract_month'] == 'JAN'
    assert fut['rule_date'] == '2027-01-29'
    assert fut['trade_date'] == '2027-01-05' and fut['stale'] is False
    assert fut['close'] == 134 and fut['change'] == 2
    assert fut['pct'] == pytest.approx(2 / 132 * 100)
    # Monday 4 Jan: baseline is the last JAN close before it (130 on
    # 31 Dec); month start 1 Jan has the same baseline.
    assert fut['week'] == {'change': 4, 'pct': pytest.approx(4 / 130 * 100), 'baseline': 130}
    assert fut['month'] == {'change': 4, 'pct': pytest.approx(4 / 130 * 100), 'baseline': 130}
    assert fut['volume_pct'] == pytest.approx(900 / 12000 * 100)


def test_futures_card_current_month_shown_after_last_friday():
    # Market Monday 28 Dec 2026, past December expiry (Thu 24 Dec; 25 Dec holiday):
    # the expired DEC contract STILL shows because it traded on the
    # latest date (28 Dec); a forward month that did not trade on the
    # latest date gets no card at all (v1.3.104 — no stale cards).
    rows = [
        _frow('FUT', 'DEC', '2026-12-23', 108, 111, 108, 110, 108, 1000),
        _frow('FUT', 'DEC', '2026-12-24', 110, 113, 110, 112, 110, 1100),
        _frow('FUT', 'DEC', '2026-12-28', 112, 115, 112, 114, 112, 1200),
        _frow('FUT', 'JAN', '2026-12-24', 115, 117, 115, 116, 115, 500),
    ]
    ready = {'2026-12-23': 5000, '2026-12-24': 6000, '2026-12-28': 7000}
    cards = _futures_cards('FUT', 'Futures Test Ltd', rows, '2026-12-28', ready)
    assert [c['symbol'] for c in cards] == ['FUT-DEC']
    fut = cards[0]
    assert fut['symbol'] == 'FUT-DEC' and fut['contract_month'] == 'DEC'
    assert fut['rule_date'] == '2026-12-24'
    assert fut['trade_date'] == '2026-12-28' and fut['stale'] is False
    assert fut['close'] == 114 and fut['change'] == 2


def test_futures_card_january_contract_chosen_and_december_excluded():
    # Market Tuesday 5 Jan 2027: JAN is the current month; the DEC
    # contract is now a past month (yearless DEC would resolve to
    # Dec 2027, eleven months "forward") and must be excluded.
    rows = [
        _frow('FUT', 'JAN', '2026-12-31', 128, 131, 128, 130, 128, 700),
        _frow('FUT', 'JAN', '2027-01-04', 130, 133, 130, 132, 130, 800),
        _frow('FUT', 'JAN', '2027-01-05', 132, 135, 132, 134, 132, 900),
        _frow('FUT', 'DEC', '2027-01-05', 138, 141, 138, 140, 138, 400),
    ]
    ready = {'2026-12-31': 10000, '2027-01-04': 11000, '2027-01-05': 12000}
    cards = _futures_cards('FUT', 'Futures Test Ltd', rows, '2027-01-05', ready)
    assert [c['symbol'] for c in cards] == ['FUT-JAN']
    fut = cards[0]
    assert fut['symbol'] == 'FUT-JAN' and fut['contract_month'] == 'JAN'
    assert fut['rule_date'] == '2027-01-29'
    assert fut['trade_date'] == '2027-01-05' and fut['stale'] is False
    assert fut['close'] == 134 and fut['change'] == 2
    assert fut['pct'] == pytest.approx(2 / 132 * 100)
    # Monday 4 Jan: baseline is the last JAN close before it (130 on
    # 31 Dec); month start 1 Jan has the same baseline.
    assert fut['week'] == {'change': 4, 'pct': pytest.approx(4 / 130 * 100), 'baseline': 130}
    assert fut['month'] == {'change': 4, 'pct': pytest.approx(4 / 130 * 100), 'baseline': 130}
    assert fut['volume_pct'] == pytest.approx(900 / 12000 * 100)


def test_dgkc_futures_cards():
    # Regression (v1.3.88, Item 2): DGKC returned no Futures card live
    # on 8 Dec 2026 although DGKC-DECB rows exist in production (latest
    # 7 Dec 2026 close 199.34). The rows were present; the null came from
    # a stale persisted QuickView cache (see the cache-namespace test
    # below). A DGKC fixture with futures rows must yield a card.
    rows = [
        _frow('DGKC', 'DECB', '2026-12-04', 200, 202, 199, 201.0, 200.0, 1000),
        _frow('DGKC', 'DECB', '2026-12-07', 201, 203, 198, 199.34, 201.0, 1500),
        _frow('DGKC', 'JAN', '2026-12-07', 204, 206, 204, 205.0, 204.0, 900),
    ]
    ready = {'2026-12-04': 2000000, '2026-12-07': 3000000}
    assert [c['contract_symbol'] for c in _select_futures_contracts(rows, '2026-12-07')] == ['DGKC-DECB', 'DGKC-JAN']
    cards = _futures_cards('DGKC', 'D.G. Khan Cement Company Limited', rows, '2026-12-07', ready)
    assert [c['symbol'] for c in cards] == ['DGKC-DECB', 'DGKC-JAN']
    fut = cards[0]
    assert fut['symbol'] == 'DGKC-DECB' and fut['contract_symbol'] == 'DGKC-DECB'
    assert fut['contract_month'] == 'DECB' and fut['rule_date'] == '2026-12-24'
    assert fut['trade_date'] == '2026-12-07' and fut['stale'] is False
    assert fut['close'] == 199.34 and fut['volume'] == 1500
    assert fut['change'] == pytest.approx(-1.66) and fut['pct'] == pytest.approx(-1.66 / 201.0 * 100)
    assert fut['volume_pct'] == pytest.approx(1500 / 3000000 * 100)


def test_quick_view_cache_namespace_bumped_for_futures_card_shape():
    # Regression (v1.3.88, Item 2): v1.3.87 added the futures_card key to
    # QuickView.report without bumping its persisted-result cache
    # namespace ('1.3.70'), so reports cached the same day under the same
    # revision by pre-1.3.87 code were served live with NO futures_card
    # key at all — DGKC, OGDC, UBL, MLCF, NBP, NRL, PPL and TRG all
    # returned null on 8 Dec 2026 despite having December futures rows
    # in production. The namespace must move with the shape, or the
    # stale payloads survive the deploy. v1.3.90 changed the shape
    # again (single futures_card -> futures_cards list), so the
    # namespace is '1.3.90' and a report carries the new key, never
    # the old one.
    assert CACHE_VERSION_OVERRIDES['psx_app.services.quick_view1343.QuickView.report'] == '1.3.157'
    r = QuickView(DB_PATH).report('READYONLY')
    assert r['futures_cards'] == [] and 'futures_card' not in r


def test_futures_cards_absent_without_futures():
    # READYONLY has ready bars only: no card, no placeholder.
    r = QuickView(DB_PATH).report('READYONLY')
    assert r['futures_cards'] == []
    assert r['card']['status'] == 'OK'


def test_futures_cards_absent_when_only_past_month_contract():
    # EXP has ready bars but only an October contract (OCT26): a past
    # month from November, so no card.
    r = QuickView(DB_PATH).report('EXP')
    assert r['card']['status'] == 'OK'
    assert r['futures_cards'] == []


def test_futures_volume_pct_missing_when_futures_volume_zero():
    # FUTZERO's December contract, market Monday 7 Dec 2026: the latest
    # futures volume is 0 — no trade on the latest date — so under the
    # v1.3.104 rule there is no card at all (the volume % is missing
    # because the card itself is absent, never 0%).
    rows = [
        _frow('FUTZERO', 'DEC', '2026-12-03', 50, 52, 50, 51, 50, 100),
        _frow('FUTZERO', 'DEC', '2026-12-07', 51, 54, 51, 53, 51, 0),
    ]
    ready = {'2026-12-03': 5000, '2026-12-07': 6000}
    cards = _futures_cards('FUTZERO', 'Zero Futures Volume Test Ltd', rows, '2026-12-07', ready)
    assert cards == []


def test_no_data_symbol_has_no_futures_cards():
    r = QuickView(DB_PATH).report('NOFUT')
    assert r['status'] == 'NO_DATA' and r['futures_cards'] == []


def test_futures_volume_pct_missing_when_ready_volume_zero():
    rows = [{'trade_date': '2026-12-07', 'contract_symbol': 'X-DEC', 'contract_month': 'DEC',
             'open': 10, 'high': 11, 'low': 9, 'close': 10, 'pr_close': 9, 'avg_price': 10, 'volume': 100}]
    cards = _futures_cards('X', 'X Ltd', rows, '2026-12-07', {'2026-12-07': 0})
    assert len(cards) == 1 and cards[0]['volume_pct'] is None
    cards = _futures_cards('X', 'X Ltd', rows, '2026-12-07', {})
    assert len(cards) == 1 and cards[0]['volume_pct'] is None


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


def test_contract_month_number_ignores_variants_and_years():
    assert _contract_month_number('DEC') == 12
    assert _contract_month_number('DECB') == 12
    assert _contract_month_number('DEC26') == 12
    assert _contract_month_number('dec') == 12
    assert _contract_month_number('JAN') == 1
    assert _contract_month_number('OCTB') == 10
    assert _contract_month_number('FOO') is None
    assert _contract_month_number('') is None
    assert _contract_month_number(None) is None


def test_select_futures_contracts_current_month_forward():
    rows = [{'contract_symbol': 'X-JAN', 'contract_month': 'JAN'},
            {'contract_symbol': 'X-DECB', 'contract_month': 'DECB'},
            {'contract_symbol': 'X-OCT26', 'contract_month': 'OCT26'}]
    # November: December and January are forward months (chronological,
    # JAN resolving to 2027); October 2026 is past and excluded.
    chosen = _select_futures_contracts(rows, '2026-11-27')
    assert [(c['contract_symbol'], c['contract_year']) for c in chosen] == [('X-DECB', 2026), ('X-JAN', 2027)]
    assert chosen[0]['rule_date'] == '2026-12-24' and chosen[1]['rule_date'] == '2027-01-29'
    # December: DECB is the current month, JAN the forward month.
    chosen = _select_futures_contracts(rows, '2026-12-07')
    assert [c['contract_symbol'] for c in chosen] == ['X-DECB', 'X-JAN']
    # January: JAN is the current month; DEC is now a past month
    # (yearless DEC would resolve eleven months "forward") and OCT26
    # is explicitly past — both excluded.
    chosen = _select_futures_contracts(rows, '2027-01-05')
    assert [(c['contract_symbol'], c['contract_year'], c['rule_date']) for c in chosen] == [('X-JAN', 2027, '2027-01-29')]
    # DEC and DECB are distinct contracts of the same month; one card
    # per month and the tie breaks on contract_symbol, so DEC wins.
    rows = [{'contract_symbol': 'X-DECB', 'contract_month': 'DECB'},
            {'contract_symbol': 'X-DEC', 'contract_month': 'DEC'}]
    assert [c['contract_symbol'] for c in _select_futures_contracts(rows, '2026-12-07')] == ['X-DEC']
    # Explicit-year DEC26 is December 2026, the current month; in
    # January 2027 the same token is explicitly past and excluded.
    rows = [{'contract_symbol': 'X-DEC26', 'contract_month': 'DEC26'}]
    assert _select_futures_contracts(rows, '2026-12-07')[0]['contract_symbol'] == 'X-DEC26'
    assert _select_futures_contracts(rows, '2027-01-05') == []
    # A current-month contract past its last Friday (28 Dec 2026) is
    # STILL chosen — the selector never drops the current month.
    rows = [{'contract_symbol': 'X-DEC', 'contract_month': 'DEC'}]
    assert _select_futures_contracts(rows, '2026-12-28')[0]['rule_date'] == '2026-12-24'
    # A past August contract seen in December (AGHA-AUG) is excluded:
    # yearless AUG would resolve eight months "forward", beyond the
    # forward-distance cap.
    rows = [{'contract_symbol': 'AGHA-AUG', 'contract_month': 'AUG'}]
    assert _select_futures_contracts(rows, '2026-12-07') == []
    # Non-consecutive forward months keep chronological order across
    # the year rollover: December, then February (no January).
    rows = [{'contract_symbol': 'X-FEB', 'contract_month': 'FEB'},
            {'contract_symbol': 'X-DECB', 'contract_month': 'DECB'}]
    chosen = _select_futures_contracts(rows, '2026-12-07')
    assert [(c['contract_symbol'], c['contract_year']) for c in chosen] == [('X-DECB', 2026), ('X-FEB', 2027)]
    # Unknown month and empty rows: no contract.
    assert _select_futures_contracts([{'contract_symbol': 'X-FOO', 'contract_month': 'FOO'}], '2026-12-07') == []
    assert _select_futures_contracts([], '2026-12-07') == []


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
    # v1.3.89 Quick View row order: Week/Month to date above Average/Volume,
    # the Futures volume-% row last.
    html = _node_render('smallSymbolCard1321(' + json.dumps(_FUT_CARD) + ', {}, {hideSelectedSessions:true,futuresCard:true,quickViewRows:true})')
    assert '<h3 class="pos">FUT-DECB <span class="quick-futures-tag1387">Futures</span></h3>' in html
    assert 'Futures Test Ltd' in html and '2026-11-26' in html
    labels = ['Latest close', 'DoD change', 'DoD change (%)', 'Latest high', 'Latest low',
              'Week to date', 'Month to date', 'Average', 'Volume',
              'Futures volume as % of Ready volume (latest day)']
    assert [html.index(label) for label in labels] == sorted(html.index(label) for label in labels)
    assert '10.00%' in html and '2400' in html
    assert html.count('small-metric1321') == 10
    assert 'Based on Selected Sessions' not in html


def test_futures_volume_pct_missing_shows_not_available_never_zero():
    card = {**_FUT_CARD, 'volume_pct': None}
    html = _node_render('smallSymbolCard1321(' + json.dumps(card) + ', {}, {hideSelectedSessions:true,futuresCard:true,quickViewRows:true})')
    assert 'Futures volume as % of Ready volume (latest day)' in html
    assert 'Not available' in html and '0.00%' not in html


def test_ready_card_quick_view_row_order_without_futures_option():
    card = {'symbol': 'FUT', 'company': 'Futures Test Ltd', 'trade_date': '2026-11-26', 'stale': True,
            'status': 'OK', 'close': 118, 'change': 5, 'pct': 5 / 113 * 100, 'high': 119, 'low': 113,
            'avg_price': 116, 'volume': 24000, 'week': {'change': 8, 'pct': 8 / 110 * 100},
            'month': {'change': 18, 'pct': 18.0}}
    html = _node_render('smallSymbolCard1321(' + json.dumps(card) + ', {}, {hideSelectedSessions:true,quickViewRows:true})')
    assert 'quick-futures-tag1387' not in html
    assert 'Futures volume as % of Ready volume' not in html
    assert html.count('small-metric1321') == 9
    # v1.3.89: the Ready card takes the same Quick View order — Week/Month
    # to date directly above Average/Volume, which is its last row.
    labels = ['Latest close', 'DoD change', 'DoD change (%)', 'Latest high', 'Latest low',
              'Week to date', 'Month to date', 'Average', 'Volume']
    assert [html.index(label) for label in labels] == sorted(html.index(label) for label in labels)


def test_default_row_order_kept_for_non_quick_view_callers():
    # The reorder is scoped to Quick View (options.quickViewRows): the
    # sector cards call the renderer with no options and keep the original
    # order — Average/Volume above Week/Month to date, then the Selected
    # Sessions section.
    card = {'symbol': 'FUT', 'company': 'Futures Test Ltd', 'trade_date': '2026-11-26', 'stale': True,
            'status': 'OK', 'close': 118, 'change': 5, 'pct': 5 / 113 * 100, 'high': 119, 'low': 113,
            'avg_price': 116, 'volume': 24000, 'session_count': 14,
            'session_first': '2026-11-06', 'session_high': 121, 'session_low': 109,
            'week': {'change': 8, 'pct': 8 / 110 * 100}, 'month': {'change': 18, 'pct': 18.0}}
    html = _node_render('smallSymbolCard1321(' + json.dumps(card) + ', {requested:14})')
    labels = ['Latest close', 'DoD change', 'DoD change (%)', 'Latest high', 'Latest low',
              'Average', 'Volume', 'Week to date', 'Month to date', 'Based on Selected Sessions (14)']
    assert [html.index(label) for label in labels] == sorted(html.index(label) for label in labels)
    # The sector call site passes no options, so it cannot opt into the
    # Quick View order.
    src = (STATIC / 'market1321.js').read_text()
    assert 'r.cards.map(c=>smallSymbolCard1321(c,r))' in src


def test_quick_view_composition_renders_futures_cards_only_when_present():
    src = (STATIC / 'quickView1343.js').read_text()
    assert 'quick-has-futures1387' in src
    assert 'quickCardsHtml1390(r)' in src
    assert "const futuresCards=Array.isArray(r.futures_cards)?r.futures_cards:[];" in src
    assert "futuresCards.map(c=>smallSymbolCard1321(c,{},{hideSelectedSessions:true,futuresCard:true,quickViewRows:true})).join('')" in src
    assert "smallSymbolCard1321(r.card,{},{hideSelectedSessions:true,quickViewRows:true,extraHtml:" in src
    assert 'r.futures_card' not in src.replace('r.futures_cards', '')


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
    assert main.count('"1.3.157"') == 6
    assert '"1.3.88"' not in main
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.157' in html
    assert 'Trading workspace · v1.3.157' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.157" />' in html
    # market1321.js and quickView1343.js both changed this round (v1.3.89
    # Quick View row order), so their pins move to v1.3.89.
    assert '<script src="/market1321.js?v=1.3.125"></script>' in html
    assert '<script src="/quickView1343.js?v=1.3.105"></script>' in html
    # app.js is unchanged this round, so its pin stays at v1.3.86.
    assert '<script src="/app.js?v=1.3.157"></script>' in html


def test_stale_variant_does_not_shadow_live_variant():
    # Regression (v1.3.105, Muhammad 11 Dec 2026): HUBC-DEC has a
    # single 29 Oct 2026 session while HUBC-DECB trades daily; the old
    # alphabetical tie-break picked DEC, so under the v1.3.104
    # latest-day rule the HUBC card vanished entirely (FFC-DEC, one
    # 28 Oct session, did the same to FFC-DECB). The most recently
    # traded variant must win, and the card must appear.
    rows = [
        _frow('HUBC', 'DEC', '2026-10-29', 100, 101, 99, 100, 99, 5000),
        _frow('HUBC', 'DECB', '2026-12-08', 100, 101, 99, 100, 99, 288500),
        _frow('HUBC', 'DECB', '2026-12-09', 100, 101, 99, 100, 99, 74000),
        _frow('HUBC', 'DECB', '2026-12-10', 100, 101, 99, 100, 99, 105500),
    ]
    ready = {'2026-12-10': 1000000}
    assert [c['contract_symbol'] for c in _select_futures_contracts(rows, '2026-12-10')] == ['HUBC-DECB']
    cards = _futures_cards('HUBC', 'Hub Power', rows, '2026-12-10', ready)
    assert [c['symbol'] for c in cards] == ['HUBC-DECB']
    assert cards[0]['trade_date'] == '2026-12-10' and cards[0]['volume'] == 105500
