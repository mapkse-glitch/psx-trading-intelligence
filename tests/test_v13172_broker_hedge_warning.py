"""v1.3.172: 21 Dec 2026 Sherman statements were rejected because the
parser treated an exact December hedge (inventory == futures short per
symbol) as an integrity requirement. New trades / January hedges /
variant contracts (DGKC-DECB, PPL-DECC) broke it, and the 91404
inventory split across pages (TRG row) so the holdings total
['89,000', '10,972,690', '11,739,508', '-766,818'] did not resolve.

Fix contract: ledger/holdings/futures/footer totals still re-add or the
statement is refused; a hedge mismatch is a warning flag, never a
rejection. Bundled: Market Performance main chart squeezes to phone
width instead of swipe-scroll (Muhammad, 20 Dec 2026).
"""
from pathlib import Path

from psx_app.parsers.broker_statement_parser import (
    _resolve_holdings_total, parse_statement_text, validation_errors)

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"


def _fmt(v):
    return f"{v:,.2f}"


def _statement(holdings, futures, confirmations, wrap_symbol=None,
               total_qty_delta=0):
    """Synthetic Sherman statement text. holdings: (sym, company, qty,
    avg, close); futures: (contract_name, qty, avg, close);
    confirmations: (company, contract_code)."""
    inv_lines, tot_qty, tot_cost, tot_mv = [], 0, 0.0, 0.0
    for sym, comp, qty, avg, close in holdings:
        cost, mv = qty * avg, qty * close
        tot_qty += qty
        tot_cost += cost
        tot_mv += mv
        nums = f"0 {qty:,} {_fmt(avg)} {cost:,.0f} {_fmt(close)} {mv:,.0f} {mv - cost:,.0f}"
        if sym == wrap_symbol:  # row split across a page break
            inv_lines += [f"{sym} {comp}", nums]
        else:
            inv_lines.append(f"{sym} {comp} {nums}")
    fut_lines, fut_qty, fut_out, fut_pl = [], 0, 0.0, 0.0
    for name, qty, avg, close in futures:
        outstanding = qty * close
        pl = qty * (avg - close) * -1 if qty < 0 else qty * (close - avg)
        fut_qty += abs(qty)
        fut_out += abs(outstanding)
        fut_pl += pl
        fut_lines.append(
            f"{name} FT3 {qty:,} {_fmt(outstanding)} {_fmt(avg)} "
            f"{_fmt(close)} {_fmt(pl)}")
    ledger = -900.0
    lines = [
        "SHERMAN SECURITIES (PRIVATE) LIMITED",
        "Date : 21-12-2026",
        "91404-MR. MUHAMMAD ZAIN CDC ID : 24168",
        "STATEMENT OF ACCOUNT",
        "Opening Balance 1,000.00 -1,000.00 Cr",
        "GV1 21-12-26 TEST ENTRY 100.00 -900.00 Cr",
        "Total: 100.00 1,000.00 -900.00 Cr",
        "CLIENT CONFIRMATION",
        *[f"{comp}  {code}" for comp, code in confirmations],
        "INVENTORY POSITION",
        *inv_lines,
        # pypdf order: qty, market value, cost, M2M
        f"Total : {tot_qty + total_qty_delta:,} {tot_mv:,.0f} "
        f"{tot_cost:,.0f} {tot_mv - tot_cost:,.0f}",
        "FLOATING POSITION",
        *fut_lines,
        f"FT3 {fut_qty:,} {_fmt(fut_out)} {_fmt(fut_pl)}",
        f"Ledger Balance : {_fmt(ledger)}",
        f"CDC Balance : {_fmt(tot_mv)}",
        "Profit Withheld Amount : 0.00",
        f"Net Worth of Client : {_fmt(ledger - tot_mv)}",
        f"Margin Excess : {_fmt(ledger - tot_mv)}",
    ]
    return "\n".join(lines)


DGKC = ("DGKC", "D. G. KHAN CEMENT COMPANY LIMITED", 5000, 100.0, 110.0)
TRG = ("TRG", "TRG PAKISTAN LIMITED", 19000, 50.0, 55.0)
PSO = ("PSO", "PAKISTAN STATE OIL COMPANY LIMITED", 10500, 300.0, 310.0)


def test_exact_hedge_old_case_still_passes_clean():
    rec = parse_statement_text(_statement(
        [DGKC, TRG],
        [("D. G. KHAN CEMENT COMPANY LIMITED DEC", -5000, 100.0, 110.0),
         ("TRG PAKISTAN LIMITED DEC", -19000, 50.0, 55.0)],
        [("D. G. KHAN CEMENT COMPANY LIMITED", "DGKC-DEC"),
         ("TRG PAKISTAN LIMITED", "TRG-DEC")]))
    assert validation_errors(rec) == []
    assert rec["hedge"]["per_symbol_ok"] is True
    assert rec["hedge"]["diff_qty"] == 0
    assert not [v for v in rec["validation"]
                if v.get("severity") == "warning" and not v["ok"]]


def test_mismatch_and_variant_contracts_warn_not_reject_21dec():
    # 21 Dec failure shape: DGKC-DECB partly bought back (net 2000),
    # PPL-DECC long with no ready inventory (v1.3.174: symbol kept,
    # net = 0 ready + 2000 futures), TRG row split across pages.
    rec = parse_statement_text(_statement(
        [DGKC, TRG],
        [("D. G. KHAN CEMENT COMPANY LIMITED DECB", -3000, 100.0, 110.0),
         ("PAKISTAN PETROLEUM LIMITED DECC", 2000, 100.0, 110.0),
         ("TRG PAKISTAN LIMITED DEC", -19000, 50.0, 55.0)],
        [("D. G. KHAN CEMENT COMPANY LIMITED", "DGKC-DECB"),
         ("PAKISTAN PETROLEUM LIMITED", "PPL-DECC"),
         ("TRG PAKISTAN LIMITED", "TRG-DEC")],
        wrap_symbol="TRG"))
    assert validation_errors(rec) == []
    assert {h["symbol"] for h in rec["holdings"]} == {"DGKC", "TRG"}
    assert rec["holdings_total"]["qty"] == 24000
    by_contract = {f["contract"]: f for f in rec["futures"]}
    assert by_contract["DGKC-DECB"]["inventory_symbol"] == "DGKC"
    assert by_contract["DGKC-DECB"]["hedge_diff_qty"] == 2000
    assert by_contract["PPL-DECC"]["inventory_symbol"] == "PPL"
    assert by_contract["PPL-DECC"]["hedge_diff_qty"] == 2000
    # Long PPL-DECC is not a short: short = 3,000 + 19,000.
    assert rec["hedge"]["futures_short_qty"] == 22000
    # diff = ready 24,000 + signed futures -20,000 (sum of nets).
    assert rec["hedge"]["diff_qty"] == 4000
    assert rec["hedge"]["per_symbol_ok"] is False
    warn = [v for v in rec["validation"] if v["check"] == "hedge_per_symbol_zero"]
    assert len(warn) == 1 and warn[0]["ok"] is False
    assert warn[0].get("severity") == "warning"
    assert "DGKC:2000" in warn[0]["detail"]
    assert "PPL:2000" in warn[0]["detail"]


def test_january_contract_maps_to_inventory():
    rec = parse_statement_text(_statement(
        [PSO],
        [("PAKISTAN STATE OIL COMPANY LIMITED JAN", -10500, 300.0, 310.0)],
        [("PAKISTAN STATE OIL COMPANY LIMITED", "PSO-JAN")]))
    assert validation_errors(rec) == []
    assert rec["futures"][0]["contract"] == "PSO-JAN"
    assert rec["futures"][0]["inventory_symbol"] == "PSO"
    assert rec["hedge"]["per_symbol_ok"] is True


def test_corrupted_holdings_total_still_rejects():
    rec = parse_statement_text(_statement(
        [DGKC],
        [("D. G. KHAN CEMENT COMPANY LIMITED DEC", -5000, 100.0, 110.0)],
        [("D. G. KHAN CEMENT COMPANY LIMITED", "DGKC-DEC")],
        total_qty_delta=1))
    errs = validation_errors(rec)
    assert any("holdings_total_resolved" in e for e in errs)


def test_exact_21dec_91404_total_line_resolves():
    # Printed total line from the rejected 91404 statement; cost and
    # market value swap (M2M negative) must still resolve when the
    # rows (incl. the page-split TRG row) are all parsed.
    holdings = [{"qty": 70000, "cost": 10792690.0,
                 "market_value": 9927690.0, "m2m": -865000.0},
                {"qty": 19000, "cost": 946818.0,
                 "market_value": 1045000.0, "m2m": 98182.0}]
    total = _resolve_holdings_total(
        ['89,000', '10,972,690', '11,739,508', '-766,818'], holdings)
    assert total == {"qty": 89000, "cost": 11739508.0,
                     "market_value": 10972690.0, "m2m": -766818.0}


def test_phone_chart_squeezes_no_swipe_scroll():
    js = (STATIC / "performance1325.js").read_text()
    css = (STATIC / "styles.css").read_text()
    assert "Swipe the chart" not in js
    assert "chart-scroll-hint1341" not in js
    # Phone layout branch in the combo chart, desktop width kept.
    assert "innerWidth<=650" in js
    assert "Math.max(860" in js
    # Phone CSS: no minimum width wider than the phone, no swipe box.
    assert ".perf-main171 .performance-plot1325{overflow-x:hidden}" in css
    assert ".perf-main171 .performance-plot1325 svg{min-width:0!important" in css
    # Exact colours unchanged.
    assert "#03D815" in js and "#F63131" in js


def test_version_bump_13172():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.174"') == 6
    assert 'psx-build-version" content="1.3.174' in html
    assert "Trading workspace · v1.3.174" in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.174" />' in html
    assert '<script src="/performance1325.js?v=1.3.174"></script>' in html
