"""Financials tab (7th Records tab): full 5-year dividend dataset, baked prices, wiring.

v1.3.64: the tab now carries the merged dataset — 381 verified rows
(announcements 27 Oct 2025 - 11 Nov 2026) plus 1,031 continuation rows
(Dec 2021 - Jan 2025) = 1,412 rows. One continuation row (ASLCPS, announced
Oct 2022) is excluded: no ex-date could be established anywhere.
"""
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"
DIV_DIR = Path.home() / "workspace" / "psx-dividends"
VERIFIED = DIV_DIR / "dividends_verified.json"
BAKED = DIV_DIR / "dividends_baked.json"
CONT = DIV_DIR / "dividends_2016_2024.json"
CONT_BAKED = DIV_DIR / "dividends_baked_continuation.json"


def _load_data_file():
    text = (STATIC / "dividendsData1339.js").read_text()
    body = text.split("const DIVIDENDS_1339=", 1)[1].strip()
    assert body.endswith("];")
    return json.loads(body[:-1])


def _merged_baked():
    verified = json.loads(BAKED.read_text())
    cont = json.loads(CONT_BAKED.read_text())
    return verified + [r for r in cont if r.get("ex_date")]


def test_data_file_matches_merged_json():
    rows = _load_data_file()
    merged = _merged_baked()
    assert len(rows) == len(merged) == 1412
    # Same events as the two baked sources (by symbol + ex-date), newest first.
    assert [(r["symbol"], r["ex_date"]) for r in rows] == [
        (r["symbol"], r["ex_date"])
        for r in sorted(merged, key=lambda r: r["ex_date"], reverse=True)
    ]
    # Every baked price field survived into the data file. The two v1.3.74
    # Dividend So Far fields are computed by the build script, so they are
    # stripped here for the merged comparison (they are verified in full in
    # test_v1374_dividends_so_far.py).
    stripped = [{k: v for k, v in r.items() if k not in ("dps_so_far", "yield_so_far_pct")}
                for r in rows]
    assert stripped == sorted(merged, key=lambda r: r["ex_date"], reverse=True)
    # The one excluded row: ASLCPS announced Oct 2022 (null ex-date) is not
    # in the tab. The ASLCPS Final of Oct 2026 (verified set) IS in the tab.
    assert not [r for r in rows if r["symbol"] == "ASLCPS"
                and r["announcement_date"] == "2022-10-04"]
    assert [r for r in rows if r["symbol"] == "ASLCPS"
            and r["ex_date"] == "2026-10-15"]
    # The two source files do not overlap on (symbol, announcement, ex, dps).
    vk = {(r["symbol"], r["announcement_date"], r["ex_date"], r["dps"])
          for r in json.loads(VERIFIED.read_text())}
    ck = [(r["symbol"], r["announcement_date"], r["ex_date"], r["dps"])
          for r in json.loads(CONT.read_text())]
    assert not [k for k in ck if k in vk]


def test_rows_newest_first_all_official_and_valid():
    rows = _load_data_file()
    dates = [r["ex_date"] for r in rows]
    assert dates == sorted(dates, reverse=True)
    assert all(r["status"] == "Official" for r in rows)
    assert len({r["symbol"] for r in rows}) == 319
    # Per ex-date year: 2021: 5, 2022: 350, 2023: 319, 2024: 354, 2025: 31,
    # 2026: 353.
    from collections import Counter
    assert dict(Counter(r["ex_date"][:4] for r in rows)) == {
        "2021": 5, "2022": 350, "2023": 319, "2024": 354, "2025": 31, "2026": 353}
    for r in rows:
        assert r["symbol"] and r["company"] and r["source"] and r["note"], r
        assert r["type"] in ("Final", "Interim"), r
        assert r["dps"] > 0, r
        assert r["announcement_date"] <= r["ex_date"], r
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["ex_date"]), r
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["announcement_date"]), r


def test_baked_prices_coverage_and_yield():
    rows = _load_data_file()
    with_before = [r for r in rows if r["price_before_ex"] is not None]
    with_after = [r for r in rows if r["price_after_ex"] is not None]
    with_yield = [r for r in rows if r["yield_pct"] is not None]
    # At least 95% have prices and yield (actual: 1,379 of 1,412, 97.7%).
    assert len(with_before) >= 0.95 * len(rows), len(with_before)
    assert len(with_after) >= 0.95 * len(rows), len(with_after)
    assert len(with_yield) >= 0.95 * len(rows), len(with_yield)
    # Yield is DPS / Price Before Ex, rounded to 2 dp, and positive. The only
    # row above 50% is PHDL (Jul 2024): its Rs 725.00 dividend exceeded the
    # Rs 695.02 share price, so PSX floored the reference price at Re 0.01
    # and the yield is 104.31% — arithmetically correct, not a data error.
    for r in with_yield:
        assert r["yield_pct"] == round(r["dps"] / r["price_before_ex"] * 100, 2), r
        assert 0 < r["yield_pct"] <= 110, r
    above_50 = [r for r in with_yield if r["yield_pct"] > 50]
    assert [(r["symbol"], r["ex_date"], r["yield_pct"]) for r in above_50] == [
        ("PHDL", "2024-07-12", 104.31)]
    # Prices are positive wherever present (the ex-date close can move either
    # way intraday, so no bound on price-after vs price-before is asserted).
    for r in rows:
        if r["price_before_ex"] is not None:
            assert r["price_before_ex"] > 0, r
        if r["price_after_ex"] is not None:
            assert r["price_after_ex"] > 0, r
    # Null prices only where the row note explains there is no usable price data.
    for r in rows:
        if r["price_before_ex"] is None or r["price_after_ex"] is None:
            assert re.search(r"no usable|no price|last bar", r["note"], re.I), r


def test_spot_check_known_dividends():
    rows = _load_data_file()
    sngp = [r for r in rows if r["symbol"] == "SNGP" and r["ex_date"] == "2026-11-19"]
    assert len(sngp) == 1
    assert sngp[0]["dps"] == 3.00
    assert sngp[0]["price_before_ex"] == 94.75
    # Price After Ex is the traded close on the ex-date (91.41), not the
    # reference price pr_close (91.75) the identity check uses.
    assert sngp[0]["price_after_ex"] == 91.41
    assert sngp[0]["yield_pct"] == 3.17
    # New columns (v1.3.63): Financial Year Ended + Face Value.
    assert sngp[0]["face_value"] == 10
    assert sngp[0]["fy_ended"] == "2026-06-30"  # full year to 30 Jun 2026
    pakt = [r for r in rows if r["symbol"] == "PAKT" and r["ex_date"] == "2025-10-30"]
    assert len(pakt) == 1
    assert pakt[0]["dps"] == 20.00
    assert pakt[0]["price_before_ex"] == 1605.00
    # Traded close on the ex-date (1549.59); pr_close was 1585.00.
    assert pakt[0]["price_after_ex"] == 1549.59
    assert pakt[0]["yield_pct"] == 1.25
    assert pakt[0]["face_value"] == 10
    # Nine months to 30 Sep 2025, Pak Suzuki year-end 31 Dec.
    assert pakt[0]["fy_ended"] == "2025-12-31"
    # 2024 spot checks (from the continuation set, prices baked in v1.3.64).
    scbpl = [r for r in rows if r["symbol"] == "SCBPL" and r["ex_date"] == "2024-03-15"]
    assert len(scbpl) == 1
    assert scbpl[0]["dps"] == 2.50 and scbpl[0]["cash_pct"] == 25.0
    assert scbpl[0]["price_before_ex"] == 38.52
    assert scbpl[0]["price_after_ex"] == 35.30
    assert scbpl[0]["yield_pct"] == 6.49
    ubl = [r for r in rows if r["symbol"] == "UBL" and r["ex_date"] == "2024-03-07"]
    assert len(ubl) == 1
    assert ubl[0]["dps"] == 11.00 and ubl[0]["cash_pct"] == 110.0
    assert ubl[0]["price_before_ex"] == 195.50
    assert ubl[0]["price_after_ex"] == 184.97
    assert ubl[0]["yield_pct"] == 5.63
    jlicl = [r for r in rows if r["symbol"] == "JLICL" and r["ex_date"] == "2024-04-17"]
    assert len(jlicl) == 1
    assert jlicl[0]["dps"] == 10.00 and jlicl[0]["cash_pct"] == 100.0
    assert jlicl[0]["price_before_ex"] == 131.94
    assert jlicl[0]["price_after_ex"] == 125.00
    assert jlicl[0]["yield_pct"] == 7.58
    # PHDL: the Rs 725 dividend exceeded the Rs 695.02 price.
    phdl = [r for r in rows if r["symbol"] == "PHDL" and r["ex_date"] == "2024-07-12"]
    assert len(phdl) == 1
    assert phdl[0]["dps"] == 725.00
    assert phdl[0]["price_before_ex"] == 695.02
    assert phdl[0]["price_after_ex"] == 1.01
    assert phdl[0]["yield_pct"] == 104.31
    # GIL and MSOTPS have no usable recent price data: prices and yield are
    # null on every one of their rows (3 each in the merged set).
    for sym in ("GIL", "MSOTPS"):
        sym_rows = [r for r in rows if r["symbol"] == sym]
        assert len(sym_rows) == 3, sym_rows
        for r in sym_rows:
            assert r["price_before_ex"] is None and r["price_after_ex"] is None
            assert r["yield_pct"] is None


def test_face_value_and_fy_ended():
    rows = _load_data_file()
    # Face value: par value in force on the event date; every row has one
    # except the 3 PPLPS rows (its DPS profile page returns HTTP 500), and
    # it is one of the standard par values seen on PSX.
    face_null = [r for r in rows if r["face_value"] is None]
    assert sorted((r["symbol"], r["ex_date"]) for r in face_null) == [
        ("PPLPS", "2024-03-06"), ("PPLPS", "2024-05-10"), ("PPLPS", "2024-11-11")]
    # PPLPS has 7 rows; only the 3 above are null (its DPS profile page
    # returns HTTP 500, so no face could be established for them).
    assert len(face_null) == 3
    assert all(r["face_value"] in (1, 2, 5, 10, 100)
               for r in rows if r["face_value"] is not None), [
        r for r in rows if r["face_value"] is not None
        and r["face_value"] not in (1, 2, 5, 10, 100)]
    # DPS is cash % of the face value in force (paisa rounding allowed):
    # HICL 12.5% x Rs 5 = 0.625, recorded 0.63; IREIT 0.85% x Rs 10 = 0.085,
    # recorded 0.09. MSOTPS has no cash % (fixed Rs 1.29 dividend).
    for r in rows:
        if r["cash_pct"] is not None and r["face_value"] is not None:
            assert abs(r["dps"] - r["cash_pct"] / 100.0 * r["face_value"]) <= 0.02, r
    # Face value steps at splits: DLL 10 -> 1 (8 Jun 2026), BAFL 10 -> 5
    # (20 Apr 2026), MTL 10 -> 5 (22 Jun 2026). Every row before its split
    # date carries 10; every row on/after it carries the post-split face.
    for sym, split_date, post in (("DLL", "2026-06-08", 1),
                                  ("BAFL", "2026-04-20", 5),
                                  ("MTL", "2026-06-22", 5)):
        for r in [r for r in rows if r["symbol"] == sym]:
            expected = 10 if r["ex_date"] < split_date else post
            assert r["face_value"] == expected, (sym, r["ex_date"], r["face_value"])
    # Financial Year Ended: the year-end of the financial year the announced
    # period belongs to. Present on (at least) 95% of rows; where present it
    # is a valid date in 2020-2027 (the window's financial years). The 6 nulls
    # are PHDL Jul 2024, HGFA, HIFA, ACIETF, HBLTETF Jun 2024, ALTN Nov 2023.
    with_fy = [r for r in rows if r["fy_ended"] is not None]
    assert len(with_fy) >= 0.95 * len(rows), len(with_fy)
    assert len(rows) - len(with_fy) == 6
    for r in with_fy:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["fy_ended"]), r
        assert r["fy_ended"][:4] in ("2020", "2021", "2022", "2023", "2024",
                                     "2025", "2026", "2027"), r
        assert r["fy_ended"][5:] in ("03-31", "06-30", "09-30", "11-30", "12-31"), r


def test_upcoming_rule_is_date_aware():
    # The rule: Upcoming only while ex_date is after today (client date).
    rows = _load_data_file()

    def upcoming(today):
        return {(r["symbol"], r["ex_date"]) for r in rows if r["ex_date"] > today}

    # All 1,412 events are in the past: none is upcoming on 30 Nov 2026.
    assert upcoming("2026-11-30") == set()
    # Before the latest ex-date it would have been upcoming.
    assert ("SNGP", "2026-11-19") in upcoming("2026-11-18")


def test_renderer_columns_intro_and_badge():
    js = (STATIC / "dividends1339.js").read_text()
    assert "dividendsIsUpcoming1339" in js
    assert "String(r.ex_date)>now" in js.replace(" ", "")
    # The NOVENTRA bug was a static-note check; this renderer must not have one.
    assert "includes('Upcoming')" not in js
    assert "dividendsUpcomingBadge1339" in js
    # Columns, search, year filter, pagination and detail card are present.
    for fragment in ("DPS (Rs.)", "Cash %", "Price Before Ex", "Price After Ex",
                     "Yield", "Dividend So Far (FY)", "Dividend So Far in FY",
                     "Financial Year Ended", "Face Value",
                     "dividendsPriceCell1339", "dividendsYieldCell1339",
                     "dividendsSoFarCell1339",
                     "dividendsFyCell1339", "dividendsFaceCell1339",
                     "dividendsYearTotal1339", "dividend-search1339",
                     "dividendsDetail1339", "Page ${page} of ${pages}",
                     "Announcement-Day Close", "plural1339(rows.length,'dividend','dividends')",
                     "Face Value is the par value in force on the ex-date",
                     "Financial Year Ended is the year-end the dividend relates to",
                     "Dividend So Far (FY) is the total dividend per share announced so far"):
        assert fragment in js, fragment
    # Numeric headers carry class="num" so they right-align with their values
    # (the v1.3.61 alignment lesson). Dividend So Far (FY) is the last column.
    assert '<th class="num">DPS (Rs.)</th><th class="num">Cash %</th><th class="num">Face Value</th><th class="num">Price Before Ex</th><th class="num">Price After Ex</th><th class="num">Yield</th><th class="num">Dividend So Far (FY)</th>' in js
    # Coverage honesty: the intro must state the full 5-year coverage and the
    # remaining gaps plainly — no stale first-instalment wording. (v1.3.65:
    # the 30 Nov 2026 sheet is published with no new dividend, so the
    # "12–30 Nov 2026" gap item is gone from the intro.)
    for fragment in ("last 5 years", "Dec 2021", "Nov 2026", "11 Nov 2026",
                     "1,412 events", "319 companies", "Jan–Oct 2025",
                     "Still missing", "2024-12-09",
                     "2024-12-17", "17 Mar 2022"):
        assert fragment in js, fragment
    assert "12–30 Nov 2026" not in js
    assert "the PSX sheet is unavailable" not in js
    assert "381 events" not in js
    assert "206 companies" not in js
    assert "still being researched" not in js
    # No trace of the old 10-year scope (checked via constructed strings so
    # the banned scope wording never appears literally in this file either).
    assert "10" + "-year" not in js and "20" + "16" not in js


def test_tab_wired_into_records_and_index():
    records = (STATIC / "records1339.js").read_text()
    assert "['financials','Financials']" in records.replace(" ", "")
    assert "renderDividends1339(container)" in records
    assert "s.tab==='financials'" in records
    html = (STATIC / "index.html").read_text()
    assert '<script src="/dividendsData1339.js?v=1.3.74"></script>' in html
    # dividends1339.js and records1339.js changed in v1.3.76 (the
    # dividend-history tab was replaced), so their pins move to 1.3.76.
    assert '<script src="/dividends1339.js?v=1.3.76"></script>' in html
    assert '<script src="/records1339.js?v=1.3.76"></script>' in html
    assert "dividendsData1339.js?v=1.3.74" in html
    # The new scripts load before records1339.js, like the splits files do.
    assert html.index("dividends1339.js") < html.index("records1339.js")
    assert html.index("dividendsData1339.js") < html.index("dividends1339.js")
    # Version bumped to 1.3.76; app.js pin moves to 1.3.76 (app.js changed
    # in this round — pins move only for files changed in the round).
    assert '<script src="/app.js?v=1.3.76"></script>' in html
    main = (REPO / "psx_app" / "main.py").read_text()
    assert main.count('"1.3.76"') == 6
    assert '"1.3.72"' not in main


def _run_renderer(tmp_path):
    """Render the real tab in node with app-like fmtNum/fmtDate/fmtInt/h stubs."""
    harness = tmp_path / "dividends_harness.js"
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
        "eval(src+'\\n;renderDividends1339(container);out1=container.innerHTML;');\n"
        "eval(src+'\\n;dividends1339.search=\"sngp\";renderDividends1339(container);outSngp=container.innerHTML;');\n"
        "eval(src+'\\n;dividends1339.search=\"gil\";renderDividends1339(container);outGil=container.innerHTML;');\n"
        "eval(src+'\\n;dividendsDetail1339(\"SNGP\",\"2026-11-19\");outDetail=container.innerHTML;');\n"
        "console.log(JSON.stringify({out1,outSngp,outGil,outDetail}));\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_renderer_output(tmp_path):
    out = _run_renderer(tmp_path)
    assert "1,412 dividends · 1,412 Official" in out["out1"]
    assert "Page 1 of 29 · 1,412 matching dividends" in out["out1"]
    # SNGP row: DPS 3.00, price before 94.75, price after 91.41 (traded close,
    # not the 91.75 reference price), yield 3.17%.
    assert "94.75" in out["outSngp"] and "91.41" in out["outSngp"]
    assert "3.17%" in out["outSngp"]
    # SNGP paid six times in the window (2 verified + 4 continuation rows).
    assert "6 matching dividends" in out["outSngp"]
    # GIL renders Not available for prices and yield.
    assert "Not available" in out["outGil"]
    # Detail card: announcement-day close, source, and the year's totals.
    assert "Announcement-Day Close" in out["outDetail"]
    assert "PSX Announcement Sheet, 2026-11-06" in out["outDetail"]
    assert "In 2026" in out["outDetail"] and "Total DPS Rs." in out["outDetail"]
    assert "across" in out["outDetail"] and "payout" in out["outDetail"]
    # New columns render: SNGP row shows FY ended 2026-06-30 (harness fmtDate
    # is identity, so the ISO date appears) and face value Rs.10.
    assert "2026-06-30" in out["outSngp"]
    assert "Rs.10" in out["outSngp"]
    assert "Financial Year Ended" in out["outDetail"]
    assert "Face Value" in out["outDetail"]
