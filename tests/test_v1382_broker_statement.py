"""Broker Statement tab (v1.3.82, revised v1.3.83): verified Sherman
Securities statement dataset, per-date figures for both accounts, tab
wiring, version pins. v1.3.83: the ledger card shows the statement Total as
printed (the date-close figure is gone), Daily History has the 7 specified
columns, the holdings table is symbol-only, and the futures table is the
5-column Current / Previous / Difference layout."""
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
                     "records-filters1379",
                     "CDC Balance", "Futures Outstanding",
                     "CDC − Futures Difference", "Equity Position",
                     "Current Rate", "Previous Day Closing", "Difference (Rs)"):
        assert fragment in js, fragment
    index = (STATIC / "index.html").read_text()
    assert '<script src="/brokerStatementsData1382.js?v=1.3.83"></script>' in index
    assert '<script src="/brokerStatement1382.js?v=1.3.83"></script>' in index


def test_version_bump_1383():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.83"') == 6
    assert '"1.3.82"' not in main
    assert 'psx-build-version" content="1.3.83' in html
    assert "Trading workspace · v1.3.83" in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.83" />' in html
    assert '<script src="/app.js?v=1.3.83"></script>' in html


# v1.3.83 verified figures: ledger Total as printed, CDC balance
# (= holdings market value), futures outstanding, CDC − futures
# difference, equity position (Net Worth of Client as printed),
# profit withheld — all from broker_statements.json, cross-checked
# against the statement PDFs.
HISTORY_1383 = {
    ("91269", "2026-12-01"): (-1176012.57, 18078945, 18221265, -142320, -19513014.08, 258056.51),
    ("91404", "2026-12-01"): (-945085.99, 15708475, 15827580, -119105, -16852028.11, 198467.12),
    ("91269", "2026-12-02"): (-1338921.57, 17897340, 18039520, -142180, -19513154.07, 276892.50),
    ("91404", "2026-12-02"): (-1982850.90, 14658375, 14776565, -118190, -16848888.40, 207662.50),
    ("91269", "2026-12-03"): (-1338350.40, 17776855, 17923395, -146540, -19508794.07, 393588.67),
    ("91404", "2026-12-03"): (-3783406.00, 12816285, 12921160, -104875, -16852050.48, 252359.48),
    ("91269", "2026-12-04"): (-1334295.48, 17929740, 18046125, -116385, -19537625.48, 273590.00),
    ("91404", "2026-12-04"): (-6648235.38, 9993460, 10058545, -65085, -16888005.38, 246310.00),
    ("91269", "2026-12-07"): (-2063031.93, 16941520, 17054005, -112485, -19472112.29, 467560.36),
    ("91404", "2026-12-07"): (-4157175.77, 9920335, 9990320, -69985, -14383105.38, 305594.61),
}
# Date-close balances (must NOT appear in the rendered tab after v1.3.83).
DATE_CLOSE_1382 = {
    "91269": ["71,707.93", "91,201.07", "90,629.90", "87,898.57", "157,067.03"],
    "91404": ["83,512.48", "115,719.15", "1,060,077.12", "3,181,539.33", "3,454,563.77"],
}
# Ledger-card day changes: statement Total vs previous statement Total.
LEDGER_CHANGE_1383 = {
    ("91269", "2026-12-04"): ("+4,054.92", "0.30%"),
    ("91404", "2026-12-04"): ("−2,864,829.38", "75.72%"),
    ("91269", "2026-12-07"): ("−728,736.45", "54.62%"),
    ("91404", "2026-12-07"): ("+2,491,059.61", "37.47%"),
}
# Futures table, 7 Dec: (contract, quantity, current rate,
# previous-day closing, difference) — as rendered.
FUTURES_1383_7DEC = {
    "91269": [("MARI-DEC", "-500", "707.98", "723.65", "−15.67"),
              ("NRL-DEC", "-9,500", "447.41", "454.84", "−7.43"),
              ("OGDC-DECB", "-5,000", "298.30", "309.00", "−10.70"),
              ("PPL-DECC", "-11,500", "211.27", "219.90", "−8.63"),
              ("PRL-DEC", "-37,000", "79.78", "80.31", "−0.53"),
              ("PSO-DECB", "-11,000", "354.63", "355.79", "−1.16"),
              ("SAZEW-DECB", "-500", "1,419.91", "1,435.46", "−15.55"),
              ("THCCL-DECB", "-13,000", "74.29", "75.00", "−0.71")],
    "91404": [("DGKC-DECB", "-5,000", "199.34", "198.46", "+0.88"),
              ("FCCL-DEC", "-24,000", "58.73", "58.63", "+0.10"),
              ("NRL-DEC", "-5,500", "447.41", "454.84", "−7.43"),
              ("PSO-DECB", "-10,500", "354.63", "355.79", "−1.16"),
              ("THCCL-DECB", "-5,000", "74.29", "75.00", "−0.71"),
              ("TRG-DEC", "-19,000", "54.12", "55.09", "−0.97")],
}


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


def _render_tab(account, date, tmp_path):
    """Render the tab in node with the REAL helpers from app.js, the REAL
    baked data file and the REAL renderer; returns the HTML string."""
    app = (STATIC / "app.js").read_text()
    helpers = "\n".join(_extract_fn(app, n) for n in
                        ("fmtNum", "fmtInt", "fmtDate", "escapeHtml",
                         "pnlClass", "plural1339"))
    data_js = (STATIC / "brokerStatementsData1382.js").read_text()
    renderer_js = (STATIC / "brokerStatement1382.js").read_text()
    script = tmp_path / "render_broker_statement.js"
    script.write_text(
        helpers + "\n" + data_js + "\n" + renderer_js
        + f"\nbrokerStmt1382['{account}'].date='{date}';\n"
        + f"console.log(renderBrokerStatement1382('{account}'));\n")
    proc = subprocess.run(["node", str(script)], cwd=REPO,
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _section(html, title):
    i = html.index(title)
    j = html.index("</section>", i)
    return html[i:j]


def test_ledger_card_shows_statement_total_not_date_close(tmp_path):
    for (acct, date), (chg, pct) in LEDGER_CHANGE_1383.items():
        total = HISTORY_1383[(acct, date)][0]
        html = _render_tab(acct, date, tmp_path)
        assert f"Rs {abs(total):,.2f} Cr" in html, (acct, date)
        assert chg in html and pct in html, (acct, date)
        for close in DATE_CLOSE_1382[acct]:
            assert close not in html, (acct, date, close)
    html = _render_tab("91269", "2026-12-07", tmp_path)
    assert "Ledger balance — close of" not in html
    assert "T+1 settlement" not in html
    assert "Statement Total as printed — the actual credit / debit balance" in html


def test_history_table_seven_columns(tmp_path):
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        hist = _section(html, "Daily History")
        headers = re.findall(r"<th[^>]*>([^<]+)</th>", hist)
        assert headers == ["Date", "Ledger Balance (Rs)", "CDC Balance (Rs)",
                           "Futures Outstanding (Rs)",
                           "CDC − Futures Difference (Rs)",
                           "Equity Position (Rs)", "Profit Withheld (Rs)"], acct
        for date in ("2026-12-04", "2026-12-07"):
            total, cdc, fut, diff, equity, withheld = HISTORY_1383[(acct, date)]
            row = next(r for r in hist.split("<tr>") if f"'{date}'" in r)
            expect = [f"Rs {abs(total):,.2f} Cr", f"{cdc:,.2f}", f"{fut:,.2f}",
                      f"{diff:,.2f}", f"{equity:,.2f}", f"{withheld:,.2f}"]
            pos = -1
            for value in expect:
                nxt = row.index(value, pos + 1)
                assert nxt > pos, (acct, date, value)
                pos = nxt


def test_holdings_table_has_no_company_names(tmp_path):
    shipped = _load_data_file()
    companies = {h["c"] for a in shipped.values()
                 for d in a["dates"] for h in d["holdings"]}
    assert len(companies) > 10
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        hold = _section(html, "CDC Holdings")
        headers = re.findall(r"<th[^>]*>([^<]+)</th>", hold)
        assert headers == ["Symbol", "Quantity", "Avg Rate (Rs)", "Cost (Rs)",
                           "Closing (Rs)", "Market Value (Rs)", "M2M P/L (Rs)"], acct
        assert "<th>Company</th>" not in hold
        for name in companies:
            assert name not in html, (acct, name)


def test_futures_table_five_columns(tmp_path):
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        fut = _section(html, "Futures (Hedge)")
        headers = re.findall(r"<th[^>]*>([^<]+)</th>", fut)
        assert headers == ["Contract", "Quantity", "Current Rate (Rs)",
                           "Previous Day Closing (Rs)", "Difference (Rs)"], acct
        for removed in ("Avg Rate", "Outstanding Amt", "P/L (Rs)", "Hedge diff"):
            assert removed not in fut, (acct, removed)
        rows = [r for r in fut.split("<tr>") if "<b>" in r and "Total" not in r]
        assert len(rows) == len(FUTURES_1383_7DEC[acct]), acct
        for (ct, qty, cur, prev, diff), row in zip(FUTURES_1383_7DEC[acct], rows):
            assert f">{ct}<" in row, (acct, ct)
            for value in (qty, cur, prev, diff):
                assert value in row, (acct, ct, value)
        total_qty = "-88,000" if acct == "91269" else "-69,000"
        assert (f"<td><b>Total</b></td><td class=\"num\"><b>{total_qty}</b></td>"
                "<td class=\"num\"></td><td class=\"num\"></td>"
                "<td class=\"num\"></td>") in fut, acct
    # 1 Dec has no previous statement: both rate columns show Not available.
    html = _render_tab("91269", "2026-12-01", tmp_path)
    fut = _section(html, "Futures (Hedge)")
    assert fut.count("Not available") == 16


def test_cdc_minus_futures_readds():
    recs = _records()
    for (acct, date), (total, cdc, fut, diff, equity, withheld) in HISTORY_1383.items():
        r = recs[(acct, date)]
        assert r["ledger_total"]["balance_signed"] == total, (acct, date)
        assert r["holdings_total"]["market_value"] == cdc, (acct, date)
        assert r["futures_total"]["outstanding"] == fut, (acct, date)
        assert r["holdings_total"]["market_value"] - r["futures_total"]["outstanding"] == diff, (acct, date)
        assert r["footer"]["net_worth"] == equity, (acct, date)
        assert r["footer"]["profit_withheld"] == withheld, (acct, date)
