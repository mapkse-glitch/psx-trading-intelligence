"""Broker statement PDF import (v1.3.85): pypdf-based parser ported from
the reference build_dataset.py, strict validation, Import Center
stage -> preview -> commit through the existing staging flow, PostgreSQL
table + seed, GET /api/broker-statements, and the Broker Statement tab
reading the API with the baked file as fallback.

The PDF -> Excel -> existing xlsx path was evaluated and rejected: the
statement's ledger / holdings / futures / footer structure does not
match trade-log rows, so an Excel intermediate would still need this
same parser plus a lossy table reconstruction, with no validation
before the xlsx stage. Direct port is the implementation.
"""
import copy
import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from psx_app.database.schema import get_connection, init_db
from psx_app.main import app
from psx_app.parsers.broker_statement_parser import (
    extract_statement_text, normalize_statement_text, parse_statement_pdf,
    parse_statement_text, validation_errors)
from psx_app.parsers.detector import detect_file_type
from psx_app.services.broker_statement_service import (
    BrokerStatementService, load_seed, record_to_tab_date)
from psx_app.services.import_orchestrator import ImportOrchestrator

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"
STMTS = Path.home() / "workspace" / "psx-broker-statements"
PDFS = STMTS / "pdfs"
DATASET = STMTS / "broker_statements.json"

ACCOUNTS = {"91404": ("MR. MUHAMMAD ZAIN", "24168"),
            "91269": ("ASMA", "18038")}
DATES = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]
# 7 Dec statement Totals / net worth / withheld / withdrawals, as printed.
SEVEN_DEC = {
    "91404": (20760852.57, 24918028.34, -4157175.77, "Cr", -14383105.38, 305594.61,
              [("2026-12-07", 2500000.0, "193868181")]),
    "91269": (20082017.61, 22145049.54, -2063031.93, "Cr", -19472112.29, 467560.36,
              [("2026-12-07", 75000.0, "11175600")]),
}


def _verified():
    data = json.loads(DATASET.read_text())
    return {(r["account_id"], r["statement_date"]): r for r in data["records"]}


def _strip(rec):
    out = {k: v for k, v in rec.items() if not k.startswith("_")}
    out.pop("validation", None)
    out.pop("source_file", None)
    return out


def _pdf_bytes(account, date):
    return (PDFS / f"{date}_{account}.pdf").read_bytes()


def _orch(tmp_path):
    db = tmp_path / "database" / "app.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    init_db(db)
    return db, ImportOrchestrator(db, tmp_path)


def _empty_seed(tmp_path):
    """A seed file with no accounts, so the upload path is exercised
    without the 10 verified records masking it."""
    seed = tmp_path / "empty_seed.json"
    seed.write_text("{}\n")
    return seed


# ------------------------------------------------------------------
# Parser: every figure equals the verified dataset, all 10 PDFs
# ------------------------------------------------------------------
def test_parser_matches_verified_dataset_all_ten():
    recs = _verified()
    assert len(recs) == 10
    total_checks = 0
    for (acct, date), want in sorted(recs.items()):
        got = parse_statement_pdf(_pdf_bytes(acct, date), f"{date}_{acct}.pdf")
        assert _strip(got) == _strip(want), (acct, date)
        assert validation_errors(got) == [], (acct, date)
        total_checks += len(got["validation"])
    # Reference dataset carries 162 checks; the port adds one check per
    # record for the order-independent holdings-total resolution plus the
    # per-symbol hedge check (19 checks on the 7 Dec statements, which
    # have withdrawals, 18 on the others).
    assert total_checks == 182


def test_parser_seven_december_figures_and_cheques():
    for acct, (debit, credit, total, side, net_worth, withheld, withdrawals) in SEVEN_DEC.items():
        rec = parse_statement_pdf(_pdf_bytes(acct, "2026-12-07"),
                                  f"2026-12-07_{acct}.pdf")
        assert rec["account_id"] == acct
        assert rec["account_name"] == ACCOUNTS[acct][0]
        assert rec["cdc_id"] == ACCOUNTS[acct][1]
        assert rec["ledger_total"] == {"debit": debit, "credit": credit,
                                       "balance_signed": total,
                                       "balance_side": side}
        assert rec["footer"]["net_worth"] == net_worth
        assert rec["footer"]["profit_withheld"] == withheld
        assert [(w["date"], w["amount"], w["cheque"]) for w in rec["withdrawals"]] == withdrawals
        assert rec["hedge"]["per_symbol_ok"] is True
        assert rec["hedge"]["diff_qty"] == 0


def test_parser_rejects_non_statement_pdf():
    with pytest.raises(ValueError):
        parse_statement_pdf(b"%PDF-1.4 not a statement", "random.pdf")
    with pytest.raises(ValueError):
        parse_statement_pdf(b"not a pdf at all", "random.pdf")


def _tampered_text(account, date, tamper):
    text = normalize_statement_text(
        extract_statement_text(_pdf_bytes(account, date)))
    return tamper(text.splitlines())


def test_validation_refuses_holding_qty_that_does_not_readd():
    def tamper(lines):
        inv = next(i for i, l in enumerate(lines) if "INVENTORY POSITION" in l)
        flt = next(i for i, l in enumerate(lines) if "FLOATING POSITION" in l)
        for i in range(inv, flt):
            if "Total" in lines[i]:
                lines[i] = lines[i].replace("69,000", "69,001", 1)
                break
        else:
            raise AssertionError("inventory Total line not found")
        return "\n".join(lines)

    rec = parse_statement_text(_tampered_text("91404", "2026-12-07", tamper))
    errs = validation_errors(rec)
    assert errs, "a holdings total that does not re-add must fail validation"
    assert any("holdings_total_resolved" in e for e in errs)


def test_validation_refuses_holding_row_qty_change():
    def tamper(lines):
        for i, l in enumerate(lines):
            if l.startswith("DGKC ") and "D. G. KHAN CEMENT" in l:
                lines[i] = l.replace("5,000", "5,001", 1)
                break
        else:
            raise AssertionError("DGKC inventory row not found")
        return "\n".join(lines)

    rec = parse_statement_text(_tampered_text("91404", "2026-12-07", tamper))
    errs = validation_errors(rec)
    assert errs
    # The row no longer re-adds to the printed total, so the
    # order-independent total resolution fails first (the per-row
    # re-add checks run against the resolved total).
    assert any("holdings_total_resolved" in e or "holdings_qty_readds" in e
               or "holding_cost_eq_qty_x_avg" in e for e in errs)


def test_validation_refuses_wrong_footer_net_worth():
    def tamper(lines):
        for i, l in enumerate(lines):
            if "Net Worth of Client" in l:
                lines[i] = l.replace("-14,383,105.38", "-14,383,205.38", 1)
                break
        else:
            raise AssertionError("footer Net Worth line not found")
        return "\n".join(lines)

    rec = parse_statement_text(_tampered_text("91404", "2026-12-07", tamper))
    errs = validation_errors(rec)
    assert errs
    assert any("footer_net_worth_arithmetic" in e for e in errs)


# ------------------------------------------------------------------
# Detector + seed
# ------------------------------------------------------------------
def test_detector_recognises_sherman_statement_pdf(tmp_path):
    pdf = tmp_path / "2026-12-07_91404.pdf"
    pdf.write_bytes(_pdf_bytes("91404", "2026-12-07"))
    det = detect_file_type(pdf, pdf.name)
    assert det["file_type"] == "BROKER_STATEMENT_PDF"
    assert det["module"] == "MODULE_B"
    other = tmp_path / "random.pdf"
    other.write_bytes(b"%PDF-1.4 not a statement")
    assert detect_file_type(other, other.name)["file_type"] == "UNKNOWN"


def test_seed_file_matches_baked_data_file():
    seed = load_seed()
    text = (STATIC / "brokerStatementsData1382.js").read_text()
    body = text.split("const BROKER_STATEMENTS_1382=", 1)[1].strip()
    assert json.loads(body[:-1]) == seed
    assert sorted(seed) == ["91269", "91404"]
    assert [d["date"] for d in seed["91404"]["dates"]] == DATES


# ------------------------------------------------------------------
# Import Center: stage -> commit -> tab API, no redeploy, no seed mask
# ------------------------------------------------------------------
def test_upload_new_statement_appears_in_tab_api(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "psx_app.services.broker_statement_service.SEED_PATH",
        _empty_seed(tmp_path))
    db, orch = _orch(tmp_path)
    svc = BrokerStatementService(db)
    assert svc.list_statements(seed=False) == {}

    pdf = _pdf_bytes("91404", "2026-12-07")
    manifest = orch.stage_uploaded_files([("2026-12-07_91404.pdf", pdf)])
    entry = manifest["files"][0]
    assert entry["file_type"] == "BROKER_STATEMENT_PDF"
    assert manifest["rows_accepted"] == 1
    assert manifest["new_records"] == 1
    assert manifest["duplicates_ignored"] == 0
    assert manifest["revisions_count"] == 0
    bs = entry["broker_statement"]
    assert bs["account_id"] == "91404"
    assert bs["statement_date"] == "2026-12-07"
    assert bs["action"] == "NEW"
    assert bs["ledger_total"] == -4157175.77
    assert bs["ledger_total_side"] == "Cr"
    assert bs["holdings_qty"] == 69000
    assert bs["futures_count"] == 6
    assert bs["net_worth"] == -14383105.38
    assert bs["withheld"] == 305594.61
    assert bs["withdrawals_total"] == 2500000.0

    committed = orch.commit_staged_batch(manifest["batch_uuid"])
    assert committed["status"] == "COMMITTED"
    assert committed["new_records"] == 1

    # The tab API serves the uploaded statement with no redeploy, no
    # version bump and no static-file change.
    data = svc.list_statements(seed=False)
    assert sorted(data) == ["91404"]
    assert [d["date"] for d in data["91404"]["dates"]] == ["2026-12-07"]
    assert data["91404"]["dates"][0] == record_to_tab_date(
        parse_statement_pdf(pdf, "2026-12-07_91404.pdf"))


def test_reupload_identical_statement_is_duplicate(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "psx_app.services.broker_statement_service.SEED_PATH",
        _empty_seed(tmp_path))
    db, orch = _orch(tmp_path)
    pdf = _pdf_bytes("91269", "2026-12-07")
    first = orch.stage_uploaded_files([("2026-12-07_91269.pdf", pdf)])
    orch.commit_staged_batch(first["batch_uuid"])
    second = orch.stage_uploaded_files([("2026-12-07_91269.pdf", pdf)])
    assert second["files"][0]["broker_statement"]["action"] == "DUPLICATE"
    assert second["duplicates_ignored"] == 1
    assert second["new_records"] == 0
    committed = orch.commit_staged_batch(second["batch_uuid"])
    assert committed["status"] == "COMMITTED"
    assert committed["duplicates_ignored"] == 1
    assert committed["new_records"] == 0
    with get_connection(db) as c:
        assert c.execute(
            "SELECT COUNT(*) FROM broker_statements WHERE account_id = ?",
            ("91269",)).fetchone()[0] == 1


def test_reupload_revised_statement_replaces(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "psx_app.services.broker_statement_service.SEED_PATH",
        _empty_seed(tmp_path))
    db, orch = _orch(tmp_path)
    svc = BrokerStatementService(db)
    pdf = _pdf_bytes("91404", "2026-12-07")
    first = orch.stage_uploaded_files([("2026-12-07_91404.pdf", pdf)])
    orch.commit_staged_batch(first["batch_uuid"])

    # A revised payload for the same account + date (as a corrected
    # statement PDF would produce) replaces the stored figures.
    tab = record_to_tab_date(parse_statement_pdf(pdf, "2026-12-07_91404.pdf"))
    revised = copy.deepcopy(tab)
    revised["net_worth"] = -14383105.00
    with get_connection(db) as c:
        batch_id = c.execute(
            "SELECT id FROM import_batches WHERE batch_uuid = ?",
            (first["batch_uuid"],)).fetchone()[0]
        action, _old = svc.upsert_statement(
            c, revised, "91404", "MR. MUHAMMAD ZAIN", "24168",
            "corrected.pdf", None, batch_id, "2026-12-07T00:00:00+00:00")
    assert action == "revised"
    assert svc.list_statements(seed=False)["91404"]["dates"][0]["net_worth"] == -14383105.00

    # Re-uploading the true PDF now stages as a REVISION and restores it.
    again = orch.stage_uploaded_files([("2026-12-07_91404.pdf", pdf)])
    assert again["files"][0]["broker_statement"]["action"] == "REVISION"
    assert again["revisions_count"] == 1
    committed = orch.commit_staged_batch(again["batch_uuid"])
    assert committed["revisions_count"] == 1
    assert svc.list_statements(seed=False)["91404"]["dates"][0]["net_worth"] == -14383105.38
    with get_connection(db) as c:
        rows = c.execute(
            "SELECT business_key FROM source_revisions WHERE table_name = 'broker_statements'").fetchall()
    # Two revisions were logged: the direct upsert above and the
    # re-upload commit that restored the true figures.
    assert [r[0] for r in rows] == ["91404|2026-12-07"] * 2


def test_stage_refuses_non_statement_pdf_and_commit_refuses(tmp_path):
    _db, orch = _orch(tmp_path)
    manifest = orch.stage_uploaded_files([("random.pdf", b"%PDF-1.4 not a statement")])
    assert manifest["files"][0]["file_type"] == "UNKNOWN"
    assert manifest["rows_accepted"] == 0
    with pytest.raises(ValueError, match="No importable rows"):
        orch.commit_staged_batch(manifest["batch_uuid"])


def test_committed_statement_batch_can_be_deleted_within_48h(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "psx_app.services.broker_statement_service.SEED_PATH",
        _empty_seed(tmp_path))
    db, orch = _orch(tmp_path)
    svc = BrokerStatementService(db)
    manifest = orch.stage_uploaded_files(
        [("2026-12-07_91404.pdf", _pdf_bytes("91404", "2026-12-07"))])
    orch.commit_staged_batch(manifest["batch_uuid"])
    assert svc.list_statements(seed=False)["91404"]["dates"][0]["date"] == "2026-12-07"
    preview = orch.delete_committed_batch(manifest["batch_uuid"], confirm=False)
    assert preview["status"] == "PREVIEW"
    assert preview["counts"]["broker_statements"] == 1
    assert preview["total_rows"] == 1
    done = orch.delete_committed_batch(manifest["batch_uuid"], confirm=True)
    assert done["status"] == "DELETED"
    assert done["deleted_rows"]["broker_statements"] == 1
    assert svc.list_statements(seed=False) == {}


def test_seed_loads_ten_records_on_first_read(tmp_path):
    db, _unused_orch = _orch(tmp_path)
    svc = BrokerStatementService(db)
    data = svc.list_statements()
    assert sorted(data) == ["91269", "91404"]
    for acct in ("91269", "91404"):
        assert [d["date"] for d in data[acct]["dates"]] == DATES
    # Second read does not duplicate anything.
    assert svc.list_statements() == data
    with get_connection(db) as c:
        assert c.execute("SELECT COUNT(*) FROM broker_statements").fetchone()[0] == 10


# ------------------------------------------------------------------
# HTTP endpoint + tab render
# ------------------------------------------------------------------
def test_broker_statements_endpoint_serves_seeded_records():
    client = TestClient(app)
    res = client.get("/api/broker-statements")
    assert res.status_code == 200, res.text
    data = res.json()
    assert sorted(data) == ["91269", "91404"]
    for acct in ("91269", "91404"):
        assert [d["date"] for d in data[acct]["dates"]] == DATES
    d7 = next(d for d in data["91404"]["dates"] if d["date"] == "2026-12-07")
    assert d7["ledger_total"] == -4157175.77
    assert d7["ledger_total_side"] == "Cr"
    assert d7["holdings_total"] == {"q": 69000, "cost": 10207226.0,
                                    "mv": 9920335.0, "m2m": -286891.0}
    assert d7["net_worth"] == -14383105.38
    assert d7["withdrawals"] == [{"date": "2026-12-07", "amount": 2500000.0,
                                  "cheque": "193868181",
                                  "narration": "PAID TO 91404"}]


def test_http_stage_and_commit_of_real_pdf():
    client = TestClient(app)
    pdf = _pdf_bytes("91269", "2026-12-07")
    stage = client.post("/api/imports/stage",
                        files={"files": ("2026-12-07_91269.pdf", pdf,
                                         "application/pdf")})
    assert stage.status_code == 200, stage.text
    manifest = stage.json()
    assert manifest["files"][0]["file_type"] == "BROKER_STATEMENT_PDF"
    # Seeded already: identical re-upload is a duplicate, not new data.
    assert manifest["files"][0]["broker_statement"]["action"] == "DUPLICATE"
    assert manifest["rows_accepted"] == 1
    commit = client.post("/api/imports/commit",
                         json={"batch_uuid": manifest["batch_uuid"],
                               "allow_revisions": True})
    assert commit.status_code == 200, commit.text
    assert commit.json()["duplicates_ignored"] == 1


def _extract_fn(src, name):
    i = src.index(f"function {name}")
    j = src.index("{", i)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1]
    raise AssertionError(f"unbalanced {name}")


def _render_tab_with_data(account, date, data, tmp_path):
    """Render the tab in node with the REAL helpers, the REAL renderer
    and the supplied data object (API shape or baked shape)."""
    app_js = (STATIC / "app.js").read_text()
    helpers = "\n".join(_extract_fn(app_js, n) for n in
                        ("fmtNum", "fmtInt", "fmtDate", "escapeHtml",
                         "pnlClass", "plural1339"))
    renderer_js = (STATIC / "brokerStatement1382.js").read_text()
    script = tmp_path / "render_broker_statement_api.js"
    script.write_text(
        helpers + "\nconst BROKER_STATEMENTS_1382=" + json.dumps(data)
        + ";\n" + renderer_js
        + f"\nbrokerStmt1382['{account}'].date='{date}';\n"
        + f"console.log(renderBrokerStatement1382('{account}'));\n")
    proc = subprocess.run(["node", str(script)], cwd=REPO,
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def test_api_fed_render_matches_baked_render_7dec(tmp_path):
    baked_text = (STATIC / "brokerStatementsData1382.js").read_text()
    baked = json.loads(baked_text.split(
        "const BROKER_STATEMENTS_1382=", 1)[1].strip()[:-1])
    api_data = BrokerStatementService().list_statements()
    assert api_data == baked
    for acct in ("91269", "91404"):
        assert (_render_tab_with_data(acct, "2026-12-07", api_data, tmp_path)
                == _render_tab_with_data(acct, "2026-12-07", baked, tmp_path))


# ------------------------------------------------------------------
# Wiring + version
# ------------------------------------------------------------------
def test_import_center_accepts_pdf_and_shows_statement_preview():
    app_js = (STATIC / "app.js").read_text()
    assert 'accept=".txt,.csv,.xlsx,.xls,.zip,.pdf"' in app_js
    assert "Sherman" in app_js and "broker_statement" in app_js
    assert "brokerStmtRefresh1385" in app_js
    js = (STATIC / "brokerStatement1382.js").read_text()
    assert "/api/broker-statements" in js
    assert "BROKER_STATEMENTS_1382" in js
    assert "brokerStmtData1385" in js
    assert "brokerStmtRefresh1385" in js
    # The rendered date range is now data-driven, not hard-coded.
    assert "statements on file (1–7 Dec 2026)" not in js
    assert "Record from the statements on file (1–7 Dec 2026)" not in js


def test_version_bump_1385():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.160"') == 6
    assert '"1.3.85"' not in main
    assert 'psx-build-version" content="1.3.160' in html
    assert "Trading workspace · v1.3.160" in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.160" />' in html
    assert '<script src="/app.js?v=1.3.160"></script>' in html
    assert '<script src="/abnormal1377.js?v=1.3.160"></script>' in html
    assert '<script src="/brokerStatementsData1382.js?v=1.3.86"></script>' in html
    assert '<script src="/brokerStatement1382.js?v=1.3.160"></script>' in html
    assert "pypdf==7.3.0" in (REPO / "requirements.txt").read_text()
