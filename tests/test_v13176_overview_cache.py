"""v1.3.176: overview/broker payloads persisted in Postgres result cache.

First Overview after Railway sleep/wake measured ~113s (25 Dec 2026)
because _API_CACHE is memory-only. _compute_overview /
_compute_broker_statements now use persisted_result (revision+day keyed):
second call serves saved payload, revision change (any data commit)
forces recompute.
"""
import pathlib

import psx_app.database.schema as schema
import psx_app.database.turso as turso
from psx_app.services.result_cache import CACHE_VERSION_OVERRIDES, persisted_result

ROOT = pathlib.Path(__file__).resolve().parents[1]


class _Cursor:
    def __init__(self, row):
        self._row = row

    def fetchone(self):
        return self._row


class _FakeConn:
    """Minimal analysis_cache + psx_runtime stand-in."""

    def __init__(self, store):
        self.store = store

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        s = " ".join(sql.split()).upper()
        if "FROM PSX_RUNTIME" in s:
            return _Cursor((self.store["revision"],))
        if s.startswith("SELECT PAYLOAD_JSON FROM ANALYSIS_CACHE"):
            key, rev = params
            row = self.store["cache"].get(key)
            return _Cursor((row[1],) if row and row[0] == rev else None)
        if s.startswith("INSERT INTO ANALYSIS_CACHE"):
            key, rev, payload, _ts = params
            self.store["cache"][key] = (rev, payload)
            return _Cursor(None)
        return _Cursor(None)  # BEGIN IMMEDIATE / DELETE prune


def _install(monkeypatch, store):
    monkeypatch.setattr(turso, "backend_name", lambda: "postgres")
    monkeypatch.setattr(schema, "get_connection", lambda path=None: _FakeConn(store))


def test_persisted_second_call_serves_saved_payload(monkeypatch):
    store = {"revision": "rev-1", "cache": {}}
    _install(monkeypatch, store)
    calls = []

    @persisted_result
    def compute(brief=False):
        calls.append(brief)
        return {"n": len(calls), "brief": brief}

    assert compute(False) == {"n": 1, "brief": False}
    assert compute(False) == {"n": 1, "brief": False}  # saved, no recompute
    assert calls == [False]
    # brief is a different key
    assert compute(True) == {"n": 2, "brief": True}


def test_revision_change_forces_recompute(monkeypatch):
    store = {"revision": "rev-1", "cache": {}}
    _install(monkeypatch, store)
    calls = []

    @persisted_result
    def compute():
        calls.append(1)
        return {"n": len(calls)}

    assert compute() == {"n": 1}
    store["revision"] = "rev-2"  # data commit / Sherman import
    assert compute() == {"n": 2}
    assert compute() == {"n": 2}


def test_sqlite_local_is_noop(monkeypatch):
    monkeypatch.setattr(turso, "backend_name", lambda: "sqlite")
    calls = []

    @persisted_result
    def compute():
        calls.append(1)
        return len(calls)

    assert compute() == 1
    assert compute() == 2


def test_overview_and_broker_wired_with_namespace():
    assert CACHE_VERSION_OVERRIDES["psx_app.main._compute_overview"] == "1.3.176"
    assert CACHE_VERSION_OVERRIDES["psx_app.main._compute_broker_statements"] == "1.3.176"
    src = (ROOT / "psx_app" / "main.py").read_text()
    assert "@persisted_result\ndef _compute_overview" in src
    assert "@persisted_result\ndef _compute_broker_statements" in src
    # in-memory first layer kept on both endpoints
    assert 'res = _compute_overview(brief)' in src
    assert "res = _compute_broker_statements()" in src
    assert 'version="1.3.180"' in src


def test_sector_cards_batched_queries_same_output(tmp_path):
    """Refinery-style sector: batched latest/history, values unchanged."""
    import sqlite3

    from psx_app.services.sectorcards13109 import SectorCards13109

    db = tmp_path / "t.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE company_reference (list_name TEXT, symbol TEXT,"
              " company TEXT, sector TEXT)")
    c.execute("CREATE TABLE equity_ohlcv (symbol TEXT, trade_date TEXT,"
              " close REAL, pr_close REAL, volume REAL)")
    for sym, co in (("ATRL", "Attock Refinery"), ("NRL", "National Refinery"),
                    ("PRL", "Pakistan Refinery")):
        c.execute("INSERT INTO company_reference VALUES ('SEL_COMP_LIST',?,?,"
                  "'Refinery')", (sym, co))
    rows = [("ATRL", "2026-12-22", 820.0, 810.0, 100),
            ("ATRL", "2026-12-23", 826.0, 820.0, 100),
            ("ATRL", "2026-12-24", 830.0, 826.0, 100),
            ("NRL", "2026-12-24", 400.80, 410.0, 100),
            ("PRL", "2026-12-24", 72.15, 73.89, 100)]
    c.executemany("INSERT INTO equity_ohlcv VALUES (?,?,?,?,?)", rows)
    c.commit(); c.close()

    res = SectorCards13109(db).report("Refinery")
    assert res["status"] == "OK" and res["sector"] == "Refinery"
    cards = {x["symbol"]: x for x in res["cards"]}
    assert set(cards) == {"ATRL", "NRL", "PRL"}
    assert cards["ATRL"]["close"] == 830.0
    assert cards["ATRL"]["change"] == 4.0
    assert cards["PRL"]["close"] == 72.15
    assert cards["ATRL"]["history"][-1] == ["2026-12-24", 830.0]
