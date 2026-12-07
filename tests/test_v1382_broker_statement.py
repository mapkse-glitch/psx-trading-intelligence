"""Broker Statement tab (v1.3.82): verified Sherman Securities statement
dataset, per-date figures for both accounts, tab wiring, version pins."""
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"
DATASET = Path.home() / "workspace" / "psx-broker-statements" / "broker_statements.json"

ACCOUNTS = {"91404": ("MR. MUHAMMAD ZAIN", "24168"),
            "91269": ("ASMA", "18038")}
DATES = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]
# Previously verified per-date figures (4 Dec broker reconciliation, 7 Dec
# holdings): holdings qty / cost / market value / M2M.
VERIFIED = {
    ("91404", "2026-12-04"): (69000, 10207226, 9993460, -213766),
    ("91269", "2026-12-04"): (90000, 18684084, 17929740, -754344),
    ("91404", "2026-12-07"): (69000, 10207226, 9920335, -286891),
    ("91269", "2026-12-07"): (88000, 17954862, 16941520, -1013342),
}
TOL = 0.5  # per-row whole-rupee rounding tolerance is 0.5 * n_rows + 0.5


def _records():
    data = json.loads(DATASET.read_text())
    return {(r["account_id"], r["statement_date"]): r for r in data["records"]}


def _load_data_file():
    text = (STATIC / "brokerStatementsData1382.js").read_text()
    body = text.split("const BROKER_STATEMENTS_1382=", 1)[1].strip()
    assert body.endswith(";")
    return json.loads(body[:-1])


def test_dataset_has_every_date_and_account():
    recs = _records()
    assert len(recs) == 10
    for acct, (name, cdc) in ACCOUNTS.items():
        for d in DATES:
            r = recs[(acct, d)]
            assert r["account_name"] == name
            assert r["cdc_id"] == cdc
            assert r["statement_date"] == d


def test_holdings_readd_to_totals():
    for key, r in _records().items():
        n = len(r["holdings"])
        assert sum(h["qty"] for h in r["holdings"]) == r["holdings_total"]["qty"], key
        assert abs(sum(h["cost"] for h in r["holdings"]) - r["holdings_total"]["cost"]) <= TOL * n + 0.5, key
        assert abs(sum(h["market_value"] for h in r["holdings"]) - r["holdings_total"]["market_value"]) <= TOL * n + 0.5, key
        assert abs(sum(h["m2m"] for h in r["holdings"]) - r["holdings_total"]["m2m"]) <= TOL * n + 0.5, key


def test_futures_readd_and_hedge_is_zero_per_symbol():
    for key, r in _records().items():
        n = len(r["futures"])
        assert sum(abs(f["qty"]) for f in r["futures"]) == r["futures_total"]["qty"], key
        assert abs(sum(abs(f["outstanding"]) for f in r["futures"]) - r["futures_total"]["outstanding"]) <= TOL * n + 0.5, key
        assert abs(sum(f["pl"] for f in r["futures"]) - r["futures_total"]["pl"]) < 0.01, key
        assert r["hedge"]["diff_qty"] == 0, key
        assert r["hedge"]["per_symbol_ok"] is True, key
        for f in r["futures"]:
            assert f["inventory_symbol"] in {h["symbol"] for h in r["holdings"]}, (key, f)
            assert f["hedge_diff_qty"] == 0, (key, f)


def test_date_close_excludes_next_day_entries():
    """The closing ledger balance is the balance BEFORE the T+1-dated
    entries; date-close + net effect of the next-day entries == Total."""
    for key, r in _records().items():
        nxt = r["next_day_entries"]
        assert nxt, key  # every statement in range has next-day entries
        assert all(e["date"] > r["statement_date"] for e in nxt), key
        net = sum(e["debit"] - e["credit"] for e in nxt)
        assert abs(r["ledger_balance_date_close"]["balance_signed"] + net
                   - r["ledger_total"]["balance_signed"]) < 0.01, key
        assert abs(nxt[-1]["balance_signed"] - r["ledger_total"]["balance_signed"]) < 0.01, key


def test_verified_holdings_figures():
    recs = _records()
    for key, (qty, cost, mv, m2m) in VERIFIED.items():
        t = recs[key]["holdings_total"]
        assert (t["qty"], t["cost"], t["market_value"], t["m2m"]) == (qty, cost, mv, m2m), key


def test_withdrawals_have_cheque_numbers():
    recs = _records()
    found = {}
    for (acct, d), r in recs.items():
        for w in r["withdrawals"]:
            assert w["cheque"] and re.fullmatch(r"\d+", w["cheque"]), (acct, d, w)
            assert w["amount"] > 0 and w["date"] == d
            found.setdefault(acct, []).append(w)
    assert found == {
        "91404": [{"date": "2026-12-07", "amount": 2500000.0,
                   "narration": "PAID TO 91404", "cheque": "193868181",
                   "cheque_date": "2026-12-07", "voucher": "PV120152"}],
        "91269": [{"date": "2026-12-07", "amount": 75000.0,
                   "narration": "PAID TO 91269", "cheque": "11175600",
                   "cheque_date": "2026-12-07", "voucher": "PV120153"}],
    }


def test_footer_arithmetic():
    for key, r in _records().items():
        f = r["footer"]
        assert abs(f["ledger_balance_footer"] - r["ledger_total"]["balance_signed"]) < 0.01, key
        assert abs(f["cdc_balance"] - r["holdings_total"]["market_value"]) < 0.01, key
        assert abs(f["ledger_balance_footer"] - f["cdc_balance"] - f["profit_withheld"]
                   - f["net_worth"]) < 0.01, key
        assert abs(f["ledger_balance_footer"] - f["cdc_balance"]
                   - f["margin_excess"]) < 0.01, key


def test_data_file_matches_verified_json():
    shipped = _load_data_file()
    assert sorted(shipped) == ["91269", "91404"]
    recs = _records()
    for acct, (name, cdc) in ACCOUNTS.items():
        assert shipped[acct]["name"] == name
        assert shipped[acct]["cdc"] == cdc
        assert [d["date"] for d in shipped[acct]["dates"]] == DATES
        for d in shipped[acct]["dates"]:
            r = recs[(acct, d["date"])]
            assert d["ledger_close"] == r["ledger_balance_date_close"]["balance_signed"]
            assert d["ledger_total"] == r["ledger_total"]["balance_signed"]
            assert d["holdings_total"] == {"q": r["holdings_total"]["qty"],
                                           "cost": r["holdings_total"]["cost"],
                                           "mv": r["holdings_total"]["market_value"],
                                           "m2m": r["holdings_total"]["m2m"]}
            assert d["futures_total"] == {"q": r["futures_total"]["qty"],
                                          "out": r["futures_total"]["outstanding"],
                                          "pl": r["futures_total"]["pl"]}
            assert d["withheld"] == r["footer"]["profit_withheld"]
            assert d["net_worth"] == r["footer"]["net_worth"]
            assert d["margin_excess"] == r["footer"]["margin_excess"]
            assert all(not k.startswith("_") for k in d)
    # No internal parser keys leak into the shipped file.
    text = (STATIC / "brokerStatementsData1382.js").read_text()
    assert "_confirmation_symbols" not in text
    assert "_symbol_company" not in text
    assert '"validation"' not in text


def test_data_file_parses_as_js():
    proc = subprocess.run(
        ["node", "-e",
         "const fs=require('fs');"
         "eval(fs.readFileSync('psx_app/static/brokerStatementsData1382.js','utf8')"
         "+';console.log(Object.keys(BROKER_STATEMENTS_1382).length)');"],
        cwd=REPO, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2"


def test_tab_wiring_both_accounts():
    app = (STATIC / "app.js").read_text()
    assert '["broker_statement", "Broker Statement"]' in app
    assert 'else if (activeTab === "broker_statement")' in app
    assert "renderBrokerStatement1382(accountId)" in app
    js = (STATIC / "brokerStatement1382.js").read_text()
    assert "function renderBrokerStatement1382(accountId)" in js
    assert "BROKER_STATEMENTS_1382" in js
    assert "Broker Statement" in js
    for fragment in ("Ledger balance", "Total equity position", "CDC cost",
                     "Futures outstanding", "Hedge difference", "Day M2M",
                     "Profit withheld", "Net worth", "Margin excess",
                     "CDC Holdings", "Futures (Hedge)", "Withdrawals",
                     "Daily History", "Fully hedged",
                     "records-filters1379"):
        assert fragment in js, fragment
    index = (STATIC / "index.html").read_text()
    assert '<script src="/brokerStatementsData1382.js?v=1.3.82"></script>' in index
    assert '<script src="/brokerStatement1382.js?v=1.3.82"></script>' in index


def test_version_bump_1382():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.82"') == 6
    assert '"1.3.81"' not in main
    assert 'psx-build-version" content="1.3.82' in html
    assert "Trading workspace · v1.3.82" in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.82" />' in html
    assert '<script src="/app.js?v=1.3.82"></script>' in html
