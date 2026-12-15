"""v1.3.95 Quick View layout + Technical Analysis (Muhammad, 9 Dec 2026).

- Technical Analysis, Unusual Movement and Volume Change are always
  fixed below the Ready/Futures cards, whatever the symbol-card count
  (1, 2, 3 or 4); the symbol cards share the row equally by count.
- Technical Analysis: Close (PKR) removed; RSI kept with its zone in a
  separate "Nature" column; EMA 200 kept; order R1, R2, R3, Daily
  Pivot, S1, S2, S3; R levels green (pos), S levels red (neg).
- Ready/Futures cards a little more concise: tighter padding/row
  spacing, font sizes unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app' / 'static'


def test_side_cards_always_below_symbol_cards():
    css = (STATIC / 'styles.css').read_text()
    block = css[css.index('/* v1.3.95: Quick View — Technical Analysis'):]
    # Later rounds append their own blocks; the font-size rule is about
    # the v1.3.95 block only.
    block = block.split('/* v1.3.99:', 1)[0]
    # 1 symbol card: full-width row, side cards below spanning the row.
    assert '.quick-cards1343{grid-template-columns:minmax(0,1fr);gap:16px}' in block
    assert '.quick-cards1343 .quick-side1347{grid-column:1/-1}' in block
    # 2 / 3 / 4 / many symbol cards share the row equally.
    assert '.quick-cards1343.quick-has-futures1387{grid-template-columns:repeat(2,minmax(250px,1fr));gap:16px}' in block
    assert '.quick-cards-count1390-3{grid-template-columns:repeat(3,minmax(250px,1fr))}' in block
    assert '.quick-cards-count1390-4{grid-template-columns:repeat(4,minmax(0,1fr))}' in block
    assert '.quick-cards-count1390-many{grid-template-columns:repeat(3,minmax(250px,1fr))}' in block
    # Narrow widths still collapse; side cards stay below throughout.
    assert '@media(max-width:650px){.quick-cards1343.quick-has-futures1387{grid-template-columns:minmax(0,1fr)}}' in block
    # The override block must come after the v1.3.90 count rules it
    # supersedes, or the cascade would keep the old beside-layout.
    assert css.index('/* v1.3.95: Quick View') > css.index('.quick-cards-count1390-many .quick-side1347{grid-column:1/-1}')


def test_technical_card_contents_and_order():
    src = (STATIC / 'quickView1343.js').read_text()
    assert "metric1321('Close (PKR)'" not in src
    assert "metric1321('EMA 200'" in src
    # R levels green, S levels red, Daily Pivot between them.
    assert "['R1','R2','R3'].map(k=>metric1321(k,quickVal1343(r.technical?.pivots?.[k]),'pos'))" in src
    assert "['S1','S2','S3'].map(k=>metric1321(k,quickVal1343(r.technical?.pivots?.[k]),'neg'))" in src
    order = ['quickRsiCell1343(r.technical)', "metric1321('EMA 200'",
             "['R1','R2','R3']", "metric1321('Daily Pivot'",
             "['S1','S2','S3']"]
    assert [src.index(x) for x in order] == sorted(src.index(x) for x in order)


def test_rsi_nature_column():
    src = (STATIC / 'quickView1343.js').read_text()
    css = (STATIC / 'styles.css').read_text()
    assert 'quick-rsi1395' in src and '.quick-rsi1395{' in css
    # v1.3.104: "Nature" is the heading above the zone; the zone sits
    # beneath it — no "Nature:" on one line any more.
    assert '<div class="quick-rsi-nature1396"><span>Nature</span><strong>${quickRsiBadge1343(z)' in src
    assert '<span>Nature:</span>' not in src
    assert 'RSI Zone:' not in src
    assert '.quick-rsi1395 .quick-rsi-nature1396{flex-direction:column' in css
    assert 'white-space:nowrap' in css[css.index('.quick-rsi-nature1396'):]
    assert '.quick-rsi1395{grid-column:span 2}' in css
    # Zone badge colours unchanged (dashboard green/red/amber).
    assert "z==='STRONG'?'badge-green'" in src
    assert "(z==='OVERSOLD'||z==='OVERBOUGHT')?'badge-red'" in src


def test_symbol_cards_more_concise_fonts_unchanged():
    css = (STATIC / 'styles.css').read_text()
    block = css[css.index('/* v1.3.95: Quick View symbol cards'):]
    block = block.split('/* v1.3.99:', 1)[0]
    assert '.quick-cards1343 .small-symbol-card1321{padding:14px 16px}' in block
    assert '.quick-cards1343 .small-symbol-card1321>header{padding-bottom:6px}' in block
    assert '.quick-cards1343 .small-symbol-card1321 .small-metric-row1321{padding:6px 0}' in block
    # No font-size reduction in the compaction block.
    assert 'font-size' not in block


def test_version_and_pins():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.125"') == 6
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.125' in html
    assert 'Trading workspace · v1.3.125' in html
    assert '<script src="/quickView1343.js?v=1.3.105"></script>' in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.125" />' in html
    # Unchanged files keep their pins.
    assert '<script src="/app.js?v=1.3.109"></script>' in html
    assert '<script src="/brokerStatement1382.js?v=1.3.119"></script>' in html


def test_futures_cards_only_when_traded_latest_date():
    src = (ROOT / 'psx_app' / 'services' / 'quick_view1343.py').read_text()
    assert "if latest['trade_date'] != market_date:" in src
    assert "float(latest['volume']) <= 0" in src
    cache = (ROOT / 'psx_app' / 'services' / 'result_cache.py').read_text()
    assert "'psx_app.services.quick_view1343.QuickView.report': '1.3.116'" in cache


def test_rsi_nature_heading_above_zone():
    src = (STATIC / 'quickView1343.js').read_text()
    assert '<span>Nature</span><strong>' in src
    assert '<span>Nature:</span>' not in src
    css = (STATIC / 'styles.css').read_text()
    assert '.quick-rsi1395 .quick-rsi-nature1396{flex-direction:column' in css
