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

def test_sync_baked_batches_inserts_no_per_row_execute(tmp_path, monkeypatch):
    # Run #21 regression: insert_rows executed once per baked row
    # (~5,002 round trips to Aiven), sync ran 9m56, workflow cancelled
    # at 10-minute timeout, counts never printed. Sync must fetch
    # existing dedupe keys once per table and executemany only new
    # rows: 5 fin + 5 axd + 1 dividend new, rerun adds 0.
    import sqlite3
    import psx_app.services.announcements_db as adb
    db = tmp_path / "t.db"; adb._cache.clear()
    assert adb.bundle(db)["counts"] == {
        "announcement_xd": 1398, "fin_results": 2187,
        "dividends_records": 1417}
    real_baked = adb._baked
    syms = ["DWSM", "SASML", "ALNRS", "SANSM", "TCORP"]
    def fake_baked(fname, var):
        rows = real_baked(fname, var)
        if fname.startswith("finResults"):
            return [{"symbol": s, "period_type": "Annual",
                     "period_ended": "2026-09-30", "basis": None,
                     "announcement_date": "2026-12-31"} for s in syms] + rows
        if fname.startswith("announcementXd"):
            return [{"symbol": s, "period": "Annual",
                     "year_ended": "2026-09-30",
                     "announcement_date": "2026-12-31",
                     "xd_date": None} for s in syms] + rows
        return [{"symbol": "ALNRS", "announcement_date": "2026-12-31",
                 "dps": 3.0}] + rows
    monkeypatch.setattr(adb, "_baked", fake_baked)
    calls = {"execute": 0, "executemany": 0, "many_rows": 0}
    real_connect = sqlite3.connect
    class CountingConn:
        def __init__(self, raw): self._raw = raw
        def execute(self, *a):
            calls["execute"] += 1; return self._raw.execute(*a)
        def executemany(self, sql, seq):
            seq = list(seq); calls["executemany"] += 1
            calls["many_rows"] += len(seq)
            return self._raw.executemany(sql, seq)
        def __getattr__(self, name): return getattr(self._raw, name)
        def __enter__(self): return self
        def __exit__(self, *a): return self._raw.__exit__(*a)
    monkeypatch.setattr(adb, "get_connection",
                        lambda p: CountingConn(real_connect(p)))
    r = adb.sync_baked(db)
    assert r["added"] == {"announcement_xd": 5, "fin_results": 5,
                          "dividends_records": 1}
    assert r["counts"] == {"announcement_xd": 1403, "fin_results": 2192,
                           "dividends_records": 1418}
    # 3 tables: 1 key-fetch + 1 count execute each (+3 CREATE), 1
    # executemany each carrying only the 11 new rows total.
    assert calls["executemany"] == 3 and calls["many_rows"] == 11
    assert calls["execute"] <= 12, calls
    r2 = adb.sync_baked(db)  # rerun: nothing new, no insert at all
    assert sum(r2["added"].values()) == 0 and r2["counts"] == r["counts"]
    assert calls["executemany"] == 3 and calls["many_rows"] == 11
