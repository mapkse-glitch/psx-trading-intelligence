"""Broker Statement storage service (v1.3.85).

One row per account per statement date in ``broker_statements``. The stored
payload is one tab-shape date entry (the same shape as the baked
``brokerStatementsData1382.js`` file and the ``/api/broker-statements``
response), so the tab renders identically from the database and from the
baked fallback file.

Seeding: the 10 verified statements of 1-7 Dec 2026 ship as the bundled
``psx_app/reference/broker_statements_seed.json`` (generated from the
verified ``broker_statements.json`` with the same transform as
``make_js_data.py`` -- regenerate, do not hand-edit). ``ensure_seeded``
inserts any seed (account, date) missing from the table; it is idempotent
(``INSERT OR IGNORE``) and runs lazily on the first read / stage / commit
that needs broker statements, so the production PostgreSQL database picks
the 10 records up on the next cold start without a manual step and
without a redeploy of data. Nothing already stored is ever overwritten
by the seed.

Duplicates / latest-file-wins: re-uploading the same account + statement
date upserts the row. An identical payload counts as a duplicate (no
write, no revision row); a different payload replaces the row and logs
the old payload + previous batch id to ``source_revisions`` (so the
48-hour batch-delete guard can see it), exactly like the trade-log
revision path in ImportOrchestrator.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection

SEED_PATH = Path(__file__).resolve().parents[1] / "reference" / "broker_statements_seed.json"


def record_to_tab_date(record):
    """Convert a parsed statement record (broker_statement_parser shape)
    into one tab-shape date entry (the make_js_data.py transform)."""
    return {
        "date": record["statement_date"],
        "ledger_close": record["ledger_balance_date_close"]["balance_signed"],
        "ledger_close_side": record["ledger_balance_date_close"]["balance_side"],
        "ledger_total": record["ledger_total"]["balance_signed"],
        "ledger_total_side": record["ledger_total"]["balance_side"],
        "next_day": [
            {"date": e["date"], "voucher": e["voucher"], "narration": e["narration"],
             "debit": e["debit"], "credit": e["credit"]}
            for e in record["next_day_entries"]],
        "holdings": [
            {"s": h["symbol"], "c": h["company"], "q": h["qty"],
             "avg": h["avg_rate"], "cost": h["cost"],
             "close": h["closing"], "mv": h["market_value"],
             "m2m": h["m2m"]}
            for h in record["holdings"]],
        "holdings_total": {"q": record["holdings_total"]["qty"],
                           "cost": record["holdings_total"]["cost"],
                           "mv": record["holdings_total"]["market_value"],
                           "m2m": record["holdings_total"]["m2m"]},
        "futures": [
            {"ct": f["contract"], "s": f["inventory_symbol"],
             "q": f["qty"], "out": f["outstanding"],
             "avg": f["avg_rate"], "close": f["closing"],
             "pl": f["pl"], "diff": f["hedge_diff_qty"]}
            for f in record["futures"]],
        "futures_total": {"q": record["futures_total"]["qty"],
                          "out": record["futures_total"]["outstanding"],
                          "pl": record["futures_total"]["pl"]},
        "withheld": record["footer"]["profit_withheld"],
        "net_worth": record["footer"]["net_worth"],
        "margin_excess": record["footer"]["margin_excess"],
        "cdc_balance": record["footer"]["cdc_balance"],
        "withdrawals": [
            {"date": w["date"], "amount": w["amount"],
             "cheque": w["cheque"], "narration": w["narration"]}
            for w in record["withdrawals"]],
    }


def load_seed():
    """The 10 verified seed statements in tab shape, keyed by account."""
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


class BrokerStatementService:
    """Reads/writes the ``broker_statements`` table."""

    def __init__(self, db_path=None):
        self.db_path = db_path or DB_PATH

    # -- seeding ------------------------------------------------------
    def ensure_seeded(self, conn=None):
        """Insert any missing seed (account, date) rows. Idempotent.
        Check-first: when nothing is missing no write happens at all, so
        a routine tab read never bumps the shared revision (the Postgres
        adapter bumps it on any write to this table).
        Returns the number of rows inserted."""
        try:
            seed = load_seed()
        except (OSError, ValueError):
            return 0
        own = conn is None
        c = conn if conn is not None else get_connection(self.db_path)
        try:
            have = {(r["account_id"], r["statement_date"]) for r in c.execute(
                "SELECT account_id, statement_date FROM broker_statements").fetchall()}
            missing = [(account_id, entry)
                       for account_id, acct in seed.items()
                       for entry in acct["dates"]
                       if (account_id, entry["date"]) not in have]
            if not missing:
                return 0
            now = datetime.now(timezone.utc).isoformat()
            inserted = 0
            for account_id, entry in missing:
                acct = seed[account_id]
                cur = c.execute(
                    """INSERT OR IGNORE INTO broker_statements (
                           account_id, statement_date, account_name, cdc_id,
                           ledger_total, ledger_total_side, net_worth,
                           profit_withheld, payload_json, source_filename,
                           imported_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (account_id, entry["date"], acct["name"], acct["cdc"],
                     entry["ledger_total"], entry["ledger_total_side"],
                     entry["net_worth"], entry["withheld"],
                     json.dumps(entry), "broker_statements_seed.json", now),
                )
                inserted += cur.rowcount or 0
            if own:
                c.commit()
            return inserted
        finally:
            if own:
                c.close()

    # -- reads --------------------------------------------------------
    def list_statements(self, seed=True):
        """Tab-shape data for every account: {account: {name, cdc,
        dates: [...]}} with dates ascending. Seeds the 10 verified
        records first unless seed=False."""
        with get_connection(self.db_path) as c:
            if seed:
                self.ensure_seeded(conn=c)
            rows = c.execute(
                """SELECT account_id, account_name, cdc_id, payload_json
                   FROM broker_statements ORDER BY account_id, statement_date"""
            ).fetchall()
        out = {}
        for r in rows:
            acct = out.setdefault(r["account_id"], {
                "name": r["account_name"], "cdc": r["cdc_id"], "dates": []})
            acct["dates"].append(json.loads(r["payload_json"]))
        return out

    def get_stored(self, account_id, statement_date):
        """Stored row for one (account, date) or None."""
        with get_connection(self.db_path) as c:
            self.ensure_seeded(conn=c)
            row = c.execute(
                """SELECT account_id, statement_date, account_name, cdc_id,
                          ledger_total, net_worth, profit_withheld,
                          payload_json, source_filename, batch_id
                   FROM broker_statements
                   WHERE account_id = ? AND statement_date = ?""",
                (account_id, statement_date),
            ).fetchone()
        return dict(row) if row else None

    # -- writes -------------------------------------------------------
    def upsert_statement(self, conn, tab_entry, account_id, account_name,
                         cdc_id, source_filename, source_file_id,
                         batch_id, now):
        """Insert or replace one statement row inside the caller's
        transaction. Returns ("inserted" | "revised" | "duplicate",
        old_payload_or_None). A revision logs the old payload (with its
        batch id) to source_revisions, like the trade-log revision path."""
        old = conn.execute(
            """SELECT payload_json, batch_id FROM broker_statements
               WHERE account_id = ? AND statement_date = ?""",
            (account_id, tab_entry["date"]),
        ).fetchone()
        new_json = json.dumps(tab_entry)
        if old is not None:
            old_payload = json.loads(old["payload_json"])
            if old_payload == tab_entry:
                return "duplicate", old_payload
            conn.execute(
                """INSERT INTO source_revisions (
                       batch_id, table_name, business_key, old_value_json,
                       new_value_json, reason, recorded_at)
                   VALUES (?, 'broker_statements', ?, ?, ?, 'Revised broker statement upload', ?)""",
                (batch_id, f"{account_id}|{tab_entry['date']}",
                 json.dumps({**old_payload, "batch_id": old["batch_id"]}),
                 new_json, now),
            )
            conn.execute(
                """UPDATE broker_statements
                   SET account_name = ?, cdc_id = ?, ledger_total = ?,
                       ledger_total_side = ?, net_worth = ?,
                       profit_withheld = ?, payload_json = ?,
                       source_filename = ?, source_file_id = ?,
                       batch_id = ?, imported_at = ?
                   WHERE account_id = ? AND statement_date = ?""",
                (account_name, cdc_id, tab_entry["ledger_total"],
                 tab_entry["ledger_total_side"], tab_entry["net_worth"],
                 tab_entry["withheld"], new_json, source_filename,
                 source_file_id, batch_id, now,
                 account_id, tab_entry["date"]),
            )
            return "revised", old_payload
        conn.execute(
            """INSERT INTO broker_statements (
                   account_id, statement_date, account_name, cdc_id,
                   ledger_total, ledger_total_side, net_worth,
                   profit_withheld, payload_json, source_filename,
                   source_file_id, batch_id, imported_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (account_id, tab_entry["date"], account_name, cdc_id,
             tab_entry["ledger_total"], tab_entry["ledger_total_side"],
             tab_entry["net_worth"], tab_entry["withheld"], new_json,
             source_filename, source_file_id, batch_id, now),
        )
        return "inserted", None
