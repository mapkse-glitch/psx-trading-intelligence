from pathlib import Path
from psx_app.services.announcements_db import bundle, _cache

def test_bundle_seed_counts_and_shsml(tmp_path):
    _cache.clear(); b = bundle(tmp_path / "t.db")
    assert b["counts"] == {"announcement_xd": 1398, "fin_results": 2187, "dividends_records": 1417}
    s = [r for r in b["fin_results"] if r["symbol"] == "SHSML" and r["announcement_date"] == "2026-12-30"]
    assert s and s[0]["pat_mn"] == 639.513 and s[0]["eps"] == 30.28
    assert any(r["symbol"] == "SHSML" and r["xd_date"] is None for r in b["announcement_xd"])
    _cache.clear(); assert bundle(tmp_path / "t.db")["counts"] == b["counts"]  # dedupe, no growth
