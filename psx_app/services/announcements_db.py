"""Announcements in database (v1.3.198), baked JS files fallback snapshot.
Tables store payload JSON + dedupe_key unique. Inserts only, transaction,
ON CONFLICT DO NOTHING via INSERT OR IGNORE translation. Seed from baked
files when table empty. Dashboard reads DB; any failure -> caller fallback.
Daily write path (GitHub self-check / evening cross-check) inserts rows
directly using DATABASE_URL secret from environment only."""
import hashlib, json
from pathlib import Path
from psx_app.config import APP_ROOT, DB_PATH
from psx_app.database.schema import get_connection

TABLES = {
 "announcement_xd": ("announcementXdData13161.js", "ANNOUNCEMENT_XD_13161",
   lambda r: f"{r.get('symbol')}|{r.get('period')}|{r.get('year_ended')}"),
 "fin_results": ("finResultsData1339.js", "FINRESULTS_1339",
   lambda r: f"{r.get('symbol')}|{r.get('period_type')}|{r.get('period_ended')}|{r.get('basis')}"),
 "dividends_records": ("dividendsData1339.js", "DIVIDENDS_1339",
   lambda r: f"{r.get('symbol')}|{r.get('announcement_date')}|{r.get('dps')}"),
}
_cache = {}

def _baked(fname, var):
    t = (Path(APP_ROOT) / "static" / fname).read_text(encoding="utf-8")
    i = t.index(var); j = t.index("[", i)
    return json.JSONDecoder().raw_decode(t[j:])[0]

def _ensure(conn):
    for table in TABLES:
        conn.execute(f"CREATE TABLE IF NOT EXISTS {table} (dedupe_key TEXT PRIMARY KEY, sort_key TEXT, payload_json TEXT NOT NULL)")

def insert_rows(conn, table, rows):
    """Insert only rows whose dedupe_key is not already stored.
    Existing keys fetched in ONE query, new rows written with ONE
    executemany (multi-row VALUES on Postgres), ON CONFLICT DO NOTHING
    via INSERT OR IGNORE translation stays as race guard. Run #21
    (31 Dec): one execute per row x ~5,002 baked rows over Aiven ran
    9m56 and hit the 10-minute workflow timeout, counts never printed.
    Returns rows actually new (batch-internal duplicates count once)."""
    keyfn = TABLES[table][2]; prepared = {}
    for r in rows:
        key = keyfn(r)+"|"+hashlib.sha256(
            json.dumps(r, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()[:16]
        prepared.setdefault(key, (key,
            str(r.get("announcement_date") or r.get("ex_date") or ""),
            json.dumps(r, ensure_ascii=False)))
    if not prepared:
        return 0
    existing = {row[0] for row in conn.execute(
        f"SELECT dedupe_key FROM {table}").fetchall()}
    new = [v for k, v in prepared.items() if k not in existing]
    if new:
        conn.executemany(
            f"INSERT OR IGNORE INTO {table} "
            "(dedupe_key, sort_key, payload_json) VALUES (?,?,?)", new)
    return len(new)

def sync_baked(db_path=None):
    """Insert every baked row not already in DB (dedupe_key unique).
    Write path for GitHub self-check: fetch appends new rows to baked JS
    in the runner, this inserts them. bundle() alone only seeds an empty
    table, so it must never be the sync entry point (run #20, 31 Dec:
    fetch TOTAL_ADDED 11, sync success, counts unchanged)."""
    added, counts = {}, {}
    with get_connection(db_path or DB_PATH) as conn:
        _ensure(conn)
        for table, (fname, var, _) in TABLES.items():
            added[table] = insert_rows(conn, table, _baked(fname, var))
            counts[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        try: conn.commit()
        except Exception: pass
    _cache.clear()
    return {"added": added, "counts": counts}

def bundle(db_path=None):
    if "data" in _cache: return _cache["data"]
    out = {"source": "database", "counts": {}}
    with get_connection(db_path or DB_PATH) as conn:
        _ensure(conn)
        for table, (fname, var, _) in TABLES.items():
            n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            if not n:
                insert_rows(conn, table, _baked(fname, var))
                try: conn.commit()
                except Exception: pass
            rows = [json.loads(r[0]) for r in conn.execute(
                f"SELECT payload_json FROM {table} ORDER BY sort_key DESC").fetchall()]
            # newest first; stable within date by insertion order reversed in seed
            out[table] = rows; out["counts"][table] = len(rows)
    _cache["data"] = out
    return out

# --- Announcement check freshness stamp (v1.3.202) ---
# Checker workflow writes ONE row on success (and on failure when it can).
# Dashboard only reads it (short in-process cache); no GitHub API polling,
# no credentials, no public trigger. Manual re-run is a plain link to the
# GitHub Actions workflow page, run from Muhammad's signed-in session.
from datetime import datetime, timedelta, timezone
PKT = timezone(timedelta(hours=5))
CHECK_WORKFLOW_URL = ("https://github.com/mapkse-glitch/psx-trading-intelligence"
                      "/actions/workflows/daily-announcement-check.yml")
# Scheduled Mon-Fri 17:15 + 18:35 PKT. GitHub schedule can fire ~6h late,
# so an expected run is only "stale" after a 7h grace past 17:15 PKT
# (00:15 PKT next day); between slot and grace end it is "awaiting".
CHECK_SLOT_PKT = (17, 15)
CHECK_GRACE_HOURS = 7
_status_cache = {"at": 0.0, "data": None}

def _ensure_status(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS announcement_check_status "
                 "(id INTEGER PRIMARY KEY, last_success_utc TEXT, "
                 "added_total INTEGER, counts_json TEXT, last_failure_utc TEXT)")

def _write_status(success, added_total=None, counts=None, now=None):
    now = now or datetime.now(timezone.utc)
    stamp = now.astimezone(timezone.utc).isoformat()
    with get_connection(DB_PATH) as conn:
        _ensure_status(conn)
        row = conn.execute("SELECT last_success_utc, added_total, counts_json,"
                           " last_failure_utc FROM announcement_check_status"
                           " WHERE id=1").fetchone()
        cur = list(row) if row else [None, None, None, None]
        if success:
            cur[0] = stamp; cur[1] = int(added_total or 0)
            cur[2] = json.dumps(counts or {})
        else:
            cur[3] = stamp
        if row:
            conn.execute("UPDATE announcement_check_status SET last_success_utc=?,"
                         " added_total=?, counts_json=?, last_failure_utc=?"
                         " WHERE id=1", cur)
        else:
            conn.execute("INSERT INTO announcement_check_status"
                         " (id, last_success_utc, added_total, counts_json,"
                         " last_failure_utc) VALUES (1,?,?,?,?)", cur)
        try: conn.commit()
        except Exception: pass
    _status_cache["data"] = None
    return stamp

def record_check_success(added, counts, now=None):
    total = sum((added or {}).values()) if isinstance(added, dict) else int(added or 0)
    return _write_status(True, total, counts, now)

def record_check_failure(now=None):
    return _write_status(False, now=now)

def _expected_slot(now_pkt):
    """Most recent Mon-Fri 17:15 PKT slot at or before now_pkt."""
    day = now_pkt.date()
    while True:
        slot = datetime(day.year, day.month, day.day,
                        CHECK_SLOT_PKT[0], CHECK_SLOT_PKT[1], tzinfo=PKT)
        if day.weekday() < 5 and slot <= now_pkt:
            return slot
        day -= timedelta(days=1)

def check_state(last_success, last_failure, now=None):
    """Pure stale logic. Datetimes aware or None. Returns state string:
    fresh | awaiting | failed | stale | unknown."""
    now = now or datetime.now(timezone.utc)
    if last_success is None and last_failure is None:
        return "unknown"
    expected = _expected_slot(now.astimezone(PKT))
    if last_success is not None and last_success >= expected:
        return "fresh"
    grace_end = expected + timedelta(hours=CHECK_GRACE_HOURS)
    if last_failure is not None and last_failure >= expected \
            and (last_success is None or last_failure > last_success):
        return "failed" if now < grace_end else "stale"
    if last_success is None:
        return "unknown"
    return "awaiting" if now < grace_end else "stale"

def _parse_stamp(value):
    if not value: return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None

def check_status(now=None):
    """Cached (5 min) read for dashboard. Unknown -> N/A, never invented.
    Never claims 11/15 Dec 2026 sheets checked: stamp is run time only."""
    import time as _time
    now = now or datetime.now(timezone.utc)
    if _status_cache["data"] is not None and _time.time() - _status_cache["at"] < 300:
        cached = dict(_status_cache["data"])
        cached["state"] = check_state(_parse_stamp(cached.get("last_success_utc")),
                                       _parse_stamp(cached.get("last_failure_utc")), now)
        return cached
    out = {"state": "unknown", "last_success_utc": None,
           "last_success_pkt": None, "added_total": None, "counts": {},
           "last_failure_utc": None, "workflow_url": CHECK_WORKFLOW_URL,
           "schedule": "Mon-Fri 17:15 + 18:35 PKT, stale after 7h grace"}
    try:
        with get_connection(DB_PATH) as conn:
            _ensure_status(conn)
            row = conn.execute("SELECT last_success_utc, added_total, counts_json,"
                               " last_failure_utc FROM announcement_check_status"
                               " WHERE id=1").fetchone()
        if row:
            out["last_success_utc"] = row[0]; out["added_total"] = row[1]
            out["last_failure_utc"] = row[3]
            try: out["counts"] = json.loads(row[2] or "{}")
            except Exception: out["counts"] = {}
            success = _parse_stamp(row[0])
            if success:
                out["last_success_pkt"] = success.astimezone(PKT).strftime(
                    "%d %b %Y, %I:%M %p PKT")
    except Exception:
        pass
    out["state"] = check_state(_parse_stamp(out["last_success_utc"]),
                               _parse_stamp(out["last_failure_utc"]), now)
    _status_cache.update(at=_time.time(), data=dict(out))
    return out
