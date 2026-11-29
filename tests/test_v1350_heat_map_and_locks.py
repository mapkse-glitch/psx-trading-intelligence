"""Lock streaks / unusual price moves (Quick View) and the Heat Map tab."""
import pytest
from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.quick_view1343 import QuickView
from psx_app.services.heat_map1350 import HeatMap


def _bar(c, sym, d, o, h, l, cl, pr, vol=1000):
    c.execute('INSERT OR IGNORE INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
              (d, sym, o, h, l, cl, pr, (h + l) / 2, vol))


@pytest.fixture(autouse=True)
def _seed():
    with get_connection(DB_PATH) as c:
        for lst, sym, comp, sec in [
            ('SEL_COMP_LIST', 'AAA', 'AAA Tech Ltd', 'Technology'),
            ('SEL_COMP_LIST', 'BBB', 'BBB Tech Ltd', 'Technology'),
            ('SEL_COMP_LIST', 'CCC', 'CCC Bank Ltd', 'Commercial Banks'),
            ('SEL_COMP_LIST', 'DDD', 'DDD Bank Ltd', 'Commercial Banks'),
            ('SEL_COMP_LIST', 'LOCK', 'Lock Test Ltd', 'Technology'),
            ('SEL_COMP_LIST', 'STRK', 'Streak Test Ltd', 'Technology'),
            ('SEL_COMP_LIST', 'RND', 'RND Test Ltd', 'Technology'),
            ('SECTORWISE', 'EEE', 'EEE Bank Ltd', 'Commercial Banks'),
            ('KSE100', 'AAA', 'AAA Tech Ltd', 'Technology'),
            ('KSE100', 'BBB', 'BBB Tech Ltd', 'Technology'),
        ]:
            c.execute('INSERT OR IGNORE INTO company_reference(list_name,symbol,company,sector) VALUES (?,?,?,?)', (lst, sym, comp, sec))
        # LOCK: upper touch x2, upper touch + negative close, flip to lower + positive close, both locks, then clean.
        for args in [
            ('LOCK', '2026-11-20', 100, 110, 99, 110, 100),
            ('LOCK', '2026-11-23', 110, 121, 108, 121, 110),
            ('LOCK', '2026-11-24', 121, 133.1, 120, 115, 121),
            ('LOCK', '2026-11-25', 115, 116, 103.5, 118, 115),
            ('LOCK', '2026-11-26', 118, 130, 106, 120, 118),
            ('LOCK', '2026-11-27', 120, 125, 119, 124, 120),
        ]:
            _bar(c, *args)
        for args in [
            ('STRK', '2026-11-25', 50, 55, 49, 55, 50),
            ('STRK', '2026-11-26', 55, 60.5, 54, 60.5, 55),
            ('STRK', '2026-11-27', 60.5, 66.55, 59, 66.55, 60.5),
        ]:
            _bar(c, *args)
        for args in [
            ('AAA', '2026-11-20', 90, 92, 89, 90, 88),
            ('AAA', '2026-11-27', 100, 112, 99, 110, 100),
            ('BBB', '2026-11-20', 100, 101, 99, 100, 102),
            ('BBB', '2026-11-27', 95, 96, 94, 95, 100),
            ('CCC', '2026-11-20', 100, 101, 99, 100, 99),
            ('CCC', '2026-11-27', 100, 101, 99, 100, 100),
            ('DDD', '2026-11-20', 50, 51, 49, 50, 49),
            ('EEE', '2026-11-20', 50, 51, 49, 50, 49),
            ('EEE', '2026-11-27', 50, 51, 49, 50, 50),
            ('RND', '2026-11-27', 1000, 1001, 999, 999.99, 1000),
        ]:
            _bar(c, *args)
        # NVL has no avg_price: value must fall back to close x volume.
        c.execute("INSERT OR IGNORE INTO company_reference(list_name,symbol,company,sector) VALUES ('SEL_COMP_LIST','NVL','NVL Test Ltd','Technology')")
        c.execute('INSERT OR IGNORE INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
                  ('2026-11-27', 'NVL', 10, 11, 9, 10, 10, None, 500))
        c.commit()


def test_lock_streak_and_unusual_moves():
    la = QuickView(DB_PATH).report('LOCK')['lock_analysis']
    assert la['streaks'] == []
    # Lower run lasted 2 sessions (25th lower-only, 26th touched both incl. lower).
    assert la['ended'] == {'side': 'lower', 'count': 2, 'start': '2026-11-25', 'end': '2026-11-26', 'partial': False}
    assert [(u['kind'], u['date']) for u in la['unusual']] == [
        ('both_locks', '2026-11-26'), ('lock_flip', '2026-11-25'),
        ('lower_lock_positive_close', '2026-11-25'), ('upper_lock_negative_close', '2026-11-24')]
    la2 = QuickView(DB_PATH).report('STRK')['lock_analysis']
    assert len(la2['streaks']) == 1 and la2['streaks'][0] == {
        'side': 'upper', 'count': 3, 'start': '2026-11-25', 'end': '2026-11-27', 'partial': True}
    assert la2['unusual'] == []


def test_heat_map_day_week_kse100_sector():
    hm = HeatMap(DB_PATH)
    day = hm.report('2026-11-27', 'day', 'all')
    assert day['status'] == 'OK' and day['as_of'] == '2026-11-27'
    assert day['counts']['up'] == 3 and day['counts']['down'] == 1 and day['counts']['unchanged'] == 4
    assert abs(next(m for m in day['members'] if m['symbol'] == 'AAA')['pct'] - 10.0) < 1e-9
    # Treemap sizing fields: volume is today's traded shares, value is
    # volume x avg_price (AAA avg (112+99)/2 = 105.5); NVL has no avg_price
    # so its value falls back to close x volume; DDD has no bar that day.
    aaa = next(m for m in day['members'] if m['symbol'] == 'AAA')
    assert aaa['volume'] == 1000 and abs(aaa['value'] - 105500.0) < 1e-9
    nvl = next(m for m in day['members'] if m['symbol'] == 'NVL')
    assert nvl['volume'] == 500 and abs(nvl['value'] - 5000.0) < 1e-9
    assert day['counts']['total'] == 8 and day['counts']['with_data'] == 8
    k_all = hm.report('2026-11-27', 'day', 'kse100')
    assert next(m for m in k_all['members'] if m['symbol'] == 'AAA')['volume'] == 1000
    # A -0.001% move displays as 0.00% and counts as unchanged, not down.
    assert abs(next(m for m in day['members'] if m['symbol'] == 'RND')['pct'] + 0.001) < 1e-9
    assert day['counts']['down'] == 1
    assert next(x for x in day['sectors'] if x['sector'] == 'Commercial Banks')['symbols'] == 3
    # A non-trading date snaps to the nearest stored date on or before it.
    assert hm.report('2026-11-28', 'day', 'all')['as_of'] == '2026-11-27'
    wk = hm.report('2026-11-27', 'week', 'all')
    aaa = next(m for m in wk['members'] if m['symbol'] == 'AAA')
    assert abs(aaa['pct'] - (110 - 90) * 100 / 90) < 1e-9 and aaa['baseline_date'] == '2026-11-20'
    k = hm.report('2026-11-27', 'day', 'kse100')
    assert k['membership'] == 2 and [m['symbol'] for m in k['members']] == ['AAA', 'BBB']
    s = hm.report('2026-11-27', 'day', 'sector', 'Commercial Banks')
    # The whole sector, not just its selected-list members: EEE is only in
    # the sectorwise reference, yet it belongs in the sector heat map.
    assert [m['symbol'] for m in s['members']] == ['CCC', 'EEE', 'DDD']
    assert s['counts']['no_data'] == 1 and s['counts']['unchanged'] == 2
    assert any(x['sector'] == 'Commercial Banks' for x in s['sectors'])
    # DDD has no bar on the chosen date: no volume, no value, no data.
    ddd = next(m for m in s['members'] if m['symbol'] == 'DDD')
    assert ddd['volume'] is None and ddd['value'] is None and ddd['pct'] is None


def test_heat_map_validation():
    hm = HeatMap(DB_PATH)
    with pytest.raises(ValueError):
        hm.report('2026-11-27', 'fortnight', 'all')
    with pytest.raises(ValueError):
        hm.report('2026-11-27', 'day', 'sector', None)
    with pytest.raises(ValueError):
        hm.report('27-11-2026', 'day', 'all')
