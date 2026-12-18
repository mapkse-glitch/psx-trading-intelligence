"""Abnormal Behaviour tab (v1.3.77): 3+ consecutive estimated lock touches.

A symbol qualifies ONLY with a run of 3 or more consecutive upper locks
or 3 or more consecutive lower locks between 1 Oct 2023 and the latest
stored session. Base price is the last stored close on or before
1 Oct 2023 (1 Oct 2023 was a Sunday); a symbol listed later has no base
and null gains but still qualifies. High is the highest session high
since 1 Oct 2023, ties keeping the first date.

Tests run against a fresh temp DB (not the shared test DB) so the counts
are exact: the shared DB already holds other fixtures' lock streaks.
"""
import tempfile
from pathlib import Path

from psx_app.database.schema import get_connection, init_db
from psx_app.services.abnormal1377 import Abnormal1377, _longest_runs

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'


def _bar(c, sym, d, o, h, l, cl, pr, vol=1000):
    c.execute('INSERT INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
              (d, sym, o, h, l, cl, pr, (h + l) / 2, vol))


def _fresh_db():
    tmp = Path(tempfile.mkdtemp(prefix='psx-abnormal-'))
    db = tmp / 'app.db'
    init_db(db)
    with get_connection(db) as c:
        for sym in ('UP3', 'LOW3', 'TWO', 'LATE', 'TIE', 'BOTH'):
            c.execute("INSERT INTO company_reference(list_name,symbol,company,sector) VALUES ('SEL_COMP_LIST',?,?,'Technology')",
                      (sym, sym + ' Test Ltd'))
        # UP3: 3 consecutive upper touches 2023-10-02..04, then a quiet bar.
        _bar(c, 'UP3', '2023-09-29', 45, 46, 44, 45, 44)
        _bar(c, 'UP3', '2023-10-02', 45, 49.5, 44, 49.5, 45)
        _bar(c, 'UP3', '2023-10-03', 49.5, 54.45, 48, 54.45, 49.5)
        _bar(c, 'UP3', '2023-10-04', 54.45, 59.9, 53, 59.9, 54.45)
        _bar(c, 'UP3', '2023-10-05', 59.9, 59.5, 55, 56, 59.9)
        # LOW3: 3 consecutive lower touches 2023-10-02..04, then a quiet bar.
        _bar(c, 'LOW3', '2023-09-29', 100, 101, 99, 100, 99)
        _bar(c, 'LOW3', '2023-10-02', 100, 101, 90, 90, 100)
        _bar(c, 'LOW3', '2023-10-03', 90, 91, 81, 81, 90)
        _bar(c, 'LOW3', '2023-10-04', 81, 82, 72.9, 72.9, 81)
        _bar(c, 'LOW3', '2023-10-05', 72.9, 75, 70, 74, 72.9)
        # TWO: only 2 consecutive upper touches — must NOT appear.
        _bar(c, 'TWO', '2023-09-29', 50, 51, 49, 50, 49)
        _bar(c, 'TWO', '2023-10-02', 50, 55, 49, 55, 50)
        _bar(c, 'TWO', '2023-10-03', 55, 60.5, 54, 60.5, 55)
        _bar(c, 'TWO', '2023-10-04', 60.5, 61, 59, 60, 60.5)
        # LATE: listed after 1 Oct 2023 — qualifies with no base price.
        _bar(c, 'LATE', '2024-01-02', 20, 22, 19, 22, 20)
        _bar(c, 'LATE', '2024-01-03', 22, 24.2, 21, 24.2, 22)
        _bar(c, 'LATE', '2024-01-04', 24.2, 26.62, 23, 26.62, 24.2)
        _bar(c, 'LATE', '2024-01-05', 26.62, 26, 25, 25.5, 26.62)
        # TIE: two pre-Oct closes (base must be the 29 Sep one, 12, not 10);
        # the max high 15.97 occurs twice — the first date must win.
        _bar(c, 'TIE', '2023-09-28', 10, 11, 9, 10, 9)
        _bar(c, 'TIE', '2023-09-29', 12, 12.5, 11, 12, 10)
        _bar(c, 'TIE', '2023-10-02', 12, 13.2, 11, 13.2, 12)
        _bar(c, 'TIE', '2023-10-03', 13.2, 14.52, 12, 14.52, 13.2)
        _bar(c, 'TIE', '2023-10-04', 14.52, 15.97, 13, 15.97, 14.52)
        _bar(c, 'TIE', '2023-10-05', 15.97, 15.97, 15.0, 15.0, 15.97)
        _bar(c, 'TIE', '2023-10-06', 15.0, 14, 13.8, 13.5, 15.0)
        # BOTH: a 3 upper run, then a 3 lower run.
        _bar(c, 'BOTH', '2023-09-29', 20, 21, 19, 20, 19)
        _bar(c, 'BOTH', '2023-10-02', 20, 22, 19, 22, 20)
        _bar(c, 'BOTH', '2023-10-03', 22, 24.2, 21, 24.2, 22)
        _bar(c, 'BOTH', '2023-10-04', 24.2, 26.62, 23, 26.62, 24.2)
        _bar(c, 'BOTH', '2023-10-05', 26.62, 26, 25, 25, 26.62)
        _bar(c, 'BOTH', '2023-10-06', 25, 25.5, 22.5, 22.5, 25)
        _bar(c, 'BOTH', '2023-10-09', 22.5, 23, 20.25, 20.25, 22.5)
        _bar(c, 'BOTH', '2023-10-10', 20.25, 20.5, 18.23, 18.23, 20.25)
        _bar(c, 'BOTH', '2023-10-11', 18.23, 19, 17, 18, 18.23)
        c.commit()
    return db


DB = _fresh_db()


def _report():
    return Abnormal1377(DB).report()


def _row(sym):
    r = _report()
    return next(x for x in r['rows'] if x['symbol'] == sym)


def test_threshold_three_qualifies_two_does_not():
    assert _longest_runs([(True, False)] * 3)['upper'][0] == 3
    assert _longest_runs([(True, False)] * 2)['upper'][0] == 2
    # A None (unassessable session) breaks the run instead of bridging it.
    assert _longest_runs([(True, False), (None, None), (True, False), (True, False)])['upper'][0] == 2
    # Both sides are tracked independently.
    both = _longest_runs([(True, True)] * 3)
    assert both['upper'][0] == 3 and both['lower'][0] == 3
    r = _report()
    assert {x['symbol'] for x in r['rows']} == {'UP3', 'LOW3', 'LATE', 'TIE', 'BOTH'}
    assert r['counts'] == {'total': 5, 'upper_only': 3, 'lower_only': 1, 'both': 1}
    assert r['universe'] == 6
    assert r['base_date'] == '2023-10-01'
    assert r['as_of'] == '2024-01-05'


def test_upper_qualifier_figures():
    r = _row('UP3')
    assert r['base'] == 45.0 and r['base_date'] == '2023-09-29'
    assert r['high'] == 59.9 and r['high_date'] == '2023-10-04'
    assert abs(r['gain_rs'] - 14.9) < 1e-9
    assert abs(r['gain_pct'] - 14.9 * 100 / 45) < 1e-9
    assert r['current'] == 56.0 and r['current_date'] == '2023-10-05'
    assert abs(r['below_high_rs'] - 3.9) < 1e-9
    assert abs(r['below_high_pct'] - (56 - 59.9) * 100 / 59.9) < 1e-9
    assert r['max_upper_streak'] == 3 and r['max_lower_streak'] == 0
    assert r['qualified_by'] == 'Upper'
    assert r['longest_streak'] == {'side': 'Upper', 'count': 3, 'start': '2023-10-02', 'end': '2023-10-04'}
    assert r['company'] == 'UP3 Test Ltd'


def test_lower_qualifier_figures():
    r = _row('LOW3')
    assert r['base'] == 100.0
    assert r['high'] == 101.0 and r['high_date'] == '2023-10-02'
    assert abs(r['gain_rs'] - 1.0) < 1e-9 and abs(r['gain_pct'] - 1.0) < 1e-9
    assert r['current'] == 74.0
    assert abs(r['below_high_rs'] - 27.0) < 1e-9
    assert abs(r['below_high_pct'] - (74 - 101) * 100 / 101) < 1e-9
    assert r['max_upper_streak'] == 0 and r['max_lower_streak'] == 3
    assert r['qualified_by'] == 'Lower'
    assert r['longest_streak'] == {'side': 'Lower', 'count': 3, 'start': '2023-10-02', 'end': '2023-10-04'}


def test_late_listed_symbol_has_no_base_but_qualifies():
    r = _row('LATE')
    assert r['base'] is None and r['base_date'] is None
    assert r['gain_rs'] is None and r['gain_pct'] is None
    assert r['high'] == 26.62 and r['high_date'] == '2024-01-04'
    assert r['current'] == 25.5
    assert abs(r['below_high_rs'] - 1.12) < 1e-9
    assert r['qualified_by'] == 'Upper'


def test_base_uses_last_close_on_or_before_1_oct_and_first_high_date_wins():
    r = _row('TIE')
    assert r['base'] == 12.0 and r['base_date'] == '2023-09-29'
    assert r['high'] == 15.97 and r['high_date'] == '2023-10-04'
    assert abs(r['gain_rs'] - 3.97) < 1e-9
    assert abs(r['gain_pct'] - 3.97 * 100 / 12) < 1e-9
    assert r['current'] == 13.5
    assert abs(r['below_high_rs'] - 2.47) < 1e-9
    assert abs(r['below_high_pct'] - (13.5 - 15.97) * 100 / 15.97) < 1e-9


def test_both_sides_qualifier():
    r = _row('BOTH')
    assert r['max_upper_streak'] == 3 and r['max_lower_streak'] == 3
    assert r['qualified_by'] == 'Both'
    assert r['longest_streak']['count'] == 3
    assert r['high'] == 26.62 and r['current'] == 18.0
    assert abs(r['gain_pct'] - 6.62 * 100 / 20) < 1e-9


def test_default_sort_is_gain_pct_descending_nulls_last():
    rows = _report()['rows']
    assert [x['symbol'] for x in rows] == ['UP3', 'BOTH', 'TIE', 'LOW3', 'LATE']
    assert rows[-1]['gain_pct'] is None


def test_frontend_tab_filter_search_sort_and_rules():
    tabs = (STATIC / 'market1321.js').read_text()
    assert "['abnormal','Abnormal Behaviour']" in tabs
    assert tabs.index("'abnormal'") > tabs.index("'heatMap'")
    ui = (STATIC / 'upgrade139.js').read_text()
    assert "if(m.tab==='abnormal'){await renderAbnormal1377(container,ticket);return;}" in ui
    js = (STATIC / 'abnormal1377.js').read_text()
    assert "'/api/v139/market/abnormal-behaviour'" in js
    assert 'renderAbnormal1377' in js
    # Filter AND search sit at the top of the tab, before the table.
    assert 'Lock direction' in js and 'abnormal-search1377' in js
    assert js.index('si-search1336') < js.index('<table class="data-table"')
    assert '<option value="upper"' in js and '<option value="lower"' in js
    # Search covers symbol + company, space-insensitive.
    assert 'abnormalNorm1377(r.symbol)' in js and 'abnormalNorm1377(r.company)' in js
    assert "replace(/\\s+/g,'')" in js
    # Sortable headers: symbol, % gain, % below high, max streak; default
    # sort is % gain descending.
    for key in ("sortHead('symbol'", "sortHead('gain_pct'", "sortHead('below_pct'",
                "sortHead('max_streak'", "sortHead('gain_rs'", "sortHead('below_rs'"):
        assert key in js, key
    assert "sort:'gain_pct',direction:'desc'" in js
    # The intro paragraph that used to state the rules (base rule,
    # Sunday, first high date, estimated locks, 3+ consecutive) was
    # removed in v1.3.84 — the tab is heading-only now. See
    # test_abnormal_tab_has_no_intro_paragraph below.
    routes = (ROOT / 'psx_app' / 'upgrade_routes.py').read_text()
    assert "'/market/abnormal-behaviour'" in routes
    assert 'Abnormal1377' in routes


def test_version_bump_1377():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.161"') == 6
    assert '"1.3.76"' not in main
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.161' in html
    assert 'Trading workspace · v1.3.161' in html
    # app.js changed in v1.3.84 (commission banner removed), so its pin
    # moves to 1.3.86.
    assert '<script src="/app.js?v=1.3.161"></script>' in html
    # upgrade139.js changed in v1.3.80 (KSE-100 contribution tab), so its
    # pin moves to 1.3.80; market1321.js changed again in v1.3.89
    # (Quick View row order), so its pin moves to 1.3.89; abnormal1377.js
    # changed in v1.3.84 (intro paragraph removed), so its pin moves
    # to 1.3.86.
    assert '<script src="/upgrade139.js?v=1.3.161"></script>' in html
    assert '<script src="/market1321.js?v=1.3.161"></script>' in html
    assert '<script src="/abnormal1377.js?v=1.3.161"></script>' in html


def test_abnormal_tab_has_no_intro_paragraph():
    """v1.3.84: the Abnormal Behaviour tab is heading-only (standing
    heading-only rule, as for Financials, Financial Announcements and
    KSE-100). The intro/detail paragraph is gone; the heading, filter
    bar, table and counts stay."""
    js = (STATIC / 'abnormal1377.js').read_text()
    assert 'Every equity symbol with a run of 3 or more' not in js
    assert 'run of 3 or more consecutive estimated upper locks' not in js
    assert 'Price Limit Checker rule' not in js
    assert '<h3>Abnormal Behaviour</h3>' in js
    assert 'Lock direction' in js
    assert 'abnormal-search1377' in js
    assert "aria-label=\"Abnormal behaviour\"" in js
