"""v1.3.180 PSX IPO tab in 09 Records."""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ipo_list_years_and_unique():
    from psx_app.services.ipo_data13180 import IPOS_13180
    assert len(IPOS_13180) >= 40
    assert len({x["symbol"] for x in IPOS_13180}) == len(IPOS_13180)
    years = {x["year"] for x in IPOS_13180}
    assert {2021, 2024, 2025, 2026} <= years
    for x in IPOS_13180:
        assert x["symbol"] and x["company"] and 2016 <= x["year"] <= 2026


def test_ipo_report_prices(tmp_path, monkeypatch):
    import psx_app.services.ipos13180 as mod
    db = tmp_path / "t.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE equity_ohlcv(symbol TEXT,trade_date TEXT,"
              "open REAL,high REAL,low REAL,close REAL,volume REAL)")
    c.executemany("INSERT INTO equity_ohlcv VALUES(?,?,?,?,?,?,?)", [
        ("ZAL", "2025-02-28", 20, 25, 19, 24, 100),
        ("ZAL", "2026-12-24", 50, 60, 10, 49.5, 100)])
    c.commit(); c.close()
    monkeypatch.setattr(mod, "IPOS_13180", [
        {"symbol": "ZAL", "company": "Zarea Limited", "year": 2025,
         "listing_date": "2025-02-28", "offer_price": 16.5,
         "board": "Main"},
        {"symbol": "NOPE", "company": "Missing Co", "year": 2025,
         "listing_date": None, "offer_price": None, "board": "GEM"}])
    out = mod.Ipos13180(str(db)).report()
    zal = [r for r in out["rows"] if r["symbol"] == "ZAL"][0]
    assert zal["opening_price"] == 16.5
    assert zal["open_basis"] == "Offer / strike price"
    assert zal["high"] == 60 and zal["low"] == 10
    assert zal["current"] == 49.5 and zal["pct_vs_opening"] == 200.0
    nope = [r for r in out["rows"] if r["symbol"] == "NOPE"][0]
    assert nope["current"] is None and nope["pct_vs_opening"] is None


def test_ipo_wiring_and_version():
    rec = (ROOT / "psx_app/static/records1339.js").read_text()
    assert "'PSX IPOs'" in rec and "renderIpos13180" in rec
    js = (ROOT / "psx_app/static/ipos13180.js").read_text()
    assert "iposSet13180('year'" in js and "skeleton139" in js
    assert "upcomingHeld13143" in js  # held badge live render
    routes = (ROOT / "psx_app/upgrade_routes.py").read_text()
    assert "/records/ipos" in routes
    assert 'version="1.3.180"' in (ROOT / "psx_app/main.py").read_text()
    assert "ipos13180.js?v=1.3.180" in (
        ROOT / "psx_app/static/index.html").read_text()
