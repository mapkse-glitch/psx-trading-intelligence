"""v1.3.177 speed round 2: indexes, portable DB connect, lazy Records data."""
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_partial_indexes_in_schema_and_postgres_sql():
    from psx_app.database.schema import DDL_STATEMENTS
    from psx_app.database.postgres import schema_sql

    for name in ("idx_eq_vol_date", "idx_eq_sym_close_date", "idx_company_ref_sector"):
        assert name in DDL_STATEMENTS
        assert any(name in s for s in schema_sql())


def test_partial_index_serves_traded_sessions_sqlite():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE equity_ohlcv (trade_date TEXT, symbol TEXT, volume INTEGER, close REAL)"
    )
    conn.execute(
        "CREATE INDEX idx_eq_vol_date ON equity_ohlcv(trade_date DESC) WHERE volume>0"
    )
    conn.executemany(
        "INSERT INTO equity_ohlcv VALUES (?,?,?,?)",
        [("2026-12-24", "AAA", 10, 5), ("2026-12-24", "BBB", 0, 5),
         ("2026-12-23", "AAA", 3, 4)],
    )
    rows = [r[0] for r in conn.execute(
        "SELECT DISTINCT trade_date FROM equity_ohlcv WHERE volume>0 "
        "ORDER BY trade_date DESC LIMIT 3")]
    assert rows == ["2026-12-24", "2026-12-23"]
    plan = " ".join(str(r) for r in conn.execute(
        "EXPLAIN QUERY PLAN SELECT DISTINCT trade_date FROM equity_ohlcv "
        "WHERE volume>0 ORDER BY trade_date DESC LIMIT 3"))
    assert "idx_eq_vol_date" in plan


def test_postgres_connect_retry_and_pool_wiring():
    src = (ROOT / "psx_app/database/postgres.py").read_text()
    assert "PSX_PG_SLOTS" in src and "PSX_PG_POOL" in src
    assert "for attempt in range(3)" in src
    assert "statement_timeout=0" in src  # one-time index builds
    assert "SCHEMA_VERSION = '1.3.177'" in src
    # No host-specific branches, no keepalive polling.
    for host in ("railway", "vercel", "keepalive"):
        assert host not in src.lower()


def test_sectorcards_one_session_query():
    src = (ROOT / "psx_app/services/sectorcards13109.py").read_text()
    assert "MAX(trade_date) FROM equity_ohlcv WHERE volume>0" not in src
    assert "as_of = sessions[0]" in src


def test_big_records_data_lazy_loaded():
    index = (ROOT / "psx_app/static/index.html").read_text()
    for data in ("dividendsData1339.js", "finResultsData1339.js",
                 "announcementXdData13161.js"):
        assert f'<script src="/{data}' not in index
    records = (ROOT / "psx_app/static/records1339.js").read_text()
    assert "recordsLoadData13177" in records
    assert "await recordsLoadData13177(s.tab)" in records
    for tab in ("financials", "upcoming", "finresults", "announcementxd"):
        assert tab in records.split("recordsDataFiles13177")[1].split("};")[0]


def test_version_13177():
    assert 'version="1.3.180"' in (ROOT / "psx_app/main.py").read_text()
    assert "1.3.180" in (ROOT / "psx_app/static/index.html").read_text()
