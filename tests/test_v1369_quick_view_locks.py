"""Quick View: last upper/lower lock, Pivot, EMA 200, RSI zone (v1.3.69-1.3.72).

The "Continuous Movement" card is now headed "Unusual Movement" and also
shows the last upper/lower lock touch (date, session price, estimated lock
level) from the full available history. The Technical Analysis card
gains the Pivot Point, EMA 200 and the RSI signal label (same bands as the
Stock Screener). Since v1.3.72 the Technical Analysis card presents its
items the Stock Screener way: Close (PKR) first, RSI(14) with the
screener's coloured zone badge and thin gauge bar, EMA 200, Daily Pivot,
then R1-R3 / S1-S3.
"""
from datetime import date, timedelta
from pathlib import Path

from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.quick_view1343 import QuickView, _lock_analysis, _rsi_zone
from psx_app.services.technical_service import ema_series

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'


def _bar(c, sym, d, o, h, l, cl, pr, vol=1000):
    c.execute('INSERT OR IGNORE INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
              (d, sym, o, h, l, cl, pr, (h + l) / 2, vol))


def _seed():
    with get_connection(DB_PATH) as c:
        for sym in ('LOCK', 'STRK', 'BBB', 'EMAFLAT', 'EMARISE'):
            c.execute("INSERT OR IGNORE INTO company_reference(list_name,symbol,company,sector) VALUES ('SEL_COMP_LIST',?,?,'Technology')",
                      (sym, sym + ' Test Ltd'))
        # LOCK / STRK / BBB bars mirror the v1.3.50 fixture exactly.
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
            ('BBB', '2026-11-20', 100, 101, 99, 100, 102),
            ('BBB', '2026-11-27', 95, 96, 94, 95, 100),
        ]:
            _bar(c, *args)
        # 210 flat bars: EMA 200 is exactly the constant close.
        start = date(2025, 3, 3)
        for i in range(210):
            d = (start + timedelta(days=i)).isoformat()
            _bar(c, 'EMAFLAT', d, 100, 101, 99, 100, 100)
        # 210 rising bars: EMA 200 is checked against an independent
        # computation of the same recursive formula.
        for i in range(210):
            d = (start + timedelta(days=i)).isoformat()
            close = 100 + 0.1 * i
            pr = 100 + 0.1 * (i - 1) if i else 100
            _bar(c, 'EMARISE', d, close, close + 1, close - 1, close, pr)
        c.commit()


_seed()


def test_last_locks_both_sides():
    la = QuickView(DB_PATH).report('LOCK')['lock_analysis']
    assert la['scanned'] == 6
    # Most recent touch of each side is the 26th, when both locks were hit.
    assert la['last_upper'] == {'date': '2026-11-26', 'high': 130.0, 'upper_limit': 129.8}
    assert la['last_lower'] == {'date': '2026-11-26', 'low': 106.0, 'lower_limit': 106.2}


def test_last_lock_upper_only():
    la = QuickView(DB_PATH).report('STRK')['lock_analysis']
    assert la['scanned'] == 3
    assert la['last_upper'] == {'date': '2026-11-27', 'high': 66.55, 'upper_limit': 66.55}
    assert la['last_lower'] is None


def test_last_lock_none_touched():
    la = QuickView(DB_PATH).report('BBB')['lock_analysis']
    assert la['scanned'] == 2
    assert la['last_upper'] is None
    assert la['last_lower'] is None


def test_last_lock_searches_full_history():
    def bar(i, high=105.0, low=95.0, close=100.0, pr=100.0):
        return {'trade_date': (date(2026, 1, 5) + timedelta(days=i)).isoformat(),
                'high': high, 'low': low, 'close': close, 'pr_close': pr}
    bars = [bar(0, high=110.0, close=95.0)] + [bar(i) for i in range(1, 35)]
    # The only touch is 35 sessions back, outside the 30-session window —
    # but the last-lock search covers the full available history, so it is
    # found. The window itself is unchanged: scanned stays 30 and the old
    # touch (an upper touch with a negative close) does not leak into the
    # unusual-moves list, which still only covers the window.
    la = _lock_analysis(bars)
    assert la['scanned'] == 30
    assert la['last_upper'] == {'date': bars[0]['trade_date'], 'high': 110.0, 'upper_limit': 110.0}
    assert la['last_lower'] is None
    assert la['unusual'] == []
    # A touch inside the window is the most recent one, not the first.
    bars[10] = bar(10, high=110.0, close=105.0)
    bars[20] = bar(20, high=110.0, close=105.0)
    la = _lock_analysis(bars)
    assert la['last_upper']['date'] == bars[20]['trade_date']
    assert la['last_upper'] == {'date': bars[20]['trade_date'], 'high': 110.0, 'upper_limit': 110.0}


def test_pivot_point_present():
    tech = QuickView(DB_PATH).report('LOCK')['technical']
    # Latest LOCK bar: high 125, low 119, close 124.
    assert abs(tech['pivots']['P'] - (125 + 119 + 124) / 3) < 1e-9
    assert abs(tech['pivots']['R1'] - (2 * tech['pivots']['P'] - 119)) < 1e-9


def test_ema200_flat_and_rising():
    flat = QuickView(DB_PATH).report('EMAFLAT')['technical']
    assert abs(flat['ema200'] - 100.0) < 1e-9
    # Flat closes: Wilder RSI is exactly 50, hence NEUTRAL.
    assert flat['rsi'] == 50.0 and flat['rsi_zone'] == 'NEUTRAL'
    rise = QuickView(DB_PATH).report('EMARISE')['technical']
    closes = [100 + 0.1 * i for i in range(210)]
    expected = ema_series(closes, 200)[-1]
    assert abs(rise['ema200'] - expected) < 1e-9
    assert 100.0 < rise['ema200'] < closes[-1]  # lags behind the latest close
    # All gains, no losses: RSI is 100, hence OVERBOUGHT.
    assert rise['rsi'] == 100.0 and rise['rsi_zone'] == 'OVERBOUGHT'


def test_ema200_unavailable_when_short():
    tech = QuickView(DB_PATH).report('LOCK')['technical']
    assert tech['ema200'] is None
    assert tech['rsi'] is None and tech['rsi_zone'] is None


def test_rsi_zone_boundaries():
    assert _rsi_zone(None) is None
    assert _rsi_zone(30) == 'OVERSOLD'
    assert _rsi_zone(30.01) == 'WEAK'
    assert _rsi_zone(44.99) == 'WEAK'
    assert _rsi_zone(45) == 'NEUTRAL'
    assert _rsi_zone(54.99) == 'NEUTRAL'
    assert _rsi_zone(55) == 'STRONG'
    assert _rsi_zone(69.99) == 'STRONG'
    assert _rsi_zone(70) == 'OVERBOUGHT'
    assert _rsi_zone(100) == 'OVERBOUGHT'


def test_frontend_heading_and_lines():
    src = (STATIC / 'quickView1343.js').read_text()
    assert '<h3>Unusual Movement</h3>' in src
    assert 'Continuous Movement' not in src
    assert 'Last upper lock' in src and 'Last lower lock' in src
    assert '<p class="pos"><b>${name}</b> — Last upper lock' in src
    assert '<p class="neg"><b>${name}</b> — Last lower lock' in src
    assert 'No upper lock touched in the available history.' in src
    assert 'No lower lock touched in the available history.' in src
    assert 'No upper lock touched in the last' not in src
    assert 'No lower lock touched in the last' not in src
    assert "metric1321('EMA 200'" in src
    assert "metric1321('Pivot'" not in src
    assert "metric1321('Daily Pivot'" in src
    assert 'quickRsi1343' in src
    # Technical Analysis presentation: RSI(14) with the screener's zone
    # badge + gauge bar, then EMA 200, R1-R3, Daily Pivot, S1-S3 — in
    # that order. Close (PKR) was removed in v1.3.95 (Muhammad).
    assert "metric1321('Close (PKR)'" not in src
    assert 'quickRsiCell1343' in src and 'quickRsiBadge1343' in src
    assert "z==='STRONG'?'badge-green'" in src
    assert "(z==='OVERSOLD'||z==='OVERBOUGHT')?'badge-red'" in src
    assert "z==='WEAK'?'badge-amber'" in src
    # RSI Nature column (v1.3.95): the zone sits in its own column beside
    # the RSI value under the heading "Nature", with the screener's
    # conditional formatting — the badge is NOT on the value line.
    # v1.3.104: "Nature" is the heading above the zone, not "Nature:".
    assert '<div class="quick-rsi-nature1396"><span>Nature</span><strong>${quickRsiBadge1343(z)' in src
    assert '<span>Nature:</span>' not in src
    assert 'RSI Zone:' not in src
    assert '<strong>${quickRsi1343(t)}</strong>' in src
    assert '<strong>${quickRsi1343(t)}${quickRsiBadge1343(z)}</strong>' not in src
    assert 'width:56px;height:6px;background:var(--bg-card-alt)' in src
    assert "title=\"RSI(14) " in src
    order = ['quickRsiCell1343(r.technical)', "metric1321('EMA 200'",
             "['R1','R2','R3']", "metric1321('Daily Pivot'",
             "['S1','S2','S3']"]
    assert [src.index(x) for x in order] == sorted(src.index(x) for x in order)


def test_version_and_pins():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.107"') == 6
    assert '"1.3.88"' not in main
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.107' in html
    assert 'Trading workspace · v1.3.107' in html
    assert '<script src="/quickView1343.js?v=1.3.105"></script>' in html
    assert '<script src="/app.js?v=1.3.106"></script>' in html
