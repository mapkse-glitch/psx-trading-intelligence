from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p): return (ROOT/p).read_text(encoding='utf-8',errors='ignore')
def test_top10_3d_wiring():
    assert 'content="1.3.187"' in read('psx_app/static/index.html')
    assert "'top30Gainers','Top 10 Gainers & Losers'" in read('psx_app/static/market1321.js')
    js=read('psx_app/static/top30Bars13186.js')
    for s in ('Top 10 Gainers','Top 10 Losers','r.gainers','r.losers','--d:','top10Panel13187'):
        assert s in js
    css=read('psx_app/static/styles.css')
    for s in ('top10Grow13187','prefers-reduced-motion','skewX(-38deg)','skewY(-42deg)','.top10-grid13187'):
        assert s in css
    svc=read('psx_app/services/top30bars13186.py')
    assert '"gainers": gainers' in svc and '"losers": losers' in svc and '[:10]' in svc
