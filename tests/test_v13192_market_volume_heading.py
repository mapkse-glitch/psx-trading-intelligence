"""v1.3.192 Market Volume dynamic heading both charts (Muhammad 29 Dec 2026)."""
import pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def read(p): return (ROOT/p).read_text()
def test_heading_both_charts():
    js=read("psx_app/static/upgrade139.js")
    h="Top ${r.top_n} ${plural1339(r.top_n,'stock')} hold ${r.top_pct.toFixed(2)}% of volume across ${fmtInt(r.traded_stocks)} traded ${plural1339(r.traded_stocks,'stock')}"
    assert js.count(h)==2  # donut + bar
    assert "account for" not in js.split("volume-charts139")[1].split("volume-table")[0]
def test_backend_traded_stocks_and_cache():
    assert "'traded_stocks': len(rows)" in read("psx_app/services/market_explorer.py")
    assert "MarketExplorer.volume': '1.3.192'" in read("psx_app/services/result_cache.py")
def test_version():
    assert 'version="1.3.192"' in read("psx_app/main.py")
    assert 'content="1.3.192"' in read("psx_app/static/index.html")
    assert "upgrade139.js?v=1.3.192" in read("psx_app/static/index.html")
