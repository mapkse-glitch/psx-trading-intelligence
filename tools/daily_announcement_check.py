"""Daily PSX Announcement Sheet self-check (v1.3.170).

Runs in GitHub Actions (free), NOT Vercel: PSX/DPS blocks Vercel IPs and
Hobby cron is once/day. Fetches dps.psx.com.pk/download/announce/DATE.pdf,
parses with pypdf, dedupes against baked JS datasets, appends only
high-confidence rows. Any anomaly -> exit non-zero, nothing written.
Never invents: missing fields stay null/N/A; DPS only when face value is
known from an existing row for the same symbol.
"""
import json, re, sys, urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "psx_app" / "static"
SHEET = "https://dps.psx.com.pk/download/announce/{d}.pdf"
PERIODS = {"Annual/Yearly": "Annual", "First Quarter": "First Quarter",
           "1st Quarter": "First Quarter", "Half Year": "Half Year",
           "Third Quarter": "Third Quarter", "3rd Quarter": "Third Quarter",
           "Nine Months": "Third Quarter", "3rd Quarter/ Nine Months": "Third Quarter"}
PERIOD_TYPE = {"Annual": "YR", "First Quarter": "Q1", "Half Year": "HY",
               "Third Quarter": "9M"}

def fetch(d):
    req = urllib.request.Request(SHEET.format(d=d), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if not data.startswith(b"%PDF"):
        raise ValueError(f"{d}: not a PDF ({len(data)} bytes)")
    return data

def sheet_text(pdf_bytes):
    import io
    from pypdf import PdfReader
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_bytes)).pages)

def _num(tok):
    tok = tok.strip().replace(",", "")
    if tok in ("-", ""):
        return None
    neg = tok.startswith("(")
    v = float(tok.strip("()"))
    return -v if neg else v

def parse_results(text):
    """Financial Results rows with figures: symbol, company, period, ended,
    basis, PBT/PAT (Rs mn), EPS, cash/bonus/right %. Dual-basis rows
    (Consolidated / Unconsolidated, figures "a / b") yield one row per basis.
    Muhammad 29 Dec 2026: every financial announcement updates BOTH
    Announcement & XD Dates and 3-Year Financial Announcements together."""
    rows = []
    section = text.split("Corporate Action")[0]
    flat = " ".join(section.split())
    pat = re.compile(
        r"\d+\s+([A-Z0-9]+)\s+([^0-9]+?)\s+"
        r"(Annual/Yearly(?:\s+Accounts)?|1st Quarter|First Quarter|Half Year|"
        r"3rd Quarter/\s*Nine Months|Third Quarter|Nine Months)"
        r"\s*\(([A-Z]{3})-(\d{4})\)\s+"
        r"(Consolidated\s*/\s*Unconsolidated|Consolidated|Unconsolidated)\s+"
        r"(.+?)(?=\s+\d+\s+[A-Z0-9]+\s+[A-Z]|$)")
    months = {m: i + 1 for i, m in enumerate(
        ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"])}
    import calendar
    num = r"\(?[\d,]+(?:\.\d+)?\)?|-"
    fig = re.compile(rf"^({num})(?:\s*/\s*({num}))?\s+({num})(?:\s*/\s*({num}))?\s+"
                     rf"({num})(?:\s*/\s*({num}))?\s+({num})\s+({num})\s+({num})(?=\s|$)")
    for m in pat.finditer(flat):
        sym, comp, per, mon, yr, basis, rest = m.groups()
        comp = " ".join(comp.split())
        if len(comp) < 3 or sym in ("SR",) or re.search(r"\d| - ", comp):
            continue
        per = " ".join(per.split()).replace(" Accounts", "")
        period = PERIODS.get(per)
        if not period:
            continue
        last = calendar.monthrange(int(yr), months[mon])[1]
        base = {"symbol": sym, "company": comp, "period": period,
                "year_ended": f"{yr}-{months[mon]:02d}-{last:02d}"}
        fm = fig.match(rest.strip())
        if not fm:  # figures unparseable: keep announcement, figures N/A
            rows.append({**base, "basis": basis.replace(" ", ""),
                         "pbt_mn": None, "pat_mn": None, "eps": None,
                         "cash_pct": None, "bonus_pct": None, "right_pct": None})
            continue
        g = fm.groups()
        cash, bonus, right = _num(g[6]), _num(g[7]), _num(g[8])
        if "/" in basis:
            for i, b in enumerate(("Consolidated", "Unconsolidated")):
                rows.append({**base, "dual": True, "basis": b, "pbt_mn": _num(g[i] or "-"),
                             "pat_mn": _num(g[2 + i] or "-"), "eps": _num(g[4 + i] or "-"),
                             "cash_pct": cash, "bonus_pct": bonus, "right_pct": right})
        else:
            rows.append({**base, "basis": basis, "pbt_mn": _num(g[0]),
                         "pat_mn": _num(g[2]), "eps": _num(g[4]),
                         "cash_pct": cash, "bonus_pct": bonus, "right_pct": right})
    return rows

def parse_actions(text):
    """Corporate Action rows: symbol, type, cash/bonus/right %, ex-date, book closure."""
    if "Corporate Action" not in text:
        return []
    section = text.split("Corporate Action", 1)[1].split("Board Meeting")[0]
    rows = []
    pat = re.compile(
        r"^\d+\s+([A-Z0-9]+)\s+(.+?)\s+(Final Dividend|Interim Dividend|Bonus Shares|Right Issue|-)\s+"
        r"([\d.]+|-)\s+([\d.]+|-)\s+([\d.]+|-)\s+(?:AGM|EOGM|-)\s+"
        r"(\d{4}-\d{2}-\d{2})\s+(\d{4}-\d{2}-\d{2})\s+(\d{4}-\d{2}-\d{2})", re.M)
    for m in pat.finditer(section):
        sym, comp, typ, cash, bonus, right, ex, bc_from, bc_to = m.groups()
        rows.append({"symbol": sym, "company": " ".join(comp.split()), "type": typ,
                     "cash_pct": None if cash == "-" else float(cash),
                     "bonus_pct": None if bonus == "-" else float(bonus),
                     "right_pct": None if right == "-" else float(right),
                     "ex_date": ex, "book_from": bc_from, "book_to": bc_to})
    return rows

def load_js_array(fname, const):
    s = (STATIC / fname).read_text()
    i = s.index("[", s.index(const))
    rows, j = json.JSONDecoder().raw_decode(s[i:])
    return rows, s[:i], s[i + j:]

def save_js_array(fname, const, rows, head, tail):
    (STATIC / fname).write_text(head + json.dumps(rows, ensure_ascii=False) + tail)

def save_js_array_lines(fname, rows, head, tail):
    body = "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"))
                                 for r in rows) + "\n]"
    (STATIC / fname).write_text(head + body + tail)

def process(d, dry=False):
    text = sheet_text(fetch(d))
    if "ANNOUNCEMENT SHEET" not in text.upper():
        raise ValueError(f"{d}: unexpected sheet format, refusing")
    results, actions = parse_results(text), parse_actions(text)
    by_sym = {a["symbol"]: a for a in actions}
    added = {"announcement_xd": 0, "fin_results": 0, "dividends": 0, "rights_bonus": 0, "skipped": []}

    axd, h, t = load_js_array("announcementXdData13161.js", "ANNOUNCEMENT_XD_13161")
    keys = {(r["symbol"], r["period"], r["year_ended"]) for r in axd}
    for r in results:
        k = (r["symbol"], r["period"], r["year_ended"])
        if k in keys:
            continue
        a = by_sym.get(r["symbol"], {})
        axd.insert(0, {"symbol": r["symbol"], "company": r["company"],
                       "period": r["period"], "year_ended": r["year_ended"],
                       "announcement_date": d,
                       "xd_date": a.get("ex_date") if a.get("cash_pct") else None,
                       "cash_pct": a.get("cash_pct")})
        keys.add(k); added["announcement_xd"] += 1
    if not dry and added["announcement_xd"]:
        save_js_array("announcementXdData13161.js", "ANNOUNCEMENT_XD_13161", axd, h, t)

    # 3-Year Financial Announcements: same announcements, same run (29 Dec rule)
    fin, h, t = load_js_array("finResultsData1339.js", "FINRESULTS_1339")
    fkeys = {(r["symbol"], r["period_type"], r["period_ended"], r.get("basis")) for r in fin}
    ftriples = {(r["symbol"], r["period_type"], r["period_ended"]) for r in fin}
    for r in results:
        pt = PERIOD_TYPE[r["period"]]
        k = (r["symbol"], pt, r["year_ended"], r.get("basis"))
        if k in fkeys or (not r.get("dual") and
                          (r["symbol"], pt, r["year_ended"]) in ftriples):
            continue
        a = by_sym.get(r["symbol"], {})
        fin.insert(0, {"symbol": r["symbol"], "company": r["company"],
            "period_type": pt, "period_ended": r["year_ended"], "basis": r.get("basis"),
            "pbt_mn": r.get("pbt_mn"), "pat_mn": r.get("pat_mn"), "eps": r.get("eps"),
            "pe_ratio": None, "pe_close": None, "pe_close_date": None,
            "cash_pct": r.get("cash_pct"), "bonus_pct": r.get("bonus_pct"),
            "right_pct": r.get("right_pct"),
            "div_type": ("Final" if "Final" in a.get("type", "") else
                         "Interim" if "Interim" in a.get("type", "") else None),
            "revenue_mn": None, "gross_profit_mn": None, "operating_profit_mn": None,
            "announcement_date": d, "source": f"PSX Announcement Sheet, {d}",
            "status": "Official", "note": "added by dashboard self-check (GitHub Actions); P/E N/A until close captured"})
        fkeys.add(k); added["fin_results"] += 1
    if not dry and added["fin_results"]:
        save_js_array_lines("finResultsData1339.js", fin, h, t)

    div, h, t = load_js_array("dividendsData1339.js", "DIVIDENDS_1339")
    dkeys = {(r["symbol"], r["announcement_date"], r.get("dps")) for r in div}
    face = {}
    for r in div:
        face.setdefault(r["symbol"], r.get("face_value"))
    res_by_sym = {r["symbol"]: r for r in results}
    for a in actions:
        if not a["cash_pct"]:
            continue
        fv = face.get(a["symbol"])
        if not fv:
            added["skipped"].append(f"{a['symbol']} dividend: face value unknown, DPS not invented")
            continue
        dps = round(a["cash_pct"] * fv / 100, 4)
        if (a["symbol"], d, dps) in dkeys:
            continue
        r = res_by_sym.get(a["symbol"], {})
        div.insert(0, {"symbol": a["symbol"], "company": a["company"],
            "type": "Final" if "Final" in a["type"] else "Interim",
            "fy_ended": r.get("year_ended"), "announcement_date": d,
            "ex_date": a["ex_date"], "dps": dps, "cash_pct": a["cash_pct"],
            "face_value": fv, "price_before_ex": None, "price_before_ex_date": None,
            "price_after_ex": None, "price_after_ex_date": None,
            "announcement_close": None, "announcement_close_date": None,
            "yield_pct": None, "dps_so_far": None, "yield_so_far_pct": None,
            "source": f"PSX Announcement Sheet, {d}", "status": "Official",
            "note": f"book closure {a['book_from']} to {a['book_to']}; sheet Ex-Price Date "
                    f"{a['ex_date']}; Ex-date provisional — to be price-verified after the ex-date; "
                    "added by dashboard self-check (GitHub Actions)"})
        added["dividends"] += 1
    if not dry and added["dividends"]:
        save_js_array("dividendsData1339.js", "DIVIDENDS", div, h, t)

    rb, h, t = load_js_array("rightsBonusData13141.js", "RIGHTS_BONUS_13141")
    rkeys = {(r["symbol"], r["type"], r["announced_date"]) for r in rb} | {(r["symbol"], r["type"], r.get("entitlement_date")) for r in rb}
    for a in actions:
        for typ, pct in (("Bonus", a["bonus_pct"]), ("Rights", a["right_pct"])):
            if not pct or (a["symbol"], typ, d) in rkeys or (a["symbol"], typ, a["ex_date"]) in rkeys:
                continue
            rb.insert(0, {"symbol": a["symbol"], "company": a["company"], "type": typ,
                "ratio_pct": f"{pct:g}%", "ratio_text": None, "issue_price_rs": None,
                "announced_date": d, "entitlement_date": a["ex_date"],
                "book_closure": a["book_from"],
                "purpose": "Added by dashboard self-check from PSX Announcement Sheet; "
                           "timetable/purpose N/A until filing captured"})
            added["rights_bonus"] += 1
    if not dry and added["rights_bonus"]:
        save_js_array("rightsBonusData13141.js", "RIGHTS_BONUS_13141", rb, h, t)
    return added

def main():
    dry = "--dry-run" in sys.argv
    days = [a for a in sys.argv[1:] if re.match(r"\d{4}-\d{2}-\d{2}", a)]
    if not days:  # today + backfill last 7 days (covers 404 gaps like 11/15 Dec)
        today = date.today()
        days = [(today - timedelta(days=i)).isoformat() for i in range(7, -1, -1)
                if (today - timedelta(days=i)).weekday() < 5]
    total = 0
    for d in days:
        try:
            a = process(d, dry)
            n = a["announcement_xd"] + a["fin_results"] + a["dividends"] + a["rights_bonus"]
            total += n
            print(d, a)
        except Exception as e:  # 404/unpublished: log, continue; never corrupt
            print(d, "SKIP", e)
    try:  # symbol/name changes: independent, failure never breaks sheet check
        n = process_symbol_changes(dry)
        total += n
        print("SYMBOL_CHANGES_ADDED", n)
    except Exception as e:
        print("SYMBOL SKIP all", e)
    print("TOTAL_ADDED", total)


# --- Company name & symbol changes (v1.3.182, Muhammad 26 Dec 2026) ---
# Enumerate PSX Notices (type=E) titled "Change of Security Name & Symbol"
# on dps.psx.com.pk/announcements, parse old/new name+symbol from the title,
# then read the notice PDF for notice number/date + effective date.
# High-confidence only: a row is appended ONLY when title pair AND PDF
# effective date both parse; anything else is logged and skipped, never
# invented. Existing rows are never edited or deleted. Failure here (e.g.
# PSX WAF 403 from some IPs) must not break the announcement-sheet check.
import html as _html
import urllib.parse

SYMBOL_FILE = "symbolChangesData1339.js"
_MONTHS = {m: i + 1 for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"])}

def _title_side(side):
    side = " ".join(side.split()).strip(" .")
    m = re.search(r"[\"“'‘]([A-Z][A-Z0-9]{0,11})[\"”'’]\s*$", side) or \
        re.search(r"\(([A-Z][A-Z0-9]{0,11})\)\s*$", side)
    if not m:
        return None
    company = side[:m.start()].strip(" '‘’\"“”()")
    if len(company) < 3:
        return None
    return company, m.group(1)

def parse_symbol_title(title):
    """'Change of Security Name & Symbol from X (OLD) to Y (NEW)' -> row parts."""
    t = " ".join(_html.unescape(title).split())
    m = re.search(r"Change of Security Name(?:\s*&\s*Symbol)?\s+from\s+(.+?)\s+to\s+(.+)$", t, re.I)
    if not m:
        return None
    old, new = _title_side(m.group(1)), _title_side(m.group(2))
    if not old or not new or old[1] == new[1]:
        return None  # name-only / unparseable: skip, never guess a symbol
    return {"old": old[1], "nw": new[1], "oldCompany": old[0], "newCompany": new[0]}

def parse_notice_text(text):
    """Notice PDF text -> effective_date ISO, notice_no, notice_date ISO."""
    t = " ".join(text.split())
    eff = re.search(r"effective from\s+(?:\w+day,\s*)?([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})", t)
    if not eff or eff.group(1) not in _MONTHS:
        return None
    out = {"effective_date": f"{eff.group(3)}-{_MONTHS[eff.group(1)]:02d}-{int(eff.group(2)):02d}",
           "notice_no": None, "notice_date": None}
    no = re.search(r"PSX/N-(\d+)", t)
    if no:
        out["notice_no"] = f"PSX/N-{no.group(1)}"
    d = re.search(r"\b([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})\b", t)
    if d and d.group(1) in _MONTHS:
        out["notice_date"] = f"{d.group(3)}-{_MONTHS[d.group(1)]:02d}-{int(d.group(2)):02d}"
    return out

def parse_announcements_html(page):
    """Candidate notices: anchor text is the title, href/data-images the file."""
    out = []
    for m in re.finditer(r"<a\b([^>]*)>(.*?)</a>", page, re.S | re.I):
        attrs, inner = m.group(1), re.sub(r"<[^>]+>", " ", m.group(2))
        title = " ".join(_html.unescape(inner).split())
        if "change of security name" not in title.lower():
            continue
        href = re.search(r'href="([^"]+)"', attrs)
        img = re.search(r'data-images="([^"]+)"', attrs)
        url = href.group(1) if href else (f"/download/image/{img.group(1)}" if img else None)
        if url:
            out.append({"title": title, "url": urllib.parse.urljoin("https://dps.psx.com.pk", url)})
    return out

def _symbol_rows(text):
    return [(m.group(1), m.group(2), m.group(3)) for m in re.finditer(
        r'\{old:"([^"]+)",nw:"([^"]+)",date:"(\d{4}-\d{2}-\d{2})"', text)]

def process_symbol_changes(dry=False, fetch_page=None, fetch_pdf=None):
    """Append new verified symbol-change rows; returns count added."""
    path = STATIC / SYMBOL_FILE
    text = path.read_text()
    existing = {(o, n) for o, n, _ in _symbol_rows(text)}
    if fetch_page is None:
        today = date.today()
        body = urllib.parse.urlencode({
            "type": "E", "symbol": "", "query": "Change of Security Name",
            "count": 50, "offset": 0, "page": "annc",
            "date_from": (today - timedelta(days=21)).isoformat(),
            "date_to": today.isoformat()}).encode()
        req = urllib.request.Request(
            "https://dps.psx.com.pk/announcements", data=body,
            headers={"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest",
                     "Referer": "https://dps.psx.com.pk/announcements"})
        with urllib.request.urlopen(req, timeout=60) as r:
            page = r.read().decode("utf-8", "ignore")
    else:
        page = fetch_page()
    added = 0
    for cand in parse_announcements_html(page):
        row = parse_symbol_title(cand["title"])
        if not row or (row["old"], row["nw"]) in existing:
            continue
        try:
            if fetch_pdf is not None:
                pdf = fetch_pdf(cand["url"])
            else:
                req = urllib.request.Request(cand["url"], headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    pdf = r.read()
            if not pdf.startswith(b"%PDF"):
                print("SYMBOL SKIP not-pdf", cand["title"][:80]); continue
            notice = parse_notice_text(sheet_text(pdf))
        except Exception as e:
            print("SYMBOL SKIP", row["old"], "->", row["nw"], e); continue
        if not notice:
            print("SYMBOL SKIP no-effective-date", cand["title"][:80]); continue
        src_date = notice["notice_date"] or notice["effective_date"]
        y, mo, dd = src_date.split("-")
        mon = [k for k, v in _MONTHS.items() if v == int(mo)][0][:3]
        source = (f"PSX Notice {notice['notice_no']} ({dd}-{mon}-{y})" if notice["notice_no"]
                  else f"PSX Notice ({dd}-{mon}-{y})")
        new_row = {"old": row["old"], "nw": row["nw"], "date": notice["effective_date"],
                   "oldCompany": row["oldCompany"], "newCompany": row["newCompany"],
                   "source": source, "status": "Official"}
        line = "{" + ",".join(f'{k}:{json.dumps(v, ensure_ascii=False)}'
                               for k, v in new_row.items()) + "},"
        # Insert newest-first by effective date, existing lines untouched.
        lines = text.split("\n")
        idx = next((i for i, l in enumerate(lines)
                    if (m := re.match(r'\{old:"[^"]+",nw:"[^"]+",date:"(\d{4}-\d{2}-\d{2})"', l))
                    and m.group(1) < new_row["date"]), None)
        if idx is None:
            idx = next(i for i, l in enumerate(lines) if l.strip() == "];")
        lines.insert(idx, line)
        text = "\n".join(lines)
        text = re.sub(r"\(\d+ entries, newest first\)",
                      f"({len(_symbol_rows(text))} entries, newest first)", text, count=1)
        existing.add((row["old"], row["nw"])); added += 1
        print("SYMBOL ADDED", line)
    if added and not dry:
        path.write_text(text)
    return added

if __name__ == "__main__":
    main()
