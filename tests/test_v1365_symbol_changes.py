"""Symbol Changes tab (5th Records tab): 180 rows, date-aware Upcoming badge,
single-page pagination hidden (v1.3.65).

v1.3.65: the LOTCHEM -> NOVENTRA Records badge is date-aware (it was stuck on
"Upcoming" from a static note); 4 verified rows added (SMBL -> BML, SHEL -> WAFI,
ICI -> LCI, HSM -> TCORP); pagination controls hide when a table fits on one
page (also in Split Shares, Financials, and the other Records tabs).
"""
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"
SYM_DIR = Path.home() / "workspace" / "psx-symbol-changes"
VERIFIED = SYM_DIR / "symbol_changes_verified.json"


def _load_data_file():
    # The data file is a JS literal (bare keys), not JSON — parse it with node.
    proc = subprocess.run(
        ["node", "-e",
         "const fs=require('fs');"
         f"eval(fs.readFileSync('{STATIC}/symbolChangesData1339.js','utf8')"
         "+'\\n;console.log(JSON.stringify(SYMBOL_CHANGES_1339));');"],
        capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _to_verified(r):
    out = {"old_symbol": r["old"], "new_symbol": r["nw"], "effective_date": r["date"],
           "old_company": r["oldCompany"], "new_company": r["newCompany"],
           "source": r["source"], "status": r["status"]}
    if "note" in r:
        out["note"] = r["note"]
    return out


def test_data_file_matches_verified_json():
    rows = _load_data_file()
    verified = json.loads(VERIFIED.read_text())
    assert len(rows) == len(verified) == 180
    assert [_to_verified(r) for r in rows] == sorted(verified, key=lambda r: r["effective_date"], reverse=True)
    assert sum(1 for r in rows if r["status"] == "Official") == 137
    assert sum(1 for r in rows if r["status"] == "Archive-only") == 43
    keys = [(r["old"], r["nw"], r["date"]) for r in rows]
    assert len(keys) == len(set(keys))
    for r in rows:
        assert r["old"] and r["nw"] and r["date"]
        assert r["oldCompany"] and r["newCompany"] and r["source"]


def test_four_new_rows_and_completed_chains():
    rows = _load_data_file()
    by_old = {r["old"]: r for r in rows}
    expected = {
        "SMBL": ("BML", "2023-11-27", "Summit Bank Limited", "Bank Makramah Limited"),
        "SHEL": ("WAFI", "2025-03-03", "Shell Pakistan Limited", "Wafi Energy Pakistan Limited"),
        "ICI": ("LCI", "2023-01-13", "ICI Pakistan Limited", "Lucky Core Industries Limited"),
        "HSM": ("TCORP", "2022-08-05", "Husein Sugar Mills Limited", "Tariq Corporation Limited"),
    }
    for old, (new, date, old_co, new_co) in expected.items():
        r = by_old[old]
        assert (r["nw"], r["date"], r["oldCompany"], r["newCompany"]) == (new, date, old_co, new_co)
        assert r["status"] == "Official"
    # The new rows complete two chains that were open before.
    assert by_old["AHBL"]["nw"] == "SMBL" and by_old["SMBL"]["nw"] == "BML"
    assert by_old["HUSS"]["nw"] == "HSM" and by_old["HSM"]["nw"] == "TCORP"
    # EFGH -> IMS (court-sanctioned merger, not a rename) stays out.
    assert "EFGH" not in by_old


def _run_symbol_changes(tmp_path, fixed_date):
    """Render the real tab in node with app-like stubs and a pinned client date."""
    harness = tmp_path / "symbol_changes_harness.js"
    harness.write_text(
        "const fs=require('fs');\n"
        "const h=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');\n"
        "const fmtNum=v=>v==null?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});\n"
        "const fmtInt=v=>Number(v).toLocaleString('en-US');\n"
        "const fmtDate=d=>d||'';\n"
        "const plural1339=(n,singular,plural)=>Number(n)===1?singular:(plural||singular+'s');\n"
        "const recordsTabs1339=()=>'';\n"
        "const enhanceWorkspace=()=>{};\n"
        "globalThis.fetch=undefined;\n"
        "const RealDate=Date;const FIXED=process.argv[2];\n"
        "function FixedDate(...a){if(a.length===0)return new RealDate(FIXED+'T12:00:00');return new RealDate(...a);}\n"
        "FixedDate.now=()=>new RealDate(FIXED+'T12:00:00').getTime();\n"
        "FixedDate.parse=RealDate.parse;FixedDate.UTC=RealDate.UTC;\n"
        "global.Date=FixedDate;\n"
        f"const srcSym=fs.readFileSync('{STATIC}/symbolChangesData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/symbolChanges1339.js','utf8');\n"
        f"const srcDiv=fs.readFileSync('{STATIC}/dividendsData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/dividends1339.js','utf8');\n"
        f"const srcSplit=fs.readFileSync('{STATIC}/shareSplitsData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/shareSplits1339.js','utf8');\n"
        "const container={innerHTML:''};\n"
        "eval(srcSym+'\\n;renderSymbolChanges1339(container);outAll=container.innerHTML;');\n"
        "eval(srcSym+'\\n;symbolChanges1339.search=\"wafi\";renderSymbolChanges1339(container);outWafi=container.innerHTML;');\n"
        "eval(srcSym+'\\n;symbolChanges1339.chain=\"NOVENTRA\";renderSymbolChanges1339(container);outChain=container.innerHTML;');\n"
        "eval(srcDiv+'\\n;dividends1339.search=\"sngp\";renderDividends1339(container);outDivSngp=container.innerHTML;');\n"
        "eval(srcDiv+'\\n;renderDividends1339(container);outDivAll=container.innerHTML;');\n"
        "eval(srcSplit+'\\n;shareSplits1339.search=\"beco\";renderShareSplits1339(container);outSplitBeco=container.innerHTML;');\n"
        "eval(srcSplit+'\\n;renderShareSplits1339(container);outSplitAll=container.innerHTML;');\n"
        "console.log(JSON.stringify({outAll,outWafi,outChain,outDivSngp,outDivAll,outSplitBeco,outSplitAll}));\n"
    )
    proc = subprocess.run(["node", str(harness), fixed_date], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_badge_is_date_aware(tmp_path):
    js = (STATIC / "symbolChanges1339.js").read_text()
    # No static-note check anywhere in the renderer any more.
    assert "note.includes('Upcoming')" not in js
    assert "r.date>today" in js
    # On the effective date itself (29 Dec 2026, ACPL/LSEVL v1.3.182) no badge.
    out = _run_symbol_changes(tmp_path, "2026-12-29")
    assert "180 changes · 137 Official · 43 Archive-only" in out["outAll"]
    assert "FALCON" in out["outAll"] and "MVL" in out["outAll"]
    assert "Upcoming" not in out["outAll"]
    assert "Upcoming" not in out["outChain"]
    # The day before, those rows are still upcoming.
    out = _run_symbol_changes(tmp_path, "2026-12-28")
    assert "Upcoming" in out["outAll"]
    assert "Upcoming" in out["outChain"]


def test_pagination_hidden_on_single_page(tmp_path):
    out = _run_symbol_changes(tmp_path, "2026-11-30")
    # Unfiltered (180 rows, 4 pages): pagination is shown.
    assert "Page 1 of 4" in out["outAll"]
    assert "Previous" in out["outAll"] and "Next" in out["outAll"]
    # Single-page results: no Previous/Next and no "Page 1 of 1".
    for key in ("outWafi", "outDivSngp", "outSplitBeco"):
        assert "Previous" not in out[key], key
        assert "Next" not in out[key], key
        assert "Page 1 of 1" not in out[key], key
    assert "1 matching change" in out["outWafi"]
    assert "1 matching changes" not in out["outWafi"]
    assert "6 matching dividends" in out["outDivSngp"]
    assert "1 matching split" in out["outSplitBeco"]
    assert "1 matching splits" not in out["outSplitBeco"]
    # The multi-page tabs still paginate when there is more than one page.
    assert "Page 1 of 29" in out["outDivAll"]
    # The other Records renderers carry the same guard (rendered by the same
    # pattern; their tables are fed by the live API, not a static data file).
    for name in ("records1339.js", "companyRecords1339.js"):
        assert "pages<=1?'':" in (STATIC / name).read_text() or "r.pages<=1?'':" in (STATIC / name).read_text(), name


def test_tab_wired_into_records_and_index():
    records = (STATIC / "records1339.js").read_text()
    assert "['symbolchanges','CompanyName&SymbolChanges']" in records.replace(" ", "")
    assert "renderSymbolChanges1339(container)" in records
    html = (STATIC / "index.html").read_text()
    assert '<script src="/symbolChangesData1339.js?v=1.3.65"></script>' in html
    assert '<script src="/symbolChanges1339.js?v=1.3.66"></script>' in html
    assert html.index("symbolChangesData1339.js") < html.index("symbolChanges1339.js") < html.index("records1339.js")
    main = (REPO / "psx_app" / "main.py").read_text()
    assert main.count('"1.3.174"') == 6
    assert '"1.3.88"' not in main
