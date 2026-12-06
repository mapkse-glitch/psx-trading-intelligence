"""Dividend So Far (FY) column + 3-Year Dividend History tab (v1.3.74).

- build_dividends_full.py computes dps_so_far (running DPS within a
  (symbol, financial year), ordered by announcement_date then ex-date) and
  yield_so_far_pct (running DPS / Price Before Ex, 2 dp, like yield_pct).
- Financials gains a 13th column, "Dividend So Far (FY)", plus a
  "Dividend So Far in FY" row in the detail card.
- 09 Records gains an 8th tab, "3-Year Dividend History": announcements
  from 2024–2026 out of the same DIVIDENDS_1339 data (no second copy).

Note on counts: the round brief quoted 354 + 31 + 353 = 738 for the window,
but those are ex-date years. The window is defined by announcement year:
2024: 349, 2025: 37, 2026: 344 — 730 rows. Likewise PAKT has 14 rows in the
dataset (not 5); its accumulated sequence below is the real one.
"""
import json
import subprocess
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"
DIV_DIR = Path.home() / "workspace" / "psx-dividends"


def _load_data_file():
    text = (STATIC / "dividendsData1339.js").read_text()
    body = text.split("const DIVIDENDS_1339=", 1)[1].strip()
    assert body.endswith("];")
    return json.loads(body[:-1])


def _by_symbol(rows, symbol):
    return sorted(
        [r for r in rows if r["symbol"] == symbol],
        key=lambda r: (r.get("fy_ended") or "", r["announcement_date"], r["ex_date"]),
    )


def test_so_far_accumulation_sngp():
    rows = _load_data_file()
    sngp = _by_symbol(rows, "SNGP")
    assert len(sngp) == 6
    # (ex-date, dps, dps_so_far, yield_so_far_pct) — hand-checked:
    # FY 2021-06-30 is a lone Final (5.00); FY 2022-06-30 accumulates
    # Interim 2.50 then Final 1.50 = 4.00; the rest are lone Finals.
    assert [(r["ex_date"], r["dps"], r["dps_so_far"], r["yield_so_far_pct"])
            for r in sngp] == [
        ("2022-07-22", 5.0, 5.0, 13.74),
        ("2022-10-06", 2.5, 2.5, 7.27),
        ("2023-07-24", 1.5, 4.0, 8.91),
        ("2024-08-12", 4.5, 4.5, 6.32),
        ("2025-11-19", 3.0, 3.0, 2.48),
        ("2026-11-19", 3.0, 3.0, 3.17),
    ]


def test_so_far_accumulation_pakt():
    rows = _load_data_file()
    pakt = _by_symbol(rows, "PAKT")
    assert len(pakt) == 14
    # FY 2022-12-31: 10.00 then 20.00. FY 2023-12-31: 10.00 then 32.00.
    # FY 2024-12-31: 30.00, 60.00, 95.00, 125.00. FY 2026-12-31:
    # 35.00, 70.00, 105.00, 155.00. FY 2021 and FY 2025 are lone rows.
    assert [(r["ex_date"], r["dps"], r["dps_so_far"], r["yield_so_far_pct"])
            for r in pakt] == [
        ("2022-04-13", 28.0, 28.0, 2.64),
        ("2022-08-05", 10.0, 10.0, 1.05),
        ("2022-10-28", 10.0, 20.0, 2.29),
        ("2023-11-03", 10.0, 10.0, 1.16),
        ("2023-12-28", 22.0, 32.0, 2.91),
        ("2024-07-01", 30.0, 30.0, 2.7),
        ("2024-08-16", 30.0, 60.0, 6.17),
        ("2024-09-16", 35.0, 95.0, 10.23),
        ("2024-10-30", 30.0, 125.0, 9.77),
        ("2025-10-30", 20.0, 20.0, 1.25),
        ("2026-03-27", 35.0, 35.0, 2.7),
        ("2026-05-08", 35.0, 70.0, 4.82),
        ("2026-08-13", 35.0, 105.0, 7.19),
        ("2026-11-06", 50.0, 155.0, 10.27),
    ]


def test_so_far_matches_independent_recompute():
    rows = _load_data_file()
    groups = {}
    for r in rows:
        if r.get("fy_ended") is not None:
            groups.setdefault((r["symbol"], r["fy_ended"]), []).append(r)
    for grp in groups.values():
        grp.sort(key=lambda r: (r["announcement_date"], r["ex_date"]))
        running = 0.0
        for r in grp:
            running = round(running + r["dps"], 4)
            assert r["dps_so_far"] == running, r
            expected = (round(running / r["price_before_ex"] * 100, 2)
                        if r.get("price_before_ex") else None)
            assert r["yield_so_far_pct"] == expected, r


def test_so_far_null_handling():
    rows = _load_data_file()
    # The 6 rows with no fy_ended get null for both new fields.
    fy_null = [r for r in rows if r.get("fy_ended") is None]
    assert sorted((r["symbol"], r["ex_date"]) for r in fy_null) == [
        ("ACIETF", "2024-06-26"), ("ALTN", "2023-11-17"),
        ("HBLTETF", "2024-06-25"), ("HGFA", "2024-06-26"),
        ("HIFA", "2024-06-26"), ("PHDL", "2024-07-12")]
    assert len(fy_null) == 6
    for r in fy_null:
        assert r["dps_so_far"] is None and r["yield_so_far_pct"] is None, r
    # No usable price: yield So Far is null, but the accumulated DPS itself
    # is still known (GIL and MSOTPS have fy_ended on every row).
    for sym in ("GIL", "MSOTPS"):
        sym_rows = [r for r in rows if r["symbol"] == sym]
        assert len(sym_rows) == 3
        for r in sym_rows:
            assert r["price_before_ex"] is None
            assert r["dps_so_far"] is not None and r["dps_so_far"] == r["dps"]
            assert r["yield_so_far_pct"] is None
    # DPS recorded to 4 dp stays exact: JSGBETF FY 2024-12-31 accumulates
    # 2.1045 then 2.7322 = 4.8367 (not a 2-dp-rounded 4.84).
    jsg = _by_symbol(rows, "JSGBETF")
    jsg_fy24 = [r for r in jsg if r["fy_ended"] == "2024-12-31"]
    assert [(r["dps"], r["dps_so_far"]) for r in jsg_fy24] == [
        (2.1045, 2.1045), (2.7322, 4.8367)]


def test_build_script_outputs_1412_with_new_fields(tmp_path):
    proc = subprocess.run(
        ["/tmp/psx-venv/bin/python", str(DIV_DIR / "build_dividends_full.py")],
        capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    assert "1412 rows" in proc.stdout
    rows = _load_data_file()
    assert len(rows) == 1412
    for r in rows:
        assert "dps_so_far" in r and "yield_so_far_pct" in r, r
    assert sum(1 for r in rows if r["dps_so_far"] is not None) == 1406
    header = (STATIC / "dividendsData1339.js").read_text().splitlines()[:12]
    assert any("dps_so_far" in line for line in header)
    assert any("yield_so_far_pct" in line for line in header)


def test_three_year_window_counts():
    rows = _load_data_file()
    window = [r for r in rows if r["announcement_date"][:4] in ("2024", "2025", "2026")]
    # Announcement years (not ex-date years): 2024: 349, 2025: 37, 2026: 344.
    assert dict(Counter(r["announcement_date"][:4] for r in window)) == {
        "2024": 349, "2025": 37, "2026": 344}
    assert len(window) == 730
    companies = sorted({r["symbol"] for r in window})
    assert len(companies) == 261
    assert companies[0] == "AABS"
    assert "PAKT" in companies and "SNGP" in companies
    # (symbol, company-name) pairs number 274, not 261: 13 symbols carry
    # variant spellings in the source data (e.g. MARI's rename, SCBPL's two
    # name forms). The dropdown is keyed by symbol, so it lists 261.
    # Nothing outside 2024–2026 leaks into the window.
    assert all(r["announcement_date"][:4] in ("2024", "2025", "2026") for r in window)
    # 2025 is thin because Jan–Oct 2025 is unresearched, not because
    # companies stopped paying: 2025 has announcements in Nov–Dec only.
    assert sorted({r["announcement_date"][:7] for r in window
                   if r["announcement_date"][:4] == "2025"}) == [
        "2025-10", "2025-11", "2025-12"]


def test_version_bump_1374():
    main = (REPO / "psx_app" / "main.py").read_text()
    assert main.count('"1.3.74"') == 6
    assert '"1.3.73"' not in main
    html = (STATIC / "index.html").read_text()
    assert 'psx-build-version" content="1.3.74' in html
    assert "Trading workspace · v1.3.74" in html
    assert '<script src="/app.js?v=1.3.73"></script>' in html
    for name in ("dividendsData1339.js", "dividends1339.js", "records1339.js"):
        assert f'<script src="/{name}?v=1.3.74"></script>' in html, name


def test_history_tab_wired_into_records():
    records = (STATIC / "records1339.js").read_text()
    assert "['divhistory','3-YearDividendHistory']" in records.replace(" ", "")
    assert "s.tab==='divhistory'" in records
    assert "renderDivHistory1339(container)" in records
    js = (STATIC / "dividends1339.js").read_text()
    for fragment in ("divHistory1339", "divHistoryWindow1339",
                     "divHistoryCompanies1339", "divHistorySet1339",
                     "divHistorySearch1339", "divHistorySort1339",
                     "divHistoryDetail1339", "divhistory-search1339",
                     "dividendsHeadsHtml1339", "dividendsRowHtml1339",
                     "dividendsDetailHtml1339", "dividendsSoFarCell1339",
                     "Dividend So Far (FY)", "Dividend So Far in FY",
                     "2025 looks thin", "Jan–Oct 2025",
                     "All companies", "3-Year Dividend History"):
        assert fragment in js, fragment
    # The history tab reuses the same data file — no second copy exists.
    assert not (STATIC / "divHistoryData1339.js").exists()
    assert "DIVIDENDS_1339" in js
    # Both tabs render through the shared builders.
    assert "dividendsHeadsHtml1339(s,'dividendsSort1339')" in js
    assert "dividendsHeadsHtml1339(s,'divHistorySort1339')" in js


def _run_renderers(tmp_path):
    """Render both dividend tabs in node with app-like stubs."""
    harness = tmp_path / "divhistory_harness.js"
    harness.write_text(
        "const fs=require('fs');\n"
        "const h=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');\n"
        "const fmtNum=v=>v==null?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});\n"
        "const fmtInt=v=>Number(v).toLocaleString('en-US');\n"
        "const fmtDate=d=>d||'';\n"
        "const plural1339=(n,singular,plural)=>Number(n)===1?singular:(plural||singular+'s');\n"
        "const recordsTabs1339=()=>'';\n"
        "const enhanceWorkspace=()=>{};\n"
        f"const src=fs.readFileSync('{STATIC}/dividendsData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/dividends1339.js','utf8');\n"
        "const container={innerHTML:''};\n"
        "const document={getElementById:()=>container};\n"
        "eval(src+'\\n;renderDividends1339(container);outFin=container.innerHTML;');\n"
        "eval(src+'\\n;dividends1339.search=\"sngp\";renderDividends1339(container);outFinSngp=container.innerHTML;');\n"
        "eval(src+'\\n;dividendsDetail1339(\"SNGP\",\"2026-11-19\");outFinDetail=container.innerHTML;');\n"
        "eval(src+'\\n;renderDivHistory1339(container);outHist=container.innerHTML;');\n"
        "eval(src+'\\n;divHistory1339.company=\"PAKT\";renderDivHistory1339(container);outHistPakt=container.innerHTML;');\n"
        "eval(src+'\\n;divHistory1339.year=\"2025\";renderDivHistory1339(container);outHist2025=container.innerHTML;');\n"
        "eval(src+'\\n;divHistoryDetail1339(\"PAKT\",\"2026-11-06\");outHistDetail=container.innerHTML;');\n"
        "console.log(JSON.stringify({outFin,outFinSngp,outFinDetail,outHist,outHistPakt,outHist2025,outHistDetail}));\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_renderer_output(tmp_path):
    out = _run_renderers(tmp_path)
    # Financials: the new column renders; the SNGP FY 2022-06-30 Final row
    # shows the accumulated 4.00 with its yield 8.91%.
    assert "Dividend So Far (FY)" in out["outFin"]
    assert "Yield 8.91%" in out["outFinSngp"]
    assert "Yield 13.74%" in out["outFinSngp"]
    # Detail card: the new row shows the same accumulated figure.
    assert "Dividend So Far in FY" in out["outFinDetail"]
    assert "Rs. 3.00 (Yield 3.17%)" in out["outFinDetail"]
    # History tab: honest scope, counts and the 2025 gap in the intro.
    assert "730 announcements · 261 companies" in out["outHist"]
    assert "349 in 2024, 37 in 2025, 344 in 2026" in out["outHist"]
    assert "Jan–Oct 2025" in out["outHist"]
    assert "Page 1 of 15 · 730 matching announcements" in out["outHist"]
    # Company dropdown lists every window company as "SYMBOL — Company Name".
    assert "All companies" in out["outHist"]
    assert "PAKT — Pakistan Tobacco Company Limited" in out["outHist"]
    assert 'value="PAKT"' in out["outHist"]
    # Selecting PAKT shows only its 9 window rows on one page — no
    # Previous/Next controls (the pagination-hide rule).
    assert "9 matching announcements" in out["outHistPakt"]
    assert "Previous" not in out["outHistPakt"]
    assert "Next" not in out["outHistPakt"]
    assert "Page 1 of" not in out["outHistPakt"]
    # Year filter 2025 shows the thin year: 37 announcements, one page.
    assert "37 matching announcements" in out["outHist2025"]
    assert "Previous" not in out["outHist2025"]
    # History detail card is the same card, with the accumulated FY total:
    # PAKT FY 2026-12-31 ends at 155.00 (Yield 10.27%).
    assert "Dividend So Far in FY" in out["outHistDetail"]
    assert "Rs. 155.00 (Yield 10.27%)" in out["outHistDetail"]
    assert "Pakistan Tobacco Company Limited" in out["outHistDetail"]
