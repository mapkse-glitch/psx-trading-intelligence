"""Broker Statement tab (v1.3.82, revised v1.3.83, revised v1.3.84): verified Sherman
Securities statement dataset, per-date figures for both accounts, tab
wiring, version pins. v1.3.83: the ledger card shows the statement Total as
printed (the date-close figure is gone), Daily History has the 7 specified
columns, the holdings table is symbol-only, and the futures table is the
5-column Current / Previous / Difference layout. v1.3.84: the account-page
commission banner is removed, the Margin Excess card is gone, Withdrawals
moves below Daily History, the futures table gains a Difference Amount
column (Difference x Quantity) with a total, the holdings table is the
5-column Closing Ready / Closing Future / Difference layout, the Abnormal
Behaviour intro paragraph is removed, and the tab's tables use compact
scoped styling."""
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
    for fragment in ("Ledger balance", "Total equity position",
                     "Futures outstanding", "Hedge difference",
                     "Profit withheld", "Net Worth",
                     "CDC Holdings", "Futures (Hedge)", "Withdrawals",
                     "Daily History", "Fully hedged",
                     "records-filters1379", "broker-stmt1384",
                     "CDC Balance", "Futures Outstanding",
                     "CDC − Futures Difference", "Equity Position",
                     "Current Rate", "Previous Day Closing", "Difference (Rs)",
                     "Difference Amount (Rs)",
                     "Closing Ready (Rs)", "Closing Future (Rs)"):
        assert fragment in js, fragment
    assert "Margin excess" not in js
    assert "Net Worth (as printed)" not in js
    assert "Net worth (as printed)" not in js
    index = (STATIC / "index.html").read_text()
    assert '<script src="/brokerStatementsData1382.js?v=1.3.86"></script>' in index
    assert '<script src="/brokerStatement1382.js?v=1.3.174"></script>' in index


def test_version_bump_1386():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.174"') == 6
    assert '"1.3.83"' not in main
    assert '"1.3.84"' not in main
    assert '"1.3.85"' not in main
    assert 'psx-build-version" content="1.3.174' in html
    assert "Trading workspace · v1.3.174" in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.174" />' in html
    assert '<script src="/app.js?v=1.3.174"></script>' in html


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
# Holdings table, 7 Dec (v1.3.84): (symbol, quantity, closing ready,
# closing future, difference) — as rendered. Ready closes are the
# holdings' Closing; futures closes are the matched contract's close.
HOLDINGS_1384_7DEC = {
    "91269": [("MARI", "500", "703.73", "707.98", "−4.25"),
              ("NRL", "9,500", "444.46", "447.41", "−2.95"),
              ("OGDC", "5,000", "296.62", "298.30", "−1.68"),
              ("PPL", "11,500", "210.23", "211.27", "−1.04"),
              ("PRL", "37,000", "79.28", "79.78", "−0.50"),
              ("PSO", "11,000", "352.03", "354.63", "−2.60"),
              ("SAZEW", "500", "1,408.62", "1,419.91", "−11.29"),
              ("THCCL", "13,000", "73.58", "74.29", "−0.71")],
    "91404": [("DGKC", "5,000", "197.95", "199.34", "−1.39"),
              ("FCCL", "24,000", "58.35", "58.73", "−0.38"),
              ("NRL", "5,500", "444.46", "447.41", "−2.95"),
              ("PSO", "10,500", "352.03", "354.63", "−2.60"),
              ("THCCL", "5,000", "73.58", "74.29", "−0.71"),
              ("TRG", "19,000", "53.76", "54.12", "−0.36")],
}
# Futures table, 7 Dec (v1.3.84): (contract, quantity, current rate,
# previous-day closing, difference, difference amount = difference x
# quantity using the displayed signed quantity). Totals: 91269 +280,540,
# 91404 +68,225 — equal in magnitude and opposite in sign to the
# broker confirmation's 7 Dec F-Mtm total for 91404 (−68,225), because
# the broker's F-Mtm is (previous − current) x signed quantity.
FUTURES_1384_7DEC = {
    "91269": [("MARI-DEC", "-500", "707.98", "723.65", "−15.67", "7,835.00"),
              ("NRL-DEC", "-9,500", "447.41", "454.84", "−7.43", "70,585.00"),
              ("OGDC-DECB", "-5,000", "298.30", "309.00", "−10.70", "53,500.00"),
              ("PPL-DECC", "-11,500", "211.27", "219.90", "−8.63", "99,245.00"),
              ("PRL-DEC", "-37,000", "79.78", "80.31", "−0.53", "19,610.00"),
              ("PSO-DECB", "-11,000", "354.63", "355.79", "−1.16", "12,760.00"),
              ("SAZEW-DECB", "-500", "1,419.91", "1,435.46", "−15.55", "7,775.00"),
              ("THCCL-DECB", "-13,000", "74.29", "75.00", "−0.71", "9,230.00")],
    "91404": [("DGKC-DECB", "-5,000", "199.34", "198.46", "+0.88", "-4,400.00"),
              ("FCCL-DEC", "-24,000", "58.73", "58.63", "+0.10", "-2,400.00"),
              ("NRL-DEC", "-5,500", "447.41", "454.84", "−7.43", "40,865.00"),
              ("PSO-DECB", "-10,500", "354.63", "355.79", "−1.16", "12,180.00"),
              ("THCCL-DECB", "-5,000", "74.29", "75.00", "−0.71", "3,550.00"),
              ("TRG-DEC", "-19,000", "54.12", "55.09", "−0.97", "18,430.00")],
}
FUTURES_1384_7DEC_TOTAL = {"91269": ("-88,000", "280,540.00"),
                           "91404": ("-69,000", "68,225.00")}
# 1 Dec has no previous statement: Previous Day Closing, Difference and
# Difference Amount all show N/A — 3 per contract, plus 1 in
# the totals row for the Difference Amount total.
FUTURES_1384_1DEC_NA = {"91269": 25, "91404": 22}
# v1.3.86: Profit Withheld and Net Worth cards show the previous
# statement date's value and the difference (Rs + %), same convention
# as the ledger card. Tuples: (previous value, difference, difference %)
# as rendered — the difference sign is U+2212 for negatives.
WITHHELD_1386 = {
    ("91269", "2026-12-02"): ("258,056.51", "+18,835.99", "7.30%"),
    ("91269", "2026-12-03"): ("276,892.50", "+116,696.17", "42.14%"),
    ("91269", "2026-12-04"): ("393,588.67", "−119,998.67", "30.49%"),
    ("91269", "2026-12-07"): ("273,590.00", "+193,970.36", "70.90%"),
    ("91404", "2026-12-02"): ("198,467.12", "+9,195.38", "4.63%"),
    ("91404", "2026-12-03"): ("207,662.50", "+44,696.98", "21.52%"),
    ("91404", "2026-12-04"): ("252,359.48", "−6,049.48", "2.40%"),
    ("91404", "2026-12-07"): ("246,310.00", "+59,284.61", "24.07%"),
}
# Net Worth card display: the broker prints net worth negative, but it
# is a plus position, so the figure and the previous-day figure show
# the absolute value (no minus) and the difference is displayed
# current minus displayed previous (sign flips vs the printed-negative
# difference). Tuples: (current, previous, difference, difference %
# with sign, difference class) as rendered — the difference sign is
# U+2212 for negatives, the class is pos (green #03D815) when the
# displayed figure increased and neg (red #F63131) when it decreased.
NETWORTH_DISPLAY = {
    ("91269", "2026-12-02"): ("19,513,154.07", "19,513,014.08", "+139.99", "+0.00%", "pos"),
    ("91269", "2026-12-03"): ("19,508,794.07", "19,513,154.07", "−4,360.00", "−0.02%", "neg"),
    ("91269", "2026-12-04"): ("19,537,625.48", "19,508,794.07", "+28,831.41", "+0.15%", "pos"),
    ("91269", "2026-12-07"): ("19,472,112.29", "19,537,625.48", "−65,513.19", "−0.34%", "neg"),
    ("91404", "2026-12-02"): ("16,848,888.40", "16,852,028.11", "−3,139.71", "−0.02%", "neg"),
    ("91404", "2026-12-03"): ("16,852,050.48", "16,848,888.40", "+3,162.08", "+0.02%", "pos"),
    ("91404", "2026-12-04"): ("16,888,005.38", "16,852,050.48", "+35,954.90", "+0.21%", "pos"),
    ("91404", "2026-12-07"): ("14,383,105.38", "16,888,005.38", "−2,504,900.00", "−14.83%", "neg"),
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


def test_ledger_card_actual_balance_after_dfc_demand(tmp_path):
    """v1.3.94: the Ledger Balance card's main figure is the ACTUAL
    balance — statement Total with the next-day DFC DEMAND narration
    removed (Muhammad: the Total is not the actual credit balance;
    91269 on 8 Dec is Rs 490,957.28 Cr after DFC Demand, not
    Rs 1,698,705.78 Cr). The statement Total as printed and the DFC
    Demand amount sit below the main figure. Credit green, debit red."""
    # (actual figure, class, statement total, DFC demand) per baked date
    cases = {
        ("91269", "2026-12-01"): ("Rs 71,707.93 Dr", "neg",
                                  "Rs 1,176,012.57 Cr", "1,247,720.50"),
        ("91269", "2026-12-04"): ("Rs 86,574.98 Cr", "pos",
                                  "Rs 1,334,295.48 Cr", "1,247,720.50"),
        ("91269", "2026-12-07"): ("Rs 859,213.93 Cr", "pos",
                                  "Rs 2,063,031.93 Cr", "1,203,818.00"),
        ("91404", "2026-12-01"): ("Rs 83,994.01 Dr", "neg",
                                  "Rs 945,085.99 Cr", "1,029,080.00"),
        ("91404", "2026-12-07"): ("Rs 3,454,563.77 Cr", "pos",
                                  "Rs 4,157,175.77 Cr", "702,612.00"),
    }
    for (acct, date), (actual, cls, total, dfc) in cases.items():
        html = _render_tab(acct, date, tmp_path)
        card = _kpi_card(html, "Ledger balance")
        assert f'<div class="kpi-value {cls}">{actual}</div>' in card, (acct, date)
        assert f'Statement Total as printed: <span class="{"pos" if total.endswith(" Cr") else "neg"}">{total}</span>' in card, (acct, date)
        assert f"DFC Demand: Rs {dfc}" in card, (acct, date)
        # Actual figure comes before the statement Total below it.
        assert card.index(actual) < card.index(total), (acct, date)
    html = _render_tab("91269", "2026-12-07", tmp_path)
    assert "Ledger balance — close of" not in html
    assert "the actual credit / debit balance" not in html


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
            # Equity Position is the printed net worth shown as a plus
            # position: absolute value, no minus, green (pos).
            expect = [f"Rs {abs(total):,.2f} Cr", f"{cdc:,.2f}", f"{fut:,.2f}",
                      f"{diff:,.2f}", f"{abs(equity):,.2f}", f"{withheld:,.2f}"]
            assert f"{equity:,.2f}" not in row, (acct, date)
            assert f'<td class="num pos">{abs(equity):,.2f}</td>' in row, (acct, date)
            pos = -1
            for value in expect:
                nxt = row.index(value, pos + 1)
                assert nxt > pos, (acct, date, value)
                pos = nxt


def test_holdings_table_five_columns_no_company_names(tmp_path):
    shipped = _load_data_file()
    companies = {h["c"] for a in shipped.values()
                 for d in a["dates"] for h in d["holdings"]}
    assert len(companies) > 10
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        hold = _section(html, "CDC Holdings")
        headers = re.findall(r"<th[^>]*>([^<]+)</th>", hold)
        assert headers == ["Symbol", "Quantity", "Closing Ready (Rs)",
                           "Closing Future (Rs)", "Difference (Rs)"], acct
        assert "<th>Company</th>" not in hold
        for removed in ("Avg Rate", "Cost (Rs)", "Market Value (Rs)",
                        "M2M P/L (Rs)"):
            assert removed not in hold, (acct, removed)
        rows = [r for r in hold.split("<tr>") if "<b>" in r and "Total" not in r]
        assert len(rows) == len(HOLDINGS_1384_7DEC[acct]), acct
        for (sym, qty, ready, fut, diff), row in zip(HOLDINGS_1384_7DEC[acct], rows):
            assert f">{sym}<" in row, (acct, sym)
            for value in (qty, ready, fut, diff):
                assert value in row, (acct, sym, value)
        total_qty = "88,000" if acct == "91269" else "69,000"
        assert (f"<td><b>Total</b></td><td class=\"num\"><b>{total_qty}</b></td>"
                "<td class=\"num\"></td><td class=\"num\"></td>"
                "<td class=\"num\"></td>") in hold, acct
        for name in companies:
            assert name not in html, (acct, name)


def test_futures_table_six_columns_with_difference_amount(tmp_path):
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        fut = _section(html, "Futures (Hedge)")
        headers = re.findall(r"<th[^>]*>([^<]+)</th>", fut)
        assert headers == ["Contract", "Quantity", "Current Rate (Rs)",
                           "Previous Day Closing (Rs)", "Difference (Rs)",
                           "Difference Amount (Rs)"], acct
        for removed in ("Avg Rate", "Outstanding Amt", "P/L (Rs)", "Hedge diff"):
            assert removed not in fut, (acct, removed)
        rows = [r for r in fut.split("<tr>") if "<b>" in r and "Total" not in r]
        assert len(rows) == len(FUTURES_1384_7DEC[acct]), acct
        for (ct, qty, cur, prev, diff, amt), row in zip(FUTURES_1384_7DEC[acct], rows):
            assert f">{ct}<" in row, (acct, ct)
            for value in (qty, cur, prev, diff, amt):
                assert value in row, (acct, ct, value)
        total_qty, total_amt = FUTURES_1384_7DEC_TOTAL[acct]
        assert (f"<td><b>Total</b></td><td class=\"num\"><b>{total_qty}</b></td>"
                "<td class=\"num\"></td><td class=\"num\"></td>"
                "<td class=\"num\"></td>"
                f"<td class=\"num\"><b>{total_amt}</b></td>") in fut, acct
    # 1 Dec has no previous statement: Previous Day Closing, Difference
    # and Difference Amount all show N/A (3 per contract,
    # plus 1 in the totals row).
    for acct, count in FUTURES_1384_1DEC_NA.items():
        html = _render_tab(acct, "2026-12-01", tmp_path)
        fut = _section(html, "Futures (Hedge)")
        assert fut.count("N/A") == count, acct


def test_margin_excess_card_removed_and_section_order(tmp_path):
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        assert "Margin excess" not in html, acct
        assert "margin_excess" not in html, acct
        assert "Net Worth" in html, acct
        assert "broker-stmt1384" in html, acct
        assert html.index("Daily History") < html.index("Withdrawals — all dates"), acct
        assert len(re.findall(r"kpi-box", html)) == 8, acct
    css = (STATIC / "styles.css").read_text()
    assert ".broker-stmt1384 .data-table th" in css
    assert ".broker-stmt1384 .data-table td" in css


def _kpi_card(html, label_start):
    """The rendered line of the KPI card whose label starts with label_start."""
    for line in html.splitlines():
        if f'<div class="kpi-label">{label_start}' in line:
            return line
    raise AssertionError(f"no KPI card starting {label_start}")


def _render_tab_with_data(data, account, date, tmp_path):
    """Render the tab in node with a modified copy of the baked data."""
    app = (STATIC / "app.js").read_text()
    helpers = "\n".join(_extract_fn(app, n) for n in
                        ("fmtNum", "fmtInt", "fmtDate", "escapeHtml",
                         "pnlClass", "plural1339"))
    data_js = "const BROKER_STATEMENTS_1382=" + json.dumps(data) + ";"
    renderer_js = (STATIC / "brokerStatement1382.js").read_text()
    script = tmp_path / "render_broker_statement_modified.js"
    script.write_text(
        helpers + "\n" + data_js + "\n" + renderer_js
        + f"\nbrokerStmt1382['{account}'].date='{date}';\n"
        + f"console.log(renderBrokerStatement1382('{account}'));\n")
    proc = subprocess.run(["node", str(script)], cwd=REPO,
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def test_eight_kpi_cards_in_order_no_cost_no_m2m(tmp_path):
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-07", tmp_path)
        assert len(re.findall(r"kpi-box", html)) == 8, acct
        labels = re.findall(r'<div class="kpi-label">([^<]+)</div>', html)
        assert labels == ["Net Worth",
                          "Ledger balance — 7 Dec 2026",
                          "Total equity position (holdings market value)",
                          "Futures outstanding",
                          "Hedge difference",
                          "H Difference Amount",
                          "Profit withheld",
                          "DFC Demand"], acct
        assert "CDC cost" not in html, acct
        assert "Day M2M" not in html, acct


def test_ledger_card_green_for_credit_red_for_debit(tmp_path):
    # Colour follows the ACTUAL balance (Total minus DFC Demand):
    # 1 Dec is a debit on both accounts once DFC Demand is removed,
    # so those cards are red; the other baked dates are credit, green.
    for acct in ("91269", "91404"):
        for date in ("2026-12-01", "2026-12-02", "2026-12-03",
                     "2026-12-04", "2026-12-07"):
            html = _render_tab(acct, date, tmp_path)
            card = _kpi_card(html, "Ledger balance")
            want = "neg" if date == "2026-12-01" else "pos"
            other = "pos" if want == "neg" else "neg"
            assert f'class="kpi-value {want}"' in card, (acct, date)
            assert f'class="kpi-value {other}"' not in card, (acct, date)
    # Synthetic Dr balance: the same data with the 7 Dec 91269
    # ledger_total flipped to a positive (Dr) value and no DFC Demand
    # narration — the card must go red (neg), reading as a Dr balance.
    data = _load_data_file()
    last = data["91269"]["dates"][-1]
    assert last["date"] == "2026-12-07"
    last["ledger_total"] = 123456.78
    last["ledger_total_side"] = "Dr"
    last["next_day"] = []
    html = _render_tab_with_data(data, "91269", "2026-12-07", tmp_path)
    card = _kpi_card(html, "Ledger balance")
    assert 'class="kpi-value neg"' in card
    assert 'class="kpi-value pos"' not in card
    assert "Rs 123,456.78 Dr" in card


def test_withheld_and_networth_cards_show_previous_and_difference(tmp_path):
    for (acct, date), (prev, diff, pct) in WITHHELD_1386.items():
        html = _render_tab(acct, date, tmp_path)
        card = _kpi_card(html, "Profit withheld")
        assert f"Previous day: {prev}" in card, (acct, date)
        assert f"Rs {diff}" in card, (acct, date)
        assert pct in card, (acct, date)
    for (acct, date), (cur, prev, diff, pct, cls) in NETWORTH_DISPLAY.items():
        html = _render_tab(acct, date, tmp_path)
        card = _kpi_card(html, "Net Worth")
        # Figure itself green, no minus on figure or previous day.
        assert f'<div class="kpi-value pos">{cur}</div>' in card, (acct, date)
        assert f"Previous day: {prev}" in card, (acct, date)
        assert f"-{cur}" not in card and f"-{prev}" not in card, (acct, date)
        # Difference = displayed current - displayed previous, coloured
        # green on an increase, red on a decrease (% follows suit).
        assert f'<span class="{cls}">Rs {diff} ({pct})</span>' in card, (acct, date)
    # 1 Dec has no previous statement: no previous value and no
    # difference on either card.
    for acct in ("91269", "91404"):
        html = _render_tab(acct, "2026-12-01", tmp_path)
        for label in ("Profit withheld", "Net Worth"):
            card = _kpi_card(html, label)
            assert "Previous day: —" in card, (acct, label)
            assert "No previous statement" in card, (acct, label)


def test_commission_banner_removed_from_account_page():
    app = (STATIC / "app.js").read_text()
    # The banner that used to sit at the top of the account performance
    # pages (v1.3.83) is gone.
    assert "Some historical amounts were preserved because the original executions" not in app
    assert "See Data Checks &amp; Audit.</div>" not in app
    # The Overview account card keeps its own shorter notice (guard for
    # test_v1375_overview_mtd.py, which asserts it is still shown).
    assert "Commission review required; totals may include unverified historical charges." in app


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


def test_net_worth_first_card_plus_position_display(tmp_path):
    """Net Worth is the FIRST KPI card, labelled "Net Worth" (not "as
    printed"), figure green with no minus, previous day with no minus,
    difference green on an increase / red on a decrease. Display only:
    the stored net_worth stays negative as printed."""
    shipped = _load_data_file()
    for acct in ("91269", "91404"):
        assert all(d["net_worth"] < 0 for d in shipped[acct]["dates"]), acct
    # Worked examples, 7 Dec: both displayed figures fell vs the
    # previous statement, so both differences are red (neg).
    worked = {
        "91269": ("19,472,112.29", "19,537,625.48", "−65,513.19", "−0.34%"),
        "91404": ("14,383,105.38", "16,888,005.38", "−2,504,900.00", "−14.83%"),
    }
    for acct, (cur, prev, diff, pct) in worked.items():
        html = _render_tab(acct, "2026-12-07", tmp_path)
        labels = re.findall(r'<div class="kpi-label">([^<]+)</div>', html)
        assert labels[0] == "Net Worth", acct
        assert "Net Worth (as printed)" not in html, acct
        card = _kpi_card(html, "Net Worth")
        assert f'<div class="kpi-value pos">{cur}</div>' in card, acct
        assert f"Previous day: {prev}" in card, acct
        assert f"-{cur}" not in html and f"-{prev}" not in html, acct
        assert f'<span class="neg">Rs {diff} ({pct})</span>' in card, acct
        # Daily History Equity Position column: same figure, no minus.
        hist = _section(html, "Daily History")
        assert f'<td class="num pos">{cur}</td>' in hist, acct
        assert f"-{cur}" not in hist, acct
    # 1 Dec has no previous statement; figure still green, no minus.
    first = {"91269": "19,513,014.08", "91404": "16,852,028.11"}
    for acct, cur in first.items():
        html = _render_tab(acct, "2026-12-01", tmp_path)
        card = _kpi_card(html, "Net Worth")
        assert f'<div class="kpi-value pos">{cur}</div>' in card, acct
        assert "Previous day: —" in card, acct
        assert "No previous statement" in card, acct
    # Constructed green-difference case: displayed current above
    # displayed previous (printed values -11,000,000 vs -10,000,000).
    data = _load_data_file()
    dates = data["91269"]["dates"]
    assert dates[-2]["date"] == "2026-12-04" and dates[-1]["date"] == "2026-12-07"
    dates[-2]["net_worth"] = -10000000.0
    dates[-1]["net_worth"] = -11000000.0
    html = _render_tab_with_data(data, "91269", "2026-12-07", tmp_path)
    card = _kpi_card(html, "Net Worth")
    assert '<div class="kpi-value pos">11,000,000.00</div>' in card
    assert "Previous day: 10,000,000.00" in card
    assert '<span class="pos">Rs +1,000,000.00 (+10.00%)</span>' in card


def test_withdrawals_deduped_across_statement_windows(tmp_path):
    """v1.3.91: each statement's ledger window re-lists the previous
    day's withdrawal, so the same cheque arrives in two statement
    records (live shape, 8 Dec 2026 ingest). The Withdrawals record
    must show each cheque exactly once, with the count and total to
    match."""
    import copy
    cases = {
        "91404": ({"date": "2026-12-07", "amount": 2500000.0,
                   "cheque": "193868181", "narration": "PAID TO 91404"},
                  {"date": "2026-12-08", "amount": 2500000.0,
                   "cheque": "193868187", "narration": "PAID TO 91404"},
                  "5,000,000.00"),
        "91269": ({"date": "2026-12-07", "amount": 75000.0,
                   "cheque": "11175600", "narration": "PAID TO 91269"},
                  {"date": "2026-12-08", "amount": 400000.0,
                   "cheque": "11175601", "narration": "PAID TO 91269"},
                  "475,000.00"),
    }
    for acct, (wd7, wd8, total) in cases.items():
        data = _load_data_file()
        dates = data[acct]["dates"]
        assert dates[-1]["date"] == "2026-12-07", acct
        dates[-1]["withdrawals"] = [dict(wd7)]
        nxt = copy.deepcopy(dates[-1])
        nxt["date"] = "2026-12-08"
        # The 8 Dec statement re-lists the 7 Dec cheque, then its own.
        nxt["withdrawals"] = [dict(wd7), dict(wd8)]
        dates.append(nxt)
        html = _render_tab_with_data(data, acct, "2026-12-08", tmp_path)
        sec = _section(html, "Withdrawals — all dates")
        assert sec.count(wd7["cheque"]) == 1, acct
        assert sec.count(wd8["cheque"]) == 1, acct
        assert "2 withdrawals" in sec, acct
        assert f"Total Rs {total}" in sec, acct


def test_broker_statement_tab_first_and_default():
    """v1.3.92: Broker Statement is the FIRST tab in both account
    pages and the tab an account page opens on."""
    app = (STATIC / "app.js").read_text()
    i = app.index("const tabs = [")
    first = app[i:app.index("];", i)]
    assert first.index('["broker_statement", "Broker Statement"]') < \
        first.index('["dashboard", "Dashboard"]')
    assert 'accTab: { "91404": "broker_statement", ' \
           '"91269": "broker_statement" }' in app
    # v1.3.168: stale "basis_change" tab state also falls back here
    assert 'state.accTab[accountId] !== "basis_change") ? state.accTab[accountId] : "broker_statement"' in app


def test_h_difference_card_shrink_green_grow_red(tmp_path):
    """v1.3.92: new H Difference card = CDC balance - futures
    outstanding (the Daily History CDC - Futures Difference), after
    Hedge Difference. v1.3.93: the figure (and previous day's) shows
    without the minus sign in the neutral colour — it is not a
    plus/minus figure; only the change line is coloured, green when
    the gap shrinks vs the previous statement, red when it grows."""
    # 7 Dec worked examples: 91269 gap 112,485 vs 4 Dec 116,385
    # (shrunk -> change green); 91404 gap 69,985 vs 4 Dec 65,085
    # (grew -> change red).
    cases = {
        "91269": ("112,485.00", "116,385.00", "pos"),
        "91404": ("69,985.00", "65,085.00", "neg"),
    }
    for acct, (cur, prev, cls) in cases.items():
        html = _render_tab(acct, "2026-12-07", tmp_path)
        labels = re.findall(r'<div class="kpi-label">([^<]+)</div>', html)
        assert labels == [
            "Net Worth",
            "Ledger balance — 7 Dec 2026",
            "Total equity position (holdings market value)",
            "Futures outstanding",
            "Hedge difference",
            "H Difference Amount",
            "Profit withheld",
            "DFC Demand",
        ], acct
        card = _kpi_card(html, "H Difference Amount")
        assert f'<div class="kpi-value">{cur}</div>' in card, acct
        assert f"-{cur}" not in card and f"-{prev}" not in card, acct
        assert f"Previous day: {prev}" in card, acct
        assert f'<span class="{cls}">Rs ' in card, acct
        assert "CDC balance − Futures outstanding" in card, acct
    # 1 Dec: no previous statement -> neutral figure, no comparison.
    html = _render_tab("91269", "2026-12-01", tmp_path)
    card = _kpi_card(html, "H Difference Amount")
    assert '<div class="kpi-value">142,320.00</div>' in card
    assert "Previous day: —" in card
    assert "No previous statement" in card


def test_daily_history_newest_date_first(tmp_path):
    """v1.3.92: Daily History rows run newest statement date first."""
    html = _render_tab("91269", "2026-12-07", tmp_path)
    hist = _section(html, "Daily History")
    order = re.findall(r"brokerStmtDate1382\('91269','([\d-]+)'\)", hist)
    assert order == ["2026-12-07", "2026-12-04", "2026-12-03",
                     "2026-12-02", "2026-12-01"]


def test_dfc_demand_card_previous_day_change(tmp_path):
    """v1.3.98: eighth KPI card, DFC Demand only — figure, previous day,
    and increase/decrease in Rs and %."""
    # 7 Dec baked examples: 91269 demand fell 1,247,720.50 -> 1,203,818.00
    # (red); 91404 unchanged at 702,612.00 (neutral).
    html = _render_tab("91269", "2026-12-07", tmp_path)
    card = _kpi_card(html, "DFC Demand")
    assert '<div class="kpi-value">1,203,818.00</div>' in card
    assert "Previous day: 1,247,720.50" in card
    assert '<span class="neg">Rs −43,902.50 (−3.52%)</span>' in card
    html = _render_tab("91404", "2026-12-07", tmp_path)
    card = _kpi_card(html, "DFC Demand")
    assert '<div class="kpi-value">702,612.00</div>' in card
    assert "Previous day: 702,612.00" in card
    assert "Rs 0.00 (0.00%)" in card
    # First date: no previous statement.
    html = _render_tab("91269", "2026-12-01", tmp_path)
    card = _kpi_card(html, "DFC Demand")
    assert '<div class="kpi-value">1,247,720.50</div>' in card
    assert "Previous day: —" in card
    assert "No previous statement" in card
