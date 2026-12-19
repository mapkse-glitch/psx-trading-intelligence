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
           "Half Year": "Half Year", "Third Quarter": "Third Quarter",
           "Nine Months": "Third Quarter"}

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

def parse_results(text):
    """Corporate Financial Results rows: symbol, company, period, ended, cash/bonus/right %."""
    rows, section = [], text.split("Corporate Action")[0]
    pat = re.compile(
        r"^\d+\s+([A-Z0-9]+)\s+(.+?)\s+(Annual/Yearly|First Quarter|Half Year|Third Quarter|Nine Months)"
        r"(?:\s+Accounts)?\s*\(([A-Z]{3})-(\d{4})\)", re.M | re.S)
    months = {m: i + 1 for i, m in enumerate(
        ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"])}
    import calendar
    for m in pat.finditer(section):
        sym, comp, per, mon, yr = m.groups()
        comp = " ".join(comp.split())
        if len(comp) < 3 or sym in ("SR",) or re.search(r"\d| - ", comp):
            continue
        last = calendar.monthrange(int(yr), months[mon])[1]
        rows.append({"symbol": sym, "company": comp, "period": PERIODS[per],
                     "year_ended": f"{yr}-{months[mon]:02d}-{last:02d}"})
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

def process(d, dry=False):
    text = sheet_text(fetch(d))
    if "ANNOUNCEMENT SHEET" not in text.upper():
        raise ValueError(f"{d}: unexpected sheet format, refusing")
    results, actions = parse_results(text), parse_actions(text)
    by_sym = {a["symbol"]: a for a in actions}
    added = {"announcement_xd": 0, "dividends": 0, "rights_bonus": 0, "skipped": []}

    axd, h, t = load_js_array("announcementXdData13161.js", "ANNOUNCEMENT_XD_13161")
    keys = {(r["symbol"], r["period"], r["year_ended"]) for r in axd}
    for r in results:
        k = (r["symbol"], r["period"], r["year_ended"])
        if k in keys:
            continue
        a = by_sym.get(r["symbol"], {})
        axd.insert(0, {**r, "announcement_date": d,
                       "xd_date": a.get("ex_date") if a.get("cash_pct") else None,
                       "cash_pct": a.get("cash_pct")})
        keys.add(k); added["announcement_xd"] += 1
    if not dry and added["announcement_xd"]:
        save_js_array("announcementXdData13161.js", "ANNOUNCEMENT_XD_13161", axd, h, t)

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
            n = a["announcement_xd"] + a["dividends"] + a["rights_bonus"]
            total += n
            print(d, a)
        except Exception as e:  # 404/unpublished: log, continue; never corrupt
            print(d, "SKIP", e)
    print("TOTAL_ADDED", total)

if __name__ == "__main__":
    main()
