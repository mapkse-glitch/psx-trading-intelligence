"""v1.3.174: 91404 21 Dec 2026 Sherman statement still rejected after
v1.3.172 (batch #323, holdings_total_resolved, total line
['89,000', '10,972,690', '11,739,508', '-766,818']).

Root cause (verified against the real PDF + pdftotext): inventory
splits across pages; the lone TRG row on the last page is printed
avg 54.09 / cost 1,027,722 / closing 53.84 / value 1,022,960 /
M2M -4,762, but pypdf layout emits the closing/value pair first:
'... 0 19,000 53.84 1,022,960 54.09 1,027,722-4,762'. Read
positionally that swaps cost/value, so row sums miss the printed
total by exactly 4,762 each way. The row's own M2M proves the true
orientation: value - cost must equal M2M.

Fix contract: an inventory row whose M2M matches only with the
avg/closing and cost/value pairs swapped is un-swapped; totals must
still re-add exactly or the statement is refused. Synthetic fixture
only -- no private PDF embedded.
"""
from pathlib import Path

from psx_app.parsers.broker_statement_parser import (
    parse_statement_text, validation_errors)

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"

# Other holdings aggregated to one synthetic row so the printed total
# line is the exact rejected 91404 line. TRG line is the exact token
# sequence pypdf layout emits for the page-split row (jammed M2M).
OTHER = ('AAA SYNTHETIC HOLDINGS LIMITED 0 70,000 153.03 10,711,786 '
         '142.14 9,949,730 -762,056')
TRG_SWAPPED = ('TRG TRG PAKISTAN LTD CLASS "A" 0 19,000 53.84 '
               '1,022,960 54.09 1,027,722-4,762')
TOTAL_LINE = 'Total : 89,000 10,972,690 11,739,508-766,818'


def _statement(inv_lines, total_line=TOTAL_LINE):
    return "\n".join([
        "SHERMAN SECURITIES (PRIVATE) LIMITED",
        "Date : 21-12-2026",
        "91404-MR. MUHAMMAD ZAIN CDC ID : 24168",
        "STATEMENT OF ACCOUNT",
        "Opening Balance 1,000.00 -1,000.00 Cr",
        "GV1 21-12-26 TEST ENTRY 100.00 -900.00 Cr",
        "Total: 100.00 1,000.00 -900.00 Cr",
        "CLIENT CONFIRMATION",
        'TRG PAKISTAN LTD CLASS "A"  TRG-DEC',
        "INVENTORY POSITION",
        *inv_lines,
        total_line,
        "FLOATING POSITION",
        'TRG PAKISTAN LTD CLASS "A" DEC FT3 -19,000 -1,022,960.00 '
        '54.1300 53.8400 5,510.00',
        "FT3 19,000 1,022,960.00 5,510.00",
        "Ledger Balance : -900.00",
        "CDC Balance : 10,972,690.00",
        "Profit Withheld Amount : 0.00",
        "Net Worth of Client : -10,973,590.00",
        "Margin Excess : -10,973,590.00",
    ])


def test_page_split_swapped_row_unswapped_exact_total_resolves():
    rec = parse_statement_text(_statement([OTHER, TRG_SWAPPED]))
    assert validation_errors(rec) == []
    trg = next(h for h in rec["holdings"] if h["symbol"] == "TRG")
    assert trg["qty"] == 19000
    assert trg["avg_rate"] == 54.09
    assert trg["cost"] == 1027722.0
    assert trg["closing"] == 53.84
    assert trg["market_value"] == 1022960.0
    assert trg["m2m"] == -4762.0
    assert rec["holdings_total"] == {
        "qty": 89000, "cost": 11739508.0,
        "market_value": 10972690.0, "m2m": -766818.0}
    # Other row untouched (its M2M already matched as printed).
    aaa = next(h for h in rec["holdings"] if h["symbol"] == "AAA")
    assert aaa["avg_rate"] == 153.03 and aaa["closing"] == 142.14
    assert aaa["cost"] == 10711786.0 and aaa["market_value"] == 9949730.0


def test_normal_row_not_swapped():
    # M2M positive and consistent as printed: no un-swap.
    rec = parse_statement_text(_statement(
        [OTHER,
         'TRG TRG PAKISTAN LTD CLASS "A" 0 19,000 54.09 1,027,722 '
         '53.84 1,022,960 -4,762']))
    assert validation_errors(rec) == []
    trg = next(h for h in rec["holdings"] if h["symbol"] == "TRG")
    assert trg["avg_rate"] == 54.09 and trg["closing"] == 53.84


def test_corrupted_total_still_rejects():
    rec = parse_statement_text(_statement(
        [OTHER, TRG_SWAPPED],
        total_line='Total : 89,000 10,972,690 11,739,608-766,818'))
    errs = validation_errors(rec)
    assert any("holdings_total_resolved" in e for e in errs)


def test_row_m2m_matching_neither_orientation_rejects():
    # M2M corrupted: neither orientation re-adds to the total.
    rec = parse_statement_text(_statement(
        [OTHER, TRG_SWAPPED.replace("-4,762", "-4,000")]))
    errs = validation_errors(rec)
    assert any("holdings_total_resolved" in e for e in errs)


def test_version_bump_13173():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.174"') == 6
    assert 'psx-build-version" content="1.3.174' in html
    assert "Trading workspace · v1.3.174" in html
    assert '<script src="/brokerStatement1382.js?v=1.3.174"></script>' in html
