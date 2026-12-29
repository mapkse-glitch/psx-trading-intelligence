"""v1.3.194: NGLEL added to PSX IPOs (Muhammad, 29 Dec 2026).
NGLEL listed Main Board 29 Oct 2026 via LSE SPAC-I merger
(PSX/N-1324, opening Rs 21.06 scheme price, swap 1.50) — merger
route was why it was excluded from the 52. Now 53 rows; SPAC1 IPO
row stays (separate May 2026 offering)."""
from psx_app.services.ipo_data13180 import IPOS_13180, IPO_COVERAGE_NOTE

def test_nglel_present_verified():
    rows = [x for x in IPOS_13180 if x["symbol"] == "NGLEL"]
    assert len(rows) == 1
    r = rows[0]
    assert r["company"] == "Ningbo Green Light Energy Limited"
    assert r["listing_date"] == "2026-10-29" and r["year"] == 2026
    assert r["offer_price"] == 21.06 and r["board"] == "Main Board"
    assert "SPAC merger" in r["open_basis"] and "PSX/N-1324" in r["open_basis"]

def test_count_53_no_duplicates():
    syms = [x["symbol"] for x in IPOS_13180]
    assert len(syms) == 53 and len(set(syms)) == 53
    assert "SPAC1" in syms  # original SPAC IPO row kept
    assert sum(1 for x in IPOS_13180 if x["year"] == 2026) == 15
    assert "53 IPOs" in IPO_COVERAGE_NOTE and "46 Main, 7 GEM" in IPO_COVERAGE_NOTE

def test_open_basis_override_and_cache_bump():
    src = open("psx_app/services/ipos13180.py").read()
    assert 'ipo.get("open_basis")' in src
    cache = open("psx_app/services/result_cache.py").read()
    assert "'psx_app.services.ipos13180.Ipos13180.report': '1.3.194'" in cache

def test_version():
    assert "1.3.194" in open("psx_app/main.py").read()
    assert "v1.3.194" in open("psx_app/static/index.html").read()
