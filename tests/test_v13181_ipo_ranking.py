"""v1.3.181 IPO ranking table below cards, best to worst."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_ranking_table_wiring():
    js = (ROOT / "psx_app/static/ipos13180.js").read_text()
    assert "iposRankingTable13181(data)" in js
    assert "All IPOs Ranked" in js and "pct_vs_opening" in js
    assert "bv-av" in js  # descending: best rank 1
    assert "if(av==null)return 1" in js  # missing N/A last
    for col in ["Listing date", "Opening", "High", "Low", "Current", "% vs Opening"]:
        assert col in js
    # same payload, no extra fetch for table
    assert js.count("panelGet1322('/api/v139/records/ipos')") == 1

def test_ranking_phone_squeeze_and_version():
    css = (ROOT / "psx_app/static/styles.css").read_text()
    assert ".ipo-rank13181" in css and "max-width:650px" in css
    assert 'version="1.3.181"' in (ROOT / "psx_app/main.py").read_text()
