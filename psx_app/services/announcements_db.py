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
