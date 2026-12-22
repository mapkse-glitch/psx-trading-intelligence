"""Sherman Securities 'Client Detail' Statement of Account PDF parser.

Port of ~/workspace/psx-broker-statements/build_dataset.py (the reference
implementation, validated against the 10 verified statements of 1-7 Dec
2026). The reference reads text produced by ``pdftotext -layout``; that
binary does not exist in the Vercel serverless runtime, so this port
extracts the text with pypdf (pure Python, ``extraction_mode="layout"``)
and normalises the small layout artefacts pypdf introduces before running
the same token-based parsing.

Sign convention (broker's books, as printed):
  signed balance > 0  => Dr   (client owes broker)
  signed balance < 0  => Cr   (broker owes client / client credit balance)

pypdf-layout artefacts normalised here (all verified against the 10
known PDFs; each is fail-closed -- if the normalisation does not apply,
the strict validation below refuses the statement instead of guessing):
  * a balance and its Dr/Cr side jammed into one token (``- 4,157,175.77Cr``);
  * the CDC id printed before its label (``24168CDC ID :`` instead of
    ``CDC ID : 24168``);
  * a floating-position group marker (``FT1``/``FT2``/``FT3``...) jammed
    onto the outstanding amount (``-1,046,710.00FT3``), which would
    otherwise drop that contract's row entirely. In futures' last week
    Sherman prints the next-month group (``FT1``, January) BEFORE the
    current-month group (``FT3``, December); every group is read and
    the futures total is the sum across groups (v1.3.174 -- reading
    only ``FT3`` dropped the whole January leg and manufactured a
    hedge mismatch);
  * the INVENTORY POSITION Total line, whose numbers pypdf lays out in a
    different column order than pdftotext (market value before cost) and
    with the cost and M2M jammed into one token (``18,684,084-605,139``).
    The Total is therefore NOT read positionally: its four numbers are
    resolved by matching them against the row sums (qty exact; cost /
    value / M2M within whole-rupee rounding). If no assignment matches,
    the statement is refused.
  * a lone inventory row split onto the next page (91404 TRG row,
    21 Dec 2026), whose avg/cost and closing/value pairs pypdf layout
    emits swapped (``53.84 1,022,960 54.09 1,027,722-4,762`` for
    printed avg 54.09 / cost 1,027,722 / closing 53.84 / value
    1,022,960). The row's own M2M proves the orientation -- value
    minus cost must equal M2M -- so a row matching only when swapped
    is un-swapped; a row matching neither way still fails the totals
    check and the statement is refused (v1.3.173).

Validation is strict and identical in spirit to the reference: holdings
re-add to totals (qty exact, cost/value/M2M within 0.5 per row + 0.5),
futures re-add against the combined all-groups total, footer
arithmetic. The hedge difference per symbol is NOT an integrity check
(v1.3.172): a mismatch is recorded as a warning flag and never refuses
the statement (21 Dec 2026 both statements were wrongly rejected that
way). The hedge itself is judged the way Muhammad trades the last
week (22 Dec 2026, v1.3.174): per symbol, ready quantity + signed
futures quantity across ALL months/variants (current month and next
month together) must net to zero -- e.g. 91269 DGKC 21 Dec: ready
+3,500, December +5,000, January -8,500 = 0. A symbol with futures
but no ready inventory (91404 PPL: December +30,000, January -30,000)
nets the same way with ready = 0.
(Net Worth = Ledger - CDC - Profit Withheld; Margin Excess =
Ledger - CDC), statement Total present and equal to the footer ledger
balance. ``parse_statement_pdf`` raises ValueError on a structural
failure; a record whose ``validation`` list contains a failed check must
never be committed (see ``validation_errors``).
"""
import io
import json
import re
from datetime import datetime

NUM = r"-?\s?[\d,]+\.\d{2}"

# Whole-rupee rounding tolerance for a sum of per-row whole-rupee figures.
_TOL_PER_ROW = 0.5


def num(s):
    """Parse '1,234,567.89' or '- 1,234.56' -> float. Returns None if empty."""
    if s is None:
        return None
    s = s.strip().replace(",", "")
    if not s:
        return None
    neg = s.startswith("-")
    s = s.lstrip("-").strip()
    if not s:
        return None
    v = float(s)
    return -v if neg else v


def _parse_amount_token(tok):
    return float(tok.replace(",", ""))


def _ddmmyy_to_iso(d):
    return datetime.strptime(d, "%d-%m-%y").strftime("%Y-%m-%d")


def extract_statement_text(pdf_bytes):
    """Extract layout-preserving text from a statement PDF with pypdf.

    ``extraction_mode="layout"`` keeps one ledger row on one line, which
    the token-based parser below depends on (the default extraction mode
    emits the columns in content-stream order and is unusable here).
    Raises ValueError on an unreadable or non-PDF file so the Import
    Center can refuse it cleanly instead of surfacing a pypdf error.
    """
    import pypdf

    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text(extraction_mode="layout") or "")
    except Exception as exc:
        raise ValueError(f"PDF could not be read: {exc}") from None
    return "\n".join(pages)


def normalize_statement_text(text):
    """Fix the pypdf-layout artefacts listed in the module docstring."""
    out = []
    for line in text.splitlines():
        # '4,157,175.77Cr' -> '4,157,175.77 Cr' (balance jammed onto its side)
        line = re.sub(r"(\d)(Dr|Cr)(?=\s|$)", r"\1 \2", line)
        # '24168CDC ID :' -> 'CDC ID : 24168' (id printed before its label)
        line = re.sub(r"(\d+)CDC ID\s*:", r"CDC ID : \1", line)
        # '-1,046,710.00FT3' -> '-1,046,710.00 FT3'; 'FT1-8,500' -> 'FT1 -8,500'
        # (any FT<digit> group marker, v1.3.174)
        line = re.sub(r"(\d)FT(\d)", r"\1 FT\2", line)
        line = re.sub(r"\bFT(\d)(-?\d)", r"FT\1 \2", line)
        out.append(line)
    return "\n".join(out)


def _ledger_tail(line):
    """Parse the amount columns of a ledger line.
    Returns (amount, amount_start, balance_signed, side, cheque, cheque_date)
    or None. Tokenises the whole line and works from the right: the balance
    sits immediately before the Dr/Cr token, and the row's single amount sits
    immediately before the balance; everything further left is narration and
    is ignored here. Each ledger row carries exactly ONE amount (debit or
    credit); which one it is can only be decided from the running-balance
    change, because the debit and credit amount columns overlap in the
    printed layout. The printed balance already carries its sign
    ("- X Cr" is negative, "X Dr" positive).
    """
    spans = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"\S+", line)]
    if len(spans) < 4:
        return None
    toks = [s[0] for s in spans]
    cheque_date = None
    cheque = None
    if re.match(r"^\d{2}-\d{2}-\d{2}$", toks[-1]):
        cheque_date = toks[-1]
        toks = toks[:-1]
        spans = spans[:-1]
    if toks and re.match(r"^\d{5,}$", toks[-1]):
        cheque = toks[-1]
        toks = toks[:-1]
        spans = spans[:-1]
    if not toks or toks[-1] not in ("Dr", "Cr"):
        return None
    side = toks[-1]
    toks = toks[:-1]
    spans = spans[:-1]
    if not toks or toks[-1] == "-":
        return None
    bal_tok = toks[-1]
    if not re.match(r"^-?[\d,]+\.\d{2}$", bal_tok):
        return None
    bal = num(bal_tok)
    neg = False
    if len(toks) >= 2 and toks[-2] == "-":
        neg = True
        toks = toks[:-2]
        spans = spans[:-2]
    else:
        toks = toks[:-1]
        spans = spans[:-1]
    if neg:
        bal = -abs(bal)
    signed = bal  # sign already in the printed amount; side must agree
    if abs(signed) > 0.005 and ((side == "Dr") != (signed > 0)):
        return None
    # the row's single amount is the last remaining token
    if not toks:
        return None
    amt_tok, amt_start, _amt_end = spans[-1]
    if not re.match(r"^-?[\d,]+\.\d{2}$", amt_tok):
        return None
    amount = num(amt_tok)
    return (amount, amt_start, round(signed, 2), side, cheque,
            _ddmmyy_to_iso(cheque_date) if cheque_date else None)


def _split_jammed_number(tok):
    """'18,684,084-605,139' -> ['18,684,084', '-605,139'] (two adjacent
    columns with no space between them). Returns [tok] unchanged otherwise."""
    m = re.fullmatch(r"([\d,]+)-([\d,]+)", tok)
    if m:
        return [m.group(1), "-" + m.group(2)]
    return [tok]


def _resolve_holdings_total(raw_nums, holdings):
    """Resolve the INVENTORY POSITION Total numbers by matching them
    against the row sums (see module docstring). Returns the total dict
    or None when no assignment matches."""
    if len(raw_nums) != 4:
        return None
    try:
        nums = [float(t.replace(",", "")) for t in raw_nums]
    except ValueError:
        return None
    sum_qty = sum(h["qty"] for h in holdings)
    sum_cost = sum(h["cost"] for h in holdings)
    sum_mv = sum(h["market_value"] for h in holdings)
    sum_m2m = sum(h["m2m"] for h in holdings)
    tol = _TOL_PER_ROW * len(holdings) + 0.5
    qty, mid_a, mid_b, m2m = nums
    if qty != sum_qty or abs(m2m - sum_m2m) > tol:
        return None
    if abs(mid_a - sum_cost) <= tol and abs(mid_b - sum_mv) <= tol:
        cost, mv = mid_a, mid_b
    elif abs(mid_a - sum_mv) <= tol and abs(mid_b - sum_cost) <= tol:
        cost, mv = mid_b, mid_a
    else:
        return None
    return {"qty": int(qty), "cost": cost, "market_value": mv, "m2m": m2m}


def _norm_name(s):
    """Company-name comparison form: whitespace collapsed, upper-cased,
    dots dropped. pypdf layout can double a space inside a name
    ('SAZGAR ENGINEERING  WORKS') where pdftotext has one."""
    return re.sub(r"\s+", " ", s or "").strip().upper().replace(".", "")


def parse_statement_text(text, source_name="statement.pdf"):
    """Parse layout text of one Sherman 'Client Detail' statement into a
    record dict (same shape as one record of broker_statements.json,
    plus a ``validation`` list and a ``hedge`` summary). Raises
    ValueError when the statement structure cannot be found at all."""
    lines = text.splitlines()
    rec = {"source_file": source_name, "validation": []}
    errors = []

    def check(name, ok, detail="", severity="error"):
        rec["validation"].append({"check": name, "ok": bool(ok),
                                  "detail": str(detail), "severity": severity})
        if not ok and severity != "warning":
            errors.append(f"{name}: {detail}")

    # ---- header: statement date + account ----
    joined_head = "\n".join(lines[:6])
    m = re.search(r"Date\s*:\s*(\d{2})-(\d{2})-(\d{4})", joined_head)
    if not m:
        raise ValueError(f"{source_name}: statement date not found")
    stmt_date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    rec["statement_date"] = stmt_date
    acct_m = re.search(r"(\d{5})-(.+?)\s+CDC ID\s*:\s*(\d+)", "\n".join(lines))
    if not acct_m:
        raise ValueError(f"{source_name}: account header not found")
    rec["account_id"] = acct_m.group(1)
    rec["account_name"] = acct_m.group(2).strip()
    rec["cdc_id"] = acct_m.group(3)

    # ---- locate sections ----
    def find_line(pred, start=0):
        for i in range(start, len(lines)):
            if pred(lines[i]):
                return i
        return None

    stmt_idx = find_line(lambda l: "STATEMENT OF ACCOUNT" in l)
    total_idx = find_line(lambda l: re.search(r"^\s*Total:\s", l), stmt_idx)
    conf_idx = find_line(lambda l: "CLIENT CONFIRMATION" in l, total_idx)
    inv_idx = find_line(lambda l: "INVENTORY POSITION" in l, total_idx)
    flt_idx = find_line(lambda l: "FLOATING POSITION" in l, total_idx)
    if None in (stmt_idx, total_idx, inv_idx, flt_idx):
        raise ValueError(
            f"{source_name}: section markers missing stmt={stmt_idx} "
            f"total={total_idx} inv={inv_idx} flt={flt_idx}")

    # ---- ledger rows ----
    def parse_ledger_line(line):
        m0 = re.match(r"^([A-Z]{2}\d+)\s+(\d{2}-\d{2}-\d{2})\s+", line)
        if not m0:
            return None
        voucher, date = m0.group(1), m0.group(2)
        parsed = _ledger_tail(line)
        if parsed is None:
            return None
        amount, amt_start, signed, side, cheque, chq_dt = parsed
        narration = line[m0.end():amt_start].strip()
        return {
            "voucher": voucher,
            "date": _ddmmyy_to_iso(date),
            "narration": narration,
            "amount": amount,
            "debit": 0.0,
            "credit": 0.0,
            "balance_signed": signed,
            "balance_side": side,
            "cheque": cheque or None,
            "cheque_date": chq_dt,
        }

    opening = None
    for i in range(stmt_idx, total_idx):
        if "Opening Balance" in lines[i]:
            parsed = _ledger_tail(lines[i])
            if parsed:
                amount, _as, signed, side, _ch, _cd = parsed
                opening = {"balance_signed": signed, "balance_side": side,
                           "debit": amount if side == "Dr" else 0.0,
                           "credit": amount if side == "Cr" else 0.0}
            break

    rows = []
    for i in range(stmt_idx, total_idx):
        r = parse_ledger_line(lines[i])
        if r:
            rows.append(r)
    rec["ledger_row_count"] = len(rows)

    # Decide debit vs credit from the running-balance change: a row's amount
    # is a debit iff the signed balance rises by exactly that amount, a
    # credit iff it falls by exactly that amount.
    side_fail = None
    if opening is not None:
        bal = opening["balance_signed"]
        for idx, r in enumerate(rows):
            diff = round(r["balance_signed"] - bal, 2)
            amt = r["amount"]
            if abs(diff - amt) < 0.011:
                r["debit"], r["credit"] = amt, 0.0
            elif abs(diff + amt) < 0.011:
                r["debit"], r["credit"] = 0.0, amt
            elif abs(diff) < 0.011 and abs(amt) < 0.011:
                r["debit"], r["credit"] = 0.0, 0.0
            else:
                side_fail = (idx, r["voucher"], r["date"], r["narration"][:40],
                             f"balance change {diff} vs amount {amt}")
                break
            bal = r["balance_signed"]
        check("ledger_amount_side_resolved", side_fail is None,
              f"{len(rows)} rows" + ("" if side_fail is None else f" first unresolved {side_fail}"))
    else:
        check("ledger_amount_side_resolved", False, "opening balance row not found")

    # statement Total line
    tm = re.search(r"Total:\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})\s+(-?\s?[\d,]+\.\d{2})\s+(Dr|Cr)",
                   lines[total_idx])
    if not tm:
        raise ValueError(f"{source_name}: Total line not parsed: {lines[total_idx]!r}")
    tot_debit, tot_credit = float(tm.group(1).replace(",", "")), float(tm.group(2).replace(",", ""))
    tot_bal = num(tm.group(3))
    tot_side = tm.group(4)
    tot_signed = tot_bal  # printed "- X Cr" already carries the sign
    rec["ledger_total"] = {"debit": tot_debit, "credit": tot_credit,
                           "balance_signed": round(tot_signed, 2), "balance_side": tot_side}
    sum_debit = round((opening["debit"] if opening else 0.0) + sum(r["debit"] for r in rows), 2)
    sum_credit = round((opening["credit"] if opening else 0.0) + sum(r["credit"] for r in rows), 2)
    check("ledger_totals_readd", abs(sum_debit - tot_debit) < 0.011 and abs(sum_credit - tot_credit) < 0.011,
          f"debit sum {sum_debit} vs {tot_debit}; credit sum {sum_credit} vs {tot_credit}")
    if rows:
        check("ledger_total_matches_last_row", abs(rows[-1]["balance_signed"] - tot_signed) < 0.011,
              f"last row {rows[-1]['balance_signed']} vs total {tot_signed}")

    # date-close balance: running balance after the last entry dated <= statement date
    dated = [r for r in rows if r["date"] <= stmt_date]
    after = [r for r in rows if r["date"] > stmt_date]
    if dated:
        last = dated[-1]
        rec["ledger_balance_date_close"] = {
            "balance_signed": last["balance_signed"], "balance_side": last["balance_side"],
            "last_entry_date": last["date"], "last_voucher": last["voucher"],
        }
    else:
        rec["ledger_balance_date_close"] = None
        check("ledger_date_close_found", False, "no entries dated on/before statement date")
    rec["next_day_entries"] = [
        {"date": r["date"], "voucher": r["voucher"], "narration": r["narration"],
         "debit": r["debit"], "credit": r["credit"], "balance_signed": r["balance_signed"]}
        for r in after
    ]
    check("next_day_entries_identified", True,
          f"{len(after)} entries dated after {stmt_date}: " +
          ", ".join(sorted({r['date'] for r in after})) if after else "none")

    # withdrawals: PAID TO rows
    rec["withdrawals"] = []
    for r in rows:
        if r["narration"].upper().startswith("PAID TO"):
            rec["withdrawals"].append({
                "date": r["date"], "amount": r["debit"] or r["credit"],
                "narration": r["narration"], "cheque": r["cheque"],
                "cheque_date": r["cheque_date"], "voucher": r["voucher"],
            })
    for w in rec["withdrawals"]:
        check("withdrawal_has_cheque", bool(w["cheque"]),
              f"{w['date']} {w['narration']} cheque={w['cheque']}")

    # ---- confirmation: symbol <-> company map ----
    sym_company = {}
    for i in range(conf_idx or total_idx, len(lines)):
        m2 = re.match(r"^([A-Z][A-Z0-9 .&'\"()/-]{5,}?)\s{2,}([A-Z]{2,}[A-Z0-9-]*)\s*$", lines[i])
        if m2 and "CLIENT CONFIRMATION" not in lines[i]:
            sym_company[m2.group(2).strip()] = m2.group(1).strip()
        m3 = re.match(r"^\d{2}-\d{2}-\d{2}\s+([A-Z][A-Z0-9-]{2,})\s+", lines[i])
        if m3:
            sym_company.setdefault(m3.group(1), None)

    # ---- inventory position ----
    def _inv_tokens(line):
        toks = []
        for t in line.split():
            if re.fullmatch(r"\([\d,]+(\.\d+)?\)", t):
                toks.append("-" + t[1:-1])
            elif re.fullmatch(r"[\d,]+-[\d,]+", t):
                toks.extend(_split_jammed_number(t))
            else:
                toks.append(t)
        return toks

    def _inv_row(toks):
        if len(toks) < 8:
            return None
        last7 = toks[-7:]
        if not all(re.match(r"^-?[\d,]+(\.\d+)?$", t) for t in last7):
            return None
        symbol = toks[0]
        if not re.match(r"^[A-Z][A-Z0-9]{1,}$", symbol):
            return None
        avg_rate = float(last7[2].replace(",", ""))
        cost = _parse_amount_token(last7[3])
        closing = float(last7[4].replace(",", ""))
        market_value = _parse_amount_token(last7[5])
        m2m = _parse_amount_token(last7[6])
        # Page-split row artefact (see module docstring): pairs emitted
        # swapped. M2M = value - cost decides; un-swap only when the
        # printed orientation cannot be right and the swapped one is
        # exact within whole-rupee rounding.
        if (abs((market_value - cost) - m2m) > 1.0
                and abs((cost - market_value) - m2m) <= 1.0):
            avg_rate, closing = closing, avg_rate
            cost, market_value = market_value, cost
        return {
            "symbol": symbol, "company": " ".join(toks[1:-7]),
            "unsettled_qty": int(last7[0].replace(",", "")),
            "qty": int(last7[1].replace(",", "")),
            "avg_rate": avg_rate,
            "cost": cost,
            "closing": closing,
            "market_value": market_value,
            "m2m": m2m,
        }

    def parse_inventory(lines, start):
        out = []
        total_candidates = []
        i = start
        while i < len(lines):
            l = lines[i]
            i += 1
            if "FLOATING POSITION" in l:
                break
            if "INVENTORY POSITION" in l or "SHERMAN" in l.upper():
                continue
            if re.search(r"Total\s*:", l):
                toks = l.replace(":", " ").split()
                nums = []
                for t in toks:
                    if re.match(r"^-?[\d,]+$", t) or re.match(r"^[\d,]+-[\d,]+$", t):
                        nums.extend(_split_jammed_number(t))
                if len(nums) >= 4:
                    # Inventory can split across pages with a subtotal
                    # per page; keep every candidate and resolve the
                    # one that re-adds to all rows (below).
                    total_candidates.append(nums[-4:])
                continue
            row = _inv_row(_inv_tokens(l))
            if row is None:
                # Row split across a page break: symbol + company on
                # one line, the seven numbers on the next non-header
                # line (91404 TRG row, 21 Dec 2026).
                toks = _inv_tokens(l)
                if (len(toks) >= 2
                        and toks[0] not in ("INVENTORY", "FLOATING",
                                            "SYMBOL", "TOTAL", "SHERMAN")
                        and re.match(r"^[A-Z][A-Z0-9]{1,}$", toks[0])
                        and not any(re.match(r"^-?[\d,]+(\.\d+)?$", t)
                                    for t in toks[1:])):
                    j = i
                    while j < len(lines) and (
                            not lines[j].strip()
                            or "INVENTORY POSITION" in lines[j]
                            or "SHERMAN" in lines[j].upper()):
                        j += 1
                    if j < len(lines):
                        row = _inv_row(toks + _inv_tokens(lines[j]))
                        if row is not None:
                            i = j + 1
            if row is not None:
                out.append(row)
        return out, total_candidates

    holdings, total_candidates = parse_inventory(lines, inv_idx)
    rec["holdings"] = holdings
    raw_total_nums = total_candidates[-1] if total_candidates else None
    hold_total = None
    for cand in total_candidates:
        hold_total = _resolve_holdings_total(cand, holdings)
        if hold_total is not None:
            raw_total_nums = cand
            break
    rec["holdings_total"] = hold_total
    check("holdings_total_resolved", hold_total is not None,
          f"resolved {hold_total}" if hold_total is not None
          else f"total line numbers {raw_total_nums} did not match the row sums")
    if hold_total:
        check("holdings_qty_readds", sum(h["qty"] for h in holdings) == hold_total["qty"],
              f"sum {sum(h['qty'] for h in holdings)} vs {hold_total['qty']}")
        tol = _TOL_PER_ROW * len(holdings) + 0.5
        check("holdings_cost_readds",
              abs(sum(h["cost"] for h in holdings) - hold_total["cost"]) <= tol,
              f"sum {sum(h['cost'] for h in holdings)} vs {hold_total['cost']} (tol {tol})")
        check("holdings_value_readds",
              abs(sum(h["market_value"] for h in holdings) - hold_total["market_value"]) <= tol,
              f"sum {sum(h['market_value'] for h in holdings)} vs {hold_total['market_value']} (tol {tol})")
        check("holdings_m2m_readds",
              abs(sum(h["m2m"] for h in holdings) - hold_total["m2m"]) <= tol,
              f"sum {sum(h['m2m'] for h in holdings)} vs {hold_total['m2m']} (tol {tol})")
        for h in holdings:
            expect = round(h["qty"] * h["avg_rate"], 2)
            if abs(expect - h["cost"]) > max(1.0, 0.001 * max(1.0, abs(h["cost"]))):
                check("holding_cost_eq_qty_x_avg", False,
                      f"{h['symbol']}: {h['qty']} x {h['avg_rate']} = {expect} vs cost {h['cost']}")
                break
        else:
            check("holding_cost_eq_qty_x_avg", True, f"{len(holdings)} rows")

    # ---- floating position ----
    def parse_floating(lines, start):
        """All FT<digit> groups (FT1 next month, FT3 current month...).
        Returns (rows, combined_total) where combined_total sums the
        per-group subtotals; a group whose subtotal is missing leaves
        the combined total short, so the re-add checks below refuse
        the statement instead of guessing (fail-closed)."""
        out = []
        group_totals = []
        for i in range(start, len(lines)):
            l = lines[i]
            if "Turnover" in l or "Ledger Balance" in l:
                break
            toks = l.split()
            if not toks:
                continue
            marker = next((t for t in toks if re.fullmatch(r"FT\d+", t)),
                          None)
            if marker is None:
                continue
            if toks[0] == marker and len(toks) >= 4:
                group_totals.append(
                    {"qty": int(toks[1].replace(",", "")),
                     "outstanding": _parse_amount_token(toks[2]),
                     "pl": _parse_amount_token(toks[3])})
                continue
            fi = toks.index(marker)
            after = toks[fi + 1:]
            before = toks[:fi]
            # Trailing numbers immediately before the marker: pypdf
            # layout can jam the marker onto the outstanding amount
            # ('-1,046,710.00FT3'), leaving qty/outstanding before it
            # and avg/close/pl after it.
            before_nums = []
            for t in reversed(before):
                if re.match(r"^-?[\d,]+(\.\d+)?$", t):
                    before_nums.insert(0, t)
                else:
                    break
            if len(after) >= 5 and all(re.match(r"^-?[\d,]+(\.\d+)?$", t) for t in after[:5]):
                qty, o_amt, avg, close, pl = after[:5]
                name_toks = before
            elif (len(after) >= 3
                    and all(re.match(r"^-?[\d,]+(\.\d+)?$", t) for t in after[:3])
                    and len(before_nums) == 2):
                qty, o_amt = before_nums
                avg, close, pl = after[:3]
                name_toks = before[:len(before) - 2]
            else:
                continue
            out.append({
                "contract_name": " ".join(name_toks),
                "qty": int(qty.replace(",", "")),
                "outstanding": _parse_amount_token(o_amt),
                "avg_rate": float(avg.replace(",", "")),
                "closing": float(close.replace(",", "")),
                "pl": _parse_amount_token(pl),
            })
        total = None
        if group_totals:
            total = {"qty": sum(g["qty"] for g in group_totals),
                     "outstanding": sum(g["outstanding"]
                                        for g in group_totals),
                     "pl": sum(g["pl"] for g in group_totals)}
        return out, total

    futures, fut_total = parse_floating(lines, flt_idx)
    rec["futures"] = futures
    rec["futures_total"] = fut_total
    if fut_total:
        check("futures_qty_readds",
              sum(abs(f["qty"]) for f in futures) == fut_total["qty"],
              f"sum|qty| {sum(abs(f['qty']) for f in futures)} vs {fut_total['qty']}")
        check("futures_outstanding_readds",
              abs(sum(abs(f["outstanding"]) for f in futures) - fut_total["outstanding"]) < 0.51,
              f"sum|out| {sum(abs(f['outstanding']) for f in futures)} vs {fut_total['outstanding']}")
        check("futures_pl_readds",
              abs(sum(f["pl"] for f in futures) - fut_total["pl"]) < 0.51,
              f"sum pl {sum(f['pl'] for f in futures)} vs {fut_total['pl']}")

    # ---- hedge mapping: contract name -> inventory symbol ----
    # Contract codes carry any month + variant letter (DGKC-DECB,
    # PPL-DECC, PSO-JAN, PSO-JANB); strip the whole month suffix.
    # Floating names print the month as 'DEC', 'DEC B', '(DEC).',
    # '(DEC) B', '-DECEMBER', '(JAN)' or '-JANUARY' (21 Dec 2026);
    # confirmation headings carry the same name, or the bare company.
    _month_suffix = r"-(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]*$"
    _name_month = re.compile(
        r"\b(JANUARY|FEBRUARY|MARCH|APRIL|MAY|JUNE|JULY|AUGUST|SEPTEMBER|"
        r"OCTOBER|NOVEMBER|DECEMBER|JAN|FEB|MAR|APR|JUN|JUL|AUG|SEP|OCT|"
        r"NOV|DEC)([A-Z])?\b\.?\s*\)?\s*([A-Z])?$")
    name_to_sym = {}
    for sym, comp in sym_company.items():
        if comp:
            name_to_sym[comp] = sym
    for f in futures:
        name = f["contract_name"].strip()
        month_m = _name_month.search(name)
        base_name = name[:month_m.start()].strip(" (-.") if month_m else name
        month_tag = (month_m.group(1)[:3]
                     + (month_m.group(2) or month_m.group(3) or "")
                     ) if month_m else None
        # Exact floating name first: the bare-company confirmation
        # ('D. G. KHAN CEMENT CO. LIMITED' -> DGKC) must not win over
        # the month heading ('... (JAN)' -> DGKC-JAN).
        contract = None
        for wanted in (_norm_name(name), _norm_name(base_name)):
            for comp, s_ in name_to_sym.items():
                if comp and _norm_name(comp) == wanted:
                    contract = s_
                    break
            if contract:
                break
        # The stripped contract symbol IS the inventory symbol, even
        # when the account holds no ready shares of it (91404 PPL
        # 21 Dec: December +30,000 vs January -30,000, ready 0).
        inv_sym = re.sub(_month_suffix, "", contract) if contract else None
        if not inv_sym:
            for h in holdings:
                hc = _norm_name(h["company"])
                bc = _norm_name(base_name)
                if hc.startswith(bc[:12]) or bc.startswith(hc[:12]):
                    inv_sym = h["symbol"]
                    break
        if not contract and inv_sym:
            contract = inv_sym + ("-" + month_tag if month_tag else "")
        f["contract"] = contract
        f["inventory_symbol"] = inv_sym
    # Hedge net per symbol (Muhammad, 22 Dec 2026): ready quantity
    # (0 when none held) + signed futures quantity across ALL months
    # and variants. In the last week the next-month leg is hedged
    # through ready + current month, so all three must net to zero;
    # after expiry the single remaining month nets plainly again.
    ready_by_sym = {}
    for h in holdings:
        ready_by_sym[h["symbol"]] = ready_by_sym.get(h["symbol"], 0) + h["qty"]
    fut_by_sym = {}
    for f in futures:
        if f["inventory_symbol"]:
            fut_by_sym[f["inventory_symbol"]] = (
                fut_by_sym.get(f["inventory_symbol"], 0) + f["qty"])
    net_by_sym = {sym: ready_by_sym.get(sym, 0) + fut_by_sym.get(sym, 0)
                  for sym in set(ready_by_sym) | set(fut_by_sym)}
    for f in futures:
        f["hedge_diff_qty"] = net_by_sym.get(f["inventory_symbol"])
    inv_qty = sum(h["qty"] for h in holdings)
    short_qty = sum(-x["qty"] for x in futures if x["qty"] < 0)
    signed_fut_qty = sum(x["qty"] for x in futures)
    rec["hedge"] = {"inventory_qty": inv_qty,
                    "futures_short_qty": short_qty,
                    "diff_qty": inv_qty + signed_fut_qty,
                    "per_symbol_ok": all(net == 0
                                         for net in net_by_sym.values())}
    check("hedge_per_symbol_zero",
          rec["hedge"]["per_symbol_ok"] and rec["hedge"]["diff_qty"] == 0,
          f"ready {inv_qty} + signed futures {signed_fut_qty}; "
          + ", ".join(f"{sym}:{net}" for sym, net in
                      sorted(net_by_sym.items()) if net != 0),
          severity="warning")

    # ---- footer figures ----
    foot = {}
    for key, label in [("ledger_balance_footer", "Ledger Balance"),
                       ("cdc_balance", "CDC Balance"),
                       ("profit_withheld", "Profit Withheld Amount"),
                       ("net_worth", "Net Worth of Client"),
                       ("margin_excess", "Margin Excess")]:
        m4 = re.search(re.escape(label) + r"\s*:\s+(-?\s?[\d,]+\.\d{2})", "\n".join(lines))
        foot[key] = num(m4.group(1)) if m4 else None
    rec["footer"] = foot
    check("footer_ledger_eq_total",
          foot["ledger_balance_footer"] is not None and
          abs(foot["ledger_balance_footer"] - tot_signed) < 0.011,
          f"footer {foot['ledger_balance_footer']} vs total {tot_signed}")
    if hold_total:
        check("footer_cdc_eq_holdings_value",
              foot["cdc_balance"] is not None and
              abs(foot["cdc_balance"] - hold_total["market_value"]) < 0.51,
              f"footer {foot['cdc_balance']} vs holdings {hold_total['market_value']}")
    if foot["ledger_balance_footer"] is not None and foot["cdc_balance"] is not None \
            and foot["profit_withheld"] is not None and foot["net_worth"] is not None:
        expect_nw = round(foot["ledger_balance_footer"] - foot["cdc_balance"] - foot["profit_withheld"], 2)
        check("footer_net_worth_arithmetic", abs(expect_nw - foot["net_worth"]) < 0.011,
              f"ledger-cdc-withheld {expect_nw} vs {foot['net_worth']}")
    if foot["ledger_balance_footer"] is not None and foot["cdc_balance"] is not None \
            and foot["margin_excess"] is not None:
        expect_me = round(foot["ledger_balance_footer"] - foot["cdc_balance"], 2)
        check("footer_margin_excess_arithmetic", abs(expect_me - foot["margin_excess"]) < 0.011,
              f"ledger-cdc {expect_me} vs {foot['margin_excess']}")

    rec["_errors"] = errors
    return rec


def parse_statement_pdf(pdf_bytes, source_name="statement.pdf"):
    """Parse one Sherman statement PDF (bytes) into a validated record."""
    text = extract_statement_text(pdf_bytes)
    if "STATEMENT OF ACCOUNT" not in text or "SHERMAN" not in text.upper():
        raise ValueError(f"{source_name}: not a Sherman Securities statement PDF")
    return parse_statement_text(normalize_statement_text(text), source_name)


def validation_errors(record):
    """Failed validation checks of a parsed record (empty == valid)."""
    return [f"{v['check']}: {v['detail']}"
            for v in record.get("validation", [])
            if not v.get("ok") and v.get("severity") != "warning"]


def validation_warnings(record):
    """Non-blocking validation flags (e.g. hedge mismatch, v1.3.172)."""
    return [f"{v['check']}: {v['detail']}"
            for v in record.get("validation", [])
            if not v.get("ok") and v.get("severity") == "warning"]


def record_is_valid(record):
    return not validation_errors(record)


def looks_like_sherman_statement(pdf_bytes):
    """Cheap content sniff for the file-type detector: %PDF magic plus
    the statement markers on the first page (layout extraction)."""
    if not pdf_bytes.startswith(b"%PDF"):
        return False
    try:
        import pypdf

        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        if not reader.pages:
            return False
        first = reader.pages[0].extract_text(extraction_mode="layout") or ""
        return "STATEMENT OF ACCOUNT" in first and "SHERMAN" in first.upper()
    except Exception:
        return False
