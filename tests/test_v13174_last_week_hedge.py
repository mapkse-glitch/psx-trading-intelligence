"""v1.3.174: futures' last week hedge rule (Muhammad, 22 Dec 2026).

In the last week, new next-month trades are hedged through ready +
current month, so per symbol: ready quantity + current-month futures
(signed) + next-month futures (signed) = 0. Example 91269 DGKC
21 Dec 2026: ready buy 3,500 + December buy 5,000 + January -8,500
= 0. Root cause of the false mismatch: Sherman FLOATING POSITION
prints the FT1 group (January) BEFORE the FT3 group (December) and
the parser only read FT3, dropping the whole January leg; a symbol
with futures but no ready inventory (91404 PPL: December +30,000,
January -30,000) also lost its symbol mapping.
"""
from pathlib import Path

from psx_app.parsers.broker_statement_parser import (
    normalize_statement_text, parse_statement_text, validation_errors)

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"


def _fmt(v):
    return f"{v:,.2f}"


def _statement(holdings, groups, confirmations, subtotal_qty_delta=0):
    """Synthetic Sherman statement. holdings: (sym, company, qty, avg,
    close); groups: [(marker, [(contract_name, qty, avg, close)])]
    in printed order, each with its own subtotal line;
    confirmations: (company, contract_code)."""
    inv_lines, tot_qty, tot_cost, tot_mv = [], 0, 0.0, 0.0
    for sym, comp, qty, avg, close in holdings:
        cost, mv = qty * avg, qty * close
        tot_qty += qty
        tot_cost += cost
        tot_mv += mv
        inv_lines.append(
            f"{sym} {comp} 0 {qty:,} {_fmt(avg)} {cost:,.0f} "
            f"{_fmt(close)} {mv:,.0f} {mv - cost:,.0f}")
    fut_lines = []
    for marker, rows in groups:
        g_qty, g_out, g_pl = 0, 0.0, 0.0
        for name, qty, avg, close in rows:
            outstanding = qty * close
            pl = qty * (close - avg)
            g_qty += abs(qty)
            g_out += abs(outstanding)
            g_pl += pl
            fut_lines.append(
                f"{name} {marker} {qty:,} {_fmt(outstanding)} "
                f"{_fmt(avg)} {_fmt(close)} {_fmt(pl)}")
        fut_lines.append(
            f"{marker} {g_qty + subtotal_qty_delta:,} "
            f"{_fmt(g_out)} {_fmt(g_pl)}")
        subtotal_qty_delta = 0
    ledger = -900.0
    lines = [
        "SHERMAN SECURITIES (PRIVATE) LIMITED",
        "Date : 21-12-2026",
        "91269-ASMA CDC ID : 18038",
        "STATEMENT OF ACCOUNT",
        "Opening Balance 1,000.00 -1,000.00 Cr",
        "GV1 21-12-26 TEST ENTRY 100.00 -900.00 Cr",
        "Total: 100.00 1,000.00 -900.00 Cr",
        "CLIENT CONFIRMATION",
        *[f"{comp}  {code}" for comp, code in confirmations],
        "INVENTORY POSITION",
        *inv_lines,
        f"Total : {tot_qty:,} {tot_mv:,.0f} {tot_cost:,.0f} "
        f"{tot_mv - tot_cost:,.0f}",
        "FLOATING POSITION",
        *fut_lines,
        f"Ledger Balance : {_fmt(ledger)}",
        f"CDC Balance : {_fmt(tot_mv)}",
        "Profit Withheld Amount : 0.00",
        f"Net Worth of Client : {_fmt(ledger - tot_mv)}",
        f"Margin Excess : {_fmt(ledger - tot_mv)}",
    ]
    return "\n".join(lines)


HOLDINGS = [
    ("DGKC", "D. G. KHAN CEMENT CO. LIMITED", 3500, 190.0, 191.0),
    ("SAZEW", "SAZGAR ENGINEERING WORKS LTD.", 500, 1250.0, 1260.0),
]
# FT1 (January) printed BEFORE FT3 (December), as on 21 Dec 2026.
GROUPS = [
    ("FT1", [
        ("D. G. KHAN CEMENT CO. LIMITED (JAN)", -8500, 193.63, 193.63),
        ("PAK PETROLEUM LTD. (JAN)", -30000, 201.58, 201.58),
        ("SAZGAR ENGINEERING WORKS LTD.-JANUARY", -1000, 1266.2, 1266.2),
    ]),
    ("FT3", [
        ("DG KHAN CEMENT COMPANY LIMITED DEC B", 5000, 191.45, 191.45),
        ("PAKISTAN PETROLEUM LIMITED DEC C", 30000, 199.35, 199.35),
        ("SAZGAR ENGINEERING WORKS LTD.-DECEMBER", 500, 1261.0, 1261.0),
    ]),
]
# Bare-company confirmation listed first: the exact month heading
# must still win for the January contract code.
CONFIRMATIONS = [
    ("D. G. KHAN CEMENT CO. LIMITED", "DGKC"),
    ("D. G. KHAN CEMENT CO. LIMITED (JAN)", "DGKC-JAN"),
    ("DG KHAN CEMENT COMPANY LIMITED DEC B", "DGKC-DECB"),
    ("PAK PETROLEUM LTD. (JAN)", "PPL-JAN"),
    ("PAKISTAN PETROLEUM LIMITED DEC C", "PPL-DECC"),
    ("SAZGAR ENGINEERING WORKS LTD.-JANUARY", "SAZEW-JAN"),
    ("SAZGAR ENGINEERING WORKS LTD.-DECEMBER", "SAZEW-DECB"),
]


def test_last_week_ready_plus_dec_plus_jan_nets_zero():
    rec = parse_statement_text(_statement(HOLDINGS, GROUPS, CONFIRMATIONS))
    assert validation_errors(rec) == []
    assert not [v for v in rec["validation"]
                if v.get("severity") == "warning" and not v["ok"]]
    by_contract = {f["contract"]: f for f in rec["futures"]}
    assert set(by_contract) == {"DGKC-JAN", "PPL-JAN", "SAZEW-JAN",
                                "DGKC-DECB", "PPL-DECC", "SAZEW-DECB"}
    # Muhammad's example: 3,500 ready + 5,000 Dec - 8,500 Jan = 0.
    assert by_contract["DGKC-JAN"]["qty"] == -8500
    assert by_contract["DGKC-DECB"]["qty"] == 5000
    assert by_contract["DGKC-JAN"]["hedge_diff_qty"] == 0
    # No ready PPL: 0 + 30,000 Dec - 30,000 Jan = 0, symbol kept.
    assert by_contract["PPL-DECC"]["inventory_symbol"] == "PPL"
    assert by_contract["PPL-JAN"]["inventory_symbol"] == "PPL"
    assert by_contract["PPL-JAN"]["hedge_diff_qty"] == 0
    # -JANUARY name form maps too: 500 + 500 - 1,000 = 0.
    assert by_contract["SAZEW-JAN"]["inventory_symbol"] == "SAZEW"
    assert by_contract["SAZEW-JAN"]["hedge_diff_qty"] == 0
    assert rec["hedge"] == {"inventory_qty": 4000,
                            "futures_short_qty": 39500,
                            "diff_qty": 0, "per_symbol_ok": True}
    # Combined futures total = FT1 + FT3 subtotals.
    assert rec["futures_total"]["qty"] == 75000
    expect_out = (8500 * 193.63 + 30000 * 201.58 + 1000 * 1266.2
                  + 5000 * 191.45 + 30000 * 199.35 + 500 * 1261.0)
    assert abs(rec["futures_total"]["outstanding"] - expect_out) < 0.01
    assert sum(f["qty"] for f in rec["futures"]) == -4000


def test_genuine_mismatch_still_warns_not_rejects():
    groups = [("FT1", [("D. G. KHAN CEMENT CO. LIMITED (JAN)",
                        -8000, 193.63, 193.63)]),
              ("FT3", [("DG KHAN CEMENT COMPANY LIMITED DEC B",
                        5000, 191.45, 191.45)])]
    rec = parse_statement_text(_statement(
        [HOLDINGS[0]], groups, CONFIRMATIONS[:3]))
    assert validation_errors(rec) == []
    # 3,500 + 5,000 - 8,000 = 500 net.
    assert rec["hedge"]["diff_qty"] == 500
    assert rec["hedge"]["per_symbol_ok"] is False
    warn = [v for v in rec["validation"]
            if v["check"] == "hedge_per_symbol_zero"]
    assert len(warn) == 1 and warn[0]["ok"] is False
    assert warn[0].get("severity") == "warning"
    assert "DGKC:500" in warn[0]["detail"]


def test_corrupted_futures_total_still_rejects():
    rec = parse_statement_text(_statement(
        HOLDINGS, GROUPS, CONFIRMATIONS, subtotal_qty_delta=1))
    errs = validation_errors(rec)
    assert any("futures_qty_readds" in e for e in errs)


def test_december_only_statement_unchanged():
    rec = parse_statement_text(_statement(
        [("DGKC", "D. G. KHAN CEMENT CO. LIMITED", 5000, 190.0, 191.0)],
        [("FT3", [("DG KHAN CEMENT COMPANY LIMITED DEC B",
                   -5000, 191.45, 191.45)])],
        [("DG KHAN CEMENT COMPANY LIMITED DEC B", "DGKC-DECB")]))
    assert validation_errors(rec) == []
    assert rec["futures_total"]["qty"] == 5000
    assert rec["hedge"]["per_symbol_ok"] is True
    assert rec["hedge"]["diff_qty"] == 0


def test_jammed_ft1_marker_normalised():
    text = normalize_statement_text(
        "PAK PETROLEUM LTD. (JAN) -3,124,490.00FT1 -15,500\n"
        "D. G. KHAN CEMENT CO. LIMITED (JAN) FT1-8,500")
    assert "-3,124,490.00 FT1 -15,500" in text
    assert "FT1 -8,500" in text


def test_frontend_hedge_and_labels():
    js = (STATIC / "brokerStatement1382.js").read_text()
    # Net per symbol from holdings + signed futures, not sum of diffs.
    assert "hedgeNetBySymbol" in js
    assert "sel.futures.every(f=>f.diff===0)" not in js
    assert "reduce((s,f)=>s+(f.diff||0),0)" not in js
    # Longs exist in the last week: no '(short)' wording anywhere.
    assert "Futures outstanding</div>" in js
    assert "outstanding (short)" not in js.lower() and "shares short" not in js
    assert "shares outstanding" in js
    # Futures table total = signed sum (-117,000 / -89,000 on 21 Dec).
    assert "fmtInt(futSignedQty)" in js
    assert "-sel.futures_total.q" not in js
    # Hedge wording: ready + current/next month signed per symbol.
    assert "Ready + current/next-month futures (signed), per symbol" in js
    assert "ready + current-month + next-month futures (signed) = 0" in js
    # Holdings Closing Future prefers the statement-month contract.
    assert "stmtMonth" in js and "futRank" in js
    app = (STATIC / "app.js").read_text()
    assert "row('Futures Outstanding',rs(t.futures))" in app
    assert "Futures Outstanding (Short)" not in app


def test_basis_change_prefers_current_month_contract():
    svc = (REPO / "psx_app" / "services"
           / "basis_change13166.py").read_text()
    assert "stmt_month" in svc and "_contract_rank" in svc
    # Not last-row-wins any more: assignment only when rank improves.
    assert "_contract_rank(fut[\"ct\"])" in svc
    assert "current is None or" in svc


def test_version_bump_13174():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.174"') == 6
    assert 'psx-build-version" content="1.3.174' in html
    assert "Trading workspace · v1.3.174" in html
    assert '<script src="/brokerStatement1382.js?v=1.3.174"></script>' in html
    assert '<script src="/app.js?v=1.3.174"></script>' in html
