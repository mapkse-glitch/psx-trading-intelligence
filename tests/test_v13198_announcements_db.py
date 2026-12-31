from pathlib import Path
from psx_app.services.announcements_db import bundle, _cache

def test_bundle_seed_counts_and_shsml(tmp_path):
    _cache.clear(); b = bundle(tmp_path / "t.db")
    assert b["counts"] == {"announcement_xd": 1398, "fin_results": 2187, "dividends_records": 1417}
    s = [r for r in b["fin_results"] if r["symbol"] == "SHSML" and r["announcement_date"] == "2026-12-30"]
    assert s and s[0]["pat_mn"] == 639.513 and s[0]["eps"] == 30.28
    assert any(r["symbol"] == "SHSML" and r["xd_date"] is None for r in b["announcement_xd"])
    _cache.clear(); assert bundle(tmp_path / "t.db")["counts"] == b["counts"]  # dedupe, no growth

def test_sync_baked_inserts_new_rows_into_populated_db(tmp_path, monkeypatch):
    # Run #20 regression: DB already seeded, fetch appended 31 Dec rows to
    # baked JS in runner, sync via bundle() inserted nothing (seed-if-empty).
    import psx_app.services.announcements_db as adb
    db = tmp_path / "t.db"; adb._cache.clear()
    assert adb.bundle(db)["counts"]["fin_results"] == 2187
    real_baked = adb._baked
    new_fin = {"symbol": "DWSM", "company": "Dewan Sugar Mills Limited",
               "period_type": "Annual", "period_ended": "2026-09-30",
               "basis": None, "pbt_mn": -980.774, "pat_mn": -890.736,
               "eps": -9.73, "announcement_date": "2026-12-31"}
    new_axd = {"symbol": "DWSM", "company": "Dewan Sugar Mills Limited",
               "period": "Annual", "year_ended": "2026-09-30",
               "announcement_date": "2026-12-31", "xd_date": None,
               "cash_pct": None}
    def fake_baked(fname, var):
        rows = real_baked(fname, var)
        if fname.startswith("finResults"): return [new_fin] + rows
        if fname.startswith("announcementXd"): return [new_axd] + rows
        return rows
    monkeypatch.setattr(adb, "_baked", fake_baked)
    r = adb.sync_baked(db)
    assert r["added"] == {"announcement_xd": 1, "fin_results": 1,
                          "dividends_records": 0}
    assert r["counts"] == {"announcement_xd": 1399, "fin_results": 2188,
                           "dividends_records": 1417}
    r2 = adb.sync_baked(db)  # rerun dedupes, no growth
    assert sum(r2["added"].values()) == 0 and r2["counts"] == r["counts"]
    adb._cache.clear(); b = adb.bundle(db)
    assert any(x["symbol"] == "DWSM" for x in b["fin_results"])
    assert any(x["symbol"] == "DWSM" for x in b["announcement_xd"])
