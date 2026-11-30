"""Financials tab (7th Records tab): verified dividend dataset, baked prices, wiring."""
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"
VERIFIED = Path.home() / "workspace" / "psx-dividends" / "dividends_verified.json"
BAKED = Path.home() / "workspace" / "psx-dividends" / "dividends_baked.json"


def _load_data_file():
    text = (STATIC / "dividendsData1339.js").read_text()
    body = text.split("const DIVIDENDS_1339=", 1)[1].strip()
    assert body.endswith("];")
    return json.loads(body[:-1])


def test_data_file_matches_verified_json():
    rows = _load_data_file()
    verified = json.loads(VERIFIED.read_text())
    baked = json.loads(BAKED.read_text())
    assert len(rows) == len(verified) == len(baked) == 381
    # Same events as the verified JSON (by symbol + ex-date), newest first.
    assert [(r["symbol"], r["ex_date"]) for r in rows] == [
        (r["symbol"], r["ex_date"])
        for r in sorted(verified, key=lambda r: r["ex_date"], reverse=True)
    ]
    # Every baked price field survived into the data file.
    assert rows == sorted(baked, key=lambda r: r["ex_date"], reverse=True)


def test_rows_newest_first_all_official_and_valid():
    rows = _load_data_file()
    dates = [r["ex_date"] for r in rows]
    assert dates == sorted(dates, reverse=True)
    assert all(r["status"] == "Official" for r in rows)
    assert len({r["symbol"] for r in rows}) == 206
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
    # At least 95% have prices and yield.
    assert len(with_before) >= 0.95 * len(rows), len(with_before)
    assert len(with_after) >= 0.95 * len(rows), len(with_after)
    assert len(with_yield) >= 0.95 * len(rows), len(with_yield)
    # Yield is DPS / Price Before Ex, rounded to 2 dp, and in (0, 50].
    for r in with_yield:
        assert r["yield_pct"] == round(r["dps"] / r["price_before_ex"] * 100, 2), r
        assert 0 < r["yield_pct"] <= 50, r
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
    # GIL and MSOTPS have no usable recent price data: prices and yield are null.
    for sym in ("GIL", "MSOTPS"):
        assert len([r for r in rows if r["symbol"] == sym]) == 1
        r = [r for r in rows if r["symbol"] == sym][0]
        assert r["price_before_ex"] is None and r["price_after_ex"] is None
        assert r["yield_pct"] is None


def test_face_value_and_fy_ended():
    rows = _load_data_file()
    # Face value: par value in force on the event date; every row has one,
    # and it is one of the standard par values seen on PSX.
    assert all(r["face_value"] in (1, 2, 5, 10, 100) for r in rows), [
        r for r in rows if r["face_value"] not in (1, 2, 5, 10, 100)
    ]
    # DPS is cash % of the face value in force (paisa rounding allowed):
    # HICL 12.5% x Rs 5 = 0.625, recorded 0.63; IREIT 0.85% x Rs 10 = 0.085,
    # recorded 0.09. MSOTPS has no cash % (fixed Rs 1.29 dividend).
    for r in rows:
        if r["cash_pct"] is not None:
            assert abs(r["dps"] - r["cash_pct"] / 100.0 * r["face_value"]) <= 0.02, r
    # Face value steps at splits: DLL 10 -> 1 (8 Jun 2026), BAFL 10 -> 5
    # (20 Apr 2026), MTL 10 -> 5 (22 Jun 2026).
    dll = sorted([r for r in rows if r["symbol"] == "DLL"], key=lambda r: r["ex_date"])
    assert [r["face_value"] for r in dll] == [10, 10, 1, 1]
    bafl = sorted([r for r in rows if r["symbol"] == "BAFL"], key=lambda r: r["ex_date"])
    assert [r["face_value"] for r in bafl] == [10, 5, 5, 5]
    mtl = sorted([r for r in rows if r["symbol"] == "MTL"], key=lambda r: r["ex_date"])
    assert [r["face_value"] for r in mtl] == [10, 5]
    # Financial Year Ended: the year-end of the financial year the announced
    # period belongs to. Present on (at least) 95% of rows; where present it
    # is a valid date in 2024-2026 (the window's financial years).
    with_fy = [r for r in rows if r["fy_ended"] is not None]
    assert len(with_fy) >= 0.95 * len(rows), len(with_fy)
    for r in with_fy:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["fy_ended"]), r
        assert r["fy_ended"][:4] in ("2024", "2025", "2026", "2027"), r
        assert r["fy_ended"][5:] in ("06-30", "09-30", "12-31", "03-31"), r


def test_upcoming_rule_is_date_aware():
    # The rule: Upcoming only while ex_date is after today (client date).
    rows = _load_data_file()

    def upcoming(today):
        return {(r["symbol"], r["ex_date"]) for r in rows if r["ex_date"] > today}

    # All 381 events are in the past: none is upcoming on 30 Nov 2026.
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
                     "Yield", "Financial Year Ended", "Face Value",
                     "dividendsPriceCell1339", "dividendsYieldCell1339",
                     "dividendsFyCell1339", "dividendsFaceCell1339",
                     "dividendsYearTotal1339", "dividend-search1339",
                     "dividendsDetail1339", "Page ${page} of ${pages}",
                     "Announcement-Day Close", "matching dividends",
                     "Face Value is the par value in force on the ex-date",
                     "Financial Year Ended is the year-end the dividend relates to"):
        assert fragment in js, fragment
    # Numeric headers carry class="num" so they right-align with their values
    # (the v1.3.61 alignment lesson).
    assert '<th class="num">DPS (Rs.)</th><th class="num">Cash %</th><th class="num">Face Value</th><th class="num">Price Before Ex</th><th class="num">Price After Ex</th><th class="num">Yield</th>' in js
    # Coverage honesty: the intro must state the limits plainly.
    for fragment in ("last 5 years", "Dec 2021", "Nov 2026", "27 Oct 2025",
                     "11 Nov 2026", "381 events", "206 companies",
                     "2021–2024", "Jan–Oct 2025", "12–30 Nov 2026",
                     "still being researched"):
        assert fragment in js, fragment
    # No trace of the old 10-year scope (checked via constructed strings so
    # the banned scope wording never appears literally in this file either).
    assert "10" + "-year" not in js and "20" + "16" not in js


def test_tab_wired_into_records_and_index():
    records = (STATIC / "records1339.js").read_text()
    assert "['financials','Financials']" in records.replace(" ", "")
    assert "renderDividends1339(container)" in records
    assert "s.tab==='financials'" in records
    html = (STATIC / "index.html").read_text()
    assert '<script src="/dividendsData1339.js?v=1.3.63"></script>' in html
    assert '<script src="/dividends1339.js?v=1.3.63"></script>' in html
    assert "dividendsData1339.js?v=1.3.63" in html
    # The new scripts load before records1339.js, like the splits files do.
    assert html.index("dividends1339.js") < html.index("records1339.js")
    assert html.index("dividendsData1339.js") < html.index("dividends1339.js")
    # Version bumped to 1.3.63; app.js untouched at 1.3.61.
    assert '<script src="/app.js?v=1.3.61"></script>' in html
    main = (REPO / "psx_app" / "main.py").read_text()
    assert main.count('"1.3.63"') == 6
    assert '"1.3.62"' not in main


def _run_renderer(tmp_path):
    """Render the real tab in node with app-like fmtNum/fmtDate/fmtInt/h stubs."""
    harness = tmp_path / "dividends_harness.js"
    harness.write_text(
        "const fs=require('fs');\n"
        "const h=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');\n"
        "const fmtNum=v=>v==null?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});\n"
        "const fmtInt=v=>Number(v).toLocaleString('en-US');\n"
        "const fmtDate=d=>d||'';\n"
        "const recordsTabs1339=()=>'';\n"
        "const enhanceWorkspace=()=>{};\n"
        f"const src=fs.readFileSync('{STATIC}/dividendsData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/dividends1339.js','utf8');\n"
        "const container={innerHTML:''};\n"
        "const document={getElementById:()=>container};\n"
        "eval(src+'\\n;renderDividends1339(container);out1=container.innerHTML;');\n"
        "eval(src+'\\n;dividends1339.search=\"sngp\";renderDividends1339(container);outSngp=container.innerHTML;');\n"
        "eval(src+'\\n;dividends1339.search=\"gil\";renderDividends1339(container);outGil=container.innerHTML;');\n"
        "eval(src+'\\n;dividends1339.search=\"\";dividendsDetail1339(\"SNGP\",\"2026-11-19\");outDetail=container.innerHTML;');\n"
        "console.log(JSON.stringify({out1,outSngp,outGil,outDetail}));\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_renderer_output(tmp_path):
    out = _run_renderer(tmp_path)
    assert "381 dividends · 381 Official" in out["out1"]
    assert "Page 1 of 8 · 381 matching dividends" in out["out1"]
    # SNGP row: DPS 3.00, price before 94.75, price after 91.41 (traded close,
    # not the 91.75 reference price), yield 3.17%.
    assert "94.75" in out["outSngp"] and "91.41" in out["outSngp"]
    assert "3.17%" in out["outSngp"]
    # SNGP paid twice in the window (19 Nov 2025 and 19 Nov 2026).
    assert "2 matching dividends" in out["outSngp"]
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
