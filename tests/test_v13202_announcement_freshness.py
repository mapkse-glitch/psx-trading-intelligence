"""v1.3.202 announcement check freshness stamp + pool default fix."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PKT = timezone(timedelta(hours=5))
from psx_app.services.announcements_db import check_state, CHECK_WORKFLOW_URL

def pkt(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=PKT)

# Fri 1 Jan 2027 17:15 slot; grace to Sat 00:15 PKT
def test_unknown_when_no_stamp():
    assert check_state(None, None, pkt(2027, 1, 1, 12)) == "unknown"

def test_fresh_after_slot_success():
    assert check_state(pkt(2027, 1, 1, 17, 20), None, pkt(2027, 1, 1, 19)) == "fresh"
    # weekend: Friday success still fresh Saturday
    assert check_state(pkt(2027, 1, 1, 23, 40), None, pkt(2027, 1, 2, 12)) == "fresh"

def test_awaiting_inside_grace_then_stale():
    thu = pkt(2026, 12, 31, 23, 0)  # Thursday success, Friday run missing
    assert check_state(thu, None, pkt(2027, 1, 1, 20)) == "awaiting"   # late firing allowed
    assert check_state(thu, None, pkt(2027, 1, 2, 1)) == "stale"       # past 7h grace
    assert check_state(thu, None, pkt(2027, 1, 4, 9)) == "stale"       # Monday morning

def test_failed_then_stale():
    thu = pkt(2026, 12, 31, 23, 0)
    fail = pkt(2027, 1, 1, 17, 30)
    assert check_state(thu, fail, pkt(2027, 1, 1, 19)) == "failed"
    assert check_state(thu, fail, pkt(2027, 1, 2, 9)) == "stale"
    # later success clears failure
    assert check_state(pkt(2027, 1, 1, 18, 40), fail, pkt(2027, 1, 1, 19)) == "fresh"

def test_status_roundtrip_sqlite(tmp_path, monkeypatch):
    import psx_app.services.announcements_db as adb
    monkeypatch.setattr(adb, "DB_PATH", tmp_path / "t.db")
    adb._status_cache.update(at=0.0, data=None)
    out = adb.check_status(now=pkt(2027, 1, 1, 12))
    assert out["state"] == "unknown" and out["last_success_pkt"] is None
    adb.record_check_success({"announcement_xd": 0, "fin_results": 0,
                              "dividends_records": 0},
                             {"announcement_xd": 1403},
                             now=pkt(2027, 1, 1, 17, 20))
    adb._status_cache.update(at=0.0, data=None)
    out = adb.check_status(now=pkt(2027, 1, 1, 19))
    assert out["state"] == "fresh" and out["added_total"] == 0  # nothing-new distinct
    assert out["last_success_pkt"] == "01 Jan 2027, 05:20 PM PKT"
    assert out["workflow_url"] == CHECK_WORKFLOW_URL
    assert "daily-announcement-check.yml" in out["workflow_url"]

def test_ui_and_route_and_no_11_15_claim():
    js = (ROOT / "psx_app/static/records1339.js").read_text()
    assert "announcement-check-status" in js and "Re-run check" in js
    assert "STALE" in js and "FAILED" in js and "N/A" in js
    assert "#03D815" in js and "#F63131" in js
    assert "11 Dec" not in js and "15 Dec" not in js
    routes = (ROOT / "psx_app/upgrade_routes.py").read_text()
    assert "/records/announcement-check-status" in routes
    sync = (ROOT / "tools/sync_announcements_db.py").read_text()
    assert "record_check_success" in sync

def test_pool_defaults_serverless_safe():
    src = (ROOT / "psx_app/database/postgres.py").read_text()
    assert "_env_int('PSX_PG_POOL', 0, 0, 8)" in src
    assert "_env_int('PSX_PG_SLOTS', 2, 1, 16)" in src

def test_version():
    main = (ROOT / "psx_app/main.py").read_text()
    html = (ROOT / "psx_app/static/index.html").read_text()
    assert '"1.3.202"' in main and '"1.3.201"' not in main
    assert 'content="1.3.202"' in html and "v1.3.202" in html
