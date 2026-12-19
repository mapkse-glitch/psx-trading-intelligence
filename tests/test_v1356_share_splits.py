"""Split Shares tab (6th Records tab): verified dataset, date-aware Upcoming badge, wiring."""
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"


def _load_data_file():
    text = (STATIC / "shareSplitsData1339.js").read_text()
    body = text.split("const SHARE_SPLITS_1339=", 1)[1].strip()
    assert body.endswith("];")
    return json.loads(body[:-1])


def test_data_file_matches_verified_json():
    rows = _load_data_file()
    verified = json.loads((Path.home() / "workspace" / "psx-share-splits" / "share_splits_verified.json").read_text())
    assert len(rows) == len(verified) == 29
    assert rows == sorted(verified, key=lambda r: r["effective_date"], reverse=True)


def test_rows_newest_first_all_official_and_labels():
    rows = _load_data_file()
    dates = [r["effective_date"] for r in rows]
    assert dates == sorted(dates, reverse=True)
    assert all(r["status"] == "Official" for r in rows)
    for r in rows:
        assert r["symbol"] and r["company"] and r["source"] and r["note"]
        if r["consolidation_factor"] is not None:
            # Reverse split (consolidation): 1 new share for several old ones.
            assert re.fullmatch(r"1:\d+(\.\d+)? reverse split \(consolidation\)", r["ratio_label"]), r
            assert r["ratio_label"].startswith(r["ratio"] + " ")
            assert r["ratio"] in ("1:18.99", "1:6.62", "1:1.32")
            assert r["consolidation_factor"] > 1
        else:
            assert re.fullmatch(r"\d+:\d+ split", r["ratio_label"]), r
            assert r["ratio_label"].startswith(r["ratio"] + " ")
            assert r["ratio"] in ("2:1", "5:1", "10:1")


def test_highs_null_only_where_expected_and_ratio_consistent():
    rows = _load_data_file()
    for r in rows:
        if r["pre_split_high"] is None or r["post_split_high"] is None:
            # Future splits (no prices yet) or 2014 splits (before dashboard data).
            assert r["effective_date"] > "2026-11-30" or r["effective_date"].startswith("2014"), r
        else:
            factor = r["consolidation_factor"]
            if factor is not None:
                # Consolidation: the price rose by the factor. The post-split high
                # is approximately pre-split high x factor; BML, ICIBL and LSEFSL
                # all opened below the adjusted reference price on day one
                # (ICIBL ~11.7% below), so the band allows that documented dip.
                assert 0 < r["pre_split_high"] < r["post_split_high"], r
                assert 0.85 <= r["post_split_high"] / (r["pre_split_high"] * factor) <= 1.10, r
                assert "reference opening price" in r["note"], r
            else:
                assert r["pre_split_high"] > r["post_split_high"] > 0
                num = int(r["ratio"].split(":")[0])
                ratio = r["pre_split_high"] / r["post_split_high"]
                # Pre-split high is ~ ratio x post-split high. BECO and IMS rallied
                # intraday on their first split-adjusted session, so their post-split
                # high sits ~13% above one-(ratio)th of the pre-split high — both
                # cases are documented in the row note.
                assert abs(ratio - num) / num < 0.10 or "rallied intraday" in r["note"], r
    # The two 2014 rows have null highs.
    old = [r for r in rows if r["effective_date"].startswith("2014")]
    assert {r["symbol"] for r in old} == {"NATF", "HUMNL"}
    assert all(r["pre_split_high"] is None and r["post_split_high"] is None for r in old)


def test_face_values_present_and_match_ratio():
    rows = _load_data_file()
    for r in rows:
        before, after = r["face_value_before"], r["face_value_after"]
        assert isinstance(before, (int, float)) and isinstance(after, (int, float)), r
        if r["consolidation_factor"] is not None:
            # Consolidations leave the face value unchanged at Rs.10.
            assert before == after == 10, r
        else:
            assert before > after > 0, r
            num = int(r["ratio"].split(":")[0])
            assert before / after == num, r  # face-value ratio equals the split ratio


def test_last_close_present_and_no_split_rule():
    rows = _load_data_file()
    for r in rows:
        assert isinstance(r["last_close"], (int, float)) and r["last_close"] > 0, r
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["last_close_date"]), r
        if r["consolidation_factor"] is not None:
            # Price if No Split: last close divided by the exact factor.
            expected = r["last_close"] / r["consolidation_factor"]
            assert expected < r["last_close"], r
        else:
            num = int(r["ratio"].split(":")[0])
            # Price if No Split: last close scaled back to pre-split terms; for a split
            # not yet effective the split has not happened, so it equals the last close.
            expected = r["last_close"] if r["effective_date"] > "2026-11-30" else r["last_close"] * num
            assert expected > r["last_close"] or r["effective_date"] > "2026-11-30", r


def test_upcoming_rule_is_date_aware():
    # The rule: Upcoming only while effective_date is after today (client date).
    rows = _load_data_file()

    def upcoming(today):
        return {(r["symbol"], r["effective_date"]) for r in rows if r["effective_date"] > today}

    # On 30 Nov 2026 only the two future splits are upcoming.
    assert upcoming("2026-11-30") == {("NATF", "2026-12-14"), ("LSECL", "2026-12-07")}
    # After both effective dates, none is upcoming — including the 2014 rows.
    assert upcoming("2026-12-15") == set()
    # Before the MACTER split it would also have been upcoming.
    assert ("MACTER", "2026-11-16") in upcoming("2026-11-15")


def test_renderer_uses_date_aware_badge_not_static_note():
    js = (STATIC / "shareSplits1339.js").read_text()
    assert "shareSplitsIsUpcoming1339" in js
    assert "String(r.effective_date)>now" in js.replace(" ", "")
    # The NOVENTRA bug was a static-note check; this renderer must not have one.
    assert "includes('Upcoming')" not in js
    assert "shareSplitsUpcomingBadge1339" in js
    # Columns, search, year filter, pagination and detail card are present.
    for fragment in ("Pre-Split High", "Post-Split High", "Face Value",
                     "Last Close", "Price if No Split",
                     "shareSplitsFaceCell1339", "shareSplitsNoSplitCell1339",
                     "shareSplitsRefreshCloses1339", "share-split-search1339",
                     "shareSplitsDetail1339", "Page ${page} of ${pages}"):
        assert fragment in js, fragment
    # The Source column was removed from the table (it stays only in the detail card).
    assert "<th>Source</th><th>Verification Status</th>" not in js
    # The Verification Status column is gone from the table too (detail card keeps one row).
    # Numeric headers carry class="num" so they right-align with their values (alignment fix).
    assert '<th class="num">Face Value</th><th class="num">Last Close</th><th class="num">Price if No Split</th>' in js
    assert js.count("<th>Verification Status</th>") == 1


def _run_split_helper(tmp_path):
    """Run splitInfoHtml1339 in node with app-like fmtNum/fmtDate/h stubs."""
    harness = tmp_path / "split_helper_harness.js"
    harness.write_text(
        "const fs=require('fs');\n"
        "const h=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');\n"
        "const fmtNum=v=>v==null?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});\n"
        "const fmtDate=d=>d||'';\n"
        f"const src=fs.readFileSync('{STATIC}/shareSplitsData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/shareSplits1339.js','utf8');\n"
        "const out={};\n"
        "eval(src+'\\n;out.beco=splitInfoHtml1339(\"BECO\");out.natf=splitInfoHtml1339(\"NATF\");out.ogdc=splitInfoHtml1339(\"OGDC\");out.lower=splitInfoHtml1339(\"beco\");out.lsefsl=splitInfoHtml1339(\"LSEFSL\");out.bml=splitInfoHtml1339(\"BML\");out.icibl=splitInfoHtml1339(\"ICIBL\");');\n"
        "console.log(JSON.stringify(out));\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_split_info_helper_rows_and_no_split(tmp_path):
    out = _run_split_helper(tmp_path)
    beco, natf, ogdc = out["beco"], out["natf"], out["ogdc"]
    assert beco.count('data-split-nosplit="BECO|') == 1  # one BECO split
    assert natf.count('data-split-nosplit="NATF|') == 2  # NATF split twice
    assert natf.index("2026-12-14") < natf.index("2014-11-28")  # newest first
    assert ogdc == ""  # no split: renders nothing extra
    assert out["lower"] == beco  # symbol lookup is case-insensitive
    assert "41.80" in beco  # no-split price: last close 4.18 x 10
    assert "72.12" in beco and "8.14" in beco  # pre/post-split highs
    assert "Rs.10" in beco and "Re.1" in beco  # face value
    assert "<h3>Stock Split</h3>" in beco
    assert "<h3>Stock Splits</h3>" in natf
    assert "openSplitShares1339" in beco  # link to the Records tab


def test_split_info_wired_into_explorer_subtabs():
    for name in ("quickView1343.js", "upgrade139.js", "insights1328.js", "compare1333.js"):
        js = (STATIC / name).read_text()
        assert "typeof splitInfoHtml1339==='function'" in js, name
        assert "splitInfoHtml1339(" in js, name
        assert "typeof shareSplitsRefreshCloses1339==='function'" in js, name


def test_consolidation_dataset_counts():
    rows = _load_data_file()
    assert len(rows) == 29
    assert all(r["status"] == "Official" for r in rows)
    cons = [r for r in rows if r["consolidation_factor"] is not None]
    assert {r["symbol"] for r in cons} == {"BML", "ICIBL", "LSEFSL"}
    # LSEFSL has two rows: the Dec 2025 consolidation and the Aug 2026 10:1 split.
    assert len([r for r in rows if r["symbol"] == "LSEFSL"]) == 2


def test_dll_bafl_rows():
    # DLL and BAFL were found in a later PSX face-value-notice sweep and added
    # in v1.3.62 (29 rows). Both are ordinary splits, not consolidations.
    rows = _load_data_file()
    by_sym = {r["symbol"]: r for r in rows}
    dll = by_sym["DLL"]
    assert dll["company"] == "Dawood Lawrencepur Limited"
    assert dll["ratio"] == "10:1" and dll["ratio_label"] == "10:1 split"
    assert dll["consolidation_factor"] is None
    assert dll["effective_date"] == "2026-06-08"
    assert dll["face_value_before"] == 10 and dll["face_value_after"] == 1
    assert dll["pre_split_high"] == 629.99 and dll["pre_split_high_date"] == "2026-06-05"
    assert dll["post_split_high"] == 62.49 and dll["post_split_high_date"] == "2026-06-08"
    assert dll["last_close"] == 46.54 and dll["last_close_date"] == "2026-11-27"
    assert "PSX/N-667" in dll["source"]
    bafl = by_sym["BAFL"]
    assert bafl["company"] == "Bank Alfalah Limited"
    assert bafl["ratio"] == "2:1" and bafl["ratio_label"] == "2:1 split"
    assert bafl["consolidation_factor"] is None
    assert bafl["effective_date"] == "2026-04-20"
    assert bafl["face_value_before"] == 10 and bafl["face_value_after"] == 5
    assert bafl["pre_split_high"] == 126.48 and bafl["pre_split_high_date"] == "2026-04-17"
    assert bafl["post_split_high"] == 66.50 and bafl["post_split_high_date"] == "2026-04-20"
    assert bafl["last_close"] == 59.88 and bafl["last_close_date"] == "2026-11-27"
    assert "PSX/N-403" in bafl["source"]


def test_tab_intro_names_consolidations():
    js = (STATIC / "shareSplits1339.js").read_text()
    assert "No reverse split (consolidation) has been found on PSX." not in js
    assert "Three reverse splits (consolidations) are included" in js
    assert "BML, ICIBL and LSEFSL" in js
    assert "face value stayed at Rs.10" in js
    assert "every ordinary split changes the face value" in js
    # The renderer divides by the exact factor for consolidations.
    assert "consolidation_factor" in js
    assert "r.last_close/factor" in js.replace(" ", "")


def _run_no_split_prices(tmp_path):
    """Run the real shareSplitsNoSplitPrice1339 in node with the real data."""
    harness = tmp_path / "split_no_split_harness.js"
    harness.write_text(
        "const fs=require('fs');\n"
        "const fmtNum=v=>v==null?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});\n"
        "const fmtDate=d=>d||'';\n"
        "const h=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');\n"
        f"const src=fs.readFileSync('{STATIC}/shareSplitsData1339.js','utf8')+'\\n'+fs.readFileSync('{STATIC}/shareSplits1339.js','utf8');\n"
        "const out={};\n"
        "eval(src+'\\n;out.bml=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"BML\"),\"2026-11-30\"));out.icibl=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"ICIBL\"),\"2026-11-30\"));out.lsefsl=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"LSEFSL\"&&r.effective_date===\"2025-12-15\"),\"2026-11-30\"));out.luck=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"LUCK\"),\"2026-11-30\"));out.natf=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"NATF\"&&r.effective_date===\"2026-12-14\"),\"2026-11-30\"));out.dll=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"DLL\"),\"2026-11-30\"));out.bafl=fmtNum(shareSplitsNoSplitPrice1339(SHARE_SPLITS_1339.find(r=>r.symbol===\"BAFL\"),\"2026-11-30\"));');\n"
        "console.log(JSON.stringify(out));\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_consolidation_no_split_prices_use_exact_factor(tmp_path):
    out = _run_no_split_prices(tmp_path)
    # Consolidations divide by the exact factor (not the rounded ratio).
    assert out["bml"] == "3.11"  # 59.04 / 18.99003516
    assert out["icibl"] == "2.53"  # 16.71 / 6.61665858 (rounded ratio would give 2.52)
    assert out["lsefsl"] == "2.63"  # 3.48 / 1.32139178
    # Ordinary splits still multiply; a future split equals the last close.
    assert out["luck"] == "2,118.05"  # 423.61 x 5
    assert out["natf"] == "335.78"


def test_dll_bafl_no_split_prices(tmp_path):
    out = _run_no_split_prices(tmp_path)
    assert out["dll"] == "465.40"  # 46.54 x 10
    assert out["bafl"] == "119.76"  # 59.88 x 2


def test_consolidation_rows_in_explorer_block(tmp_path):
    out = _run_split_helper(tmp_path)
    lsefsl, bml, icibl = out["lsefsl"], out["bml"], out["icibl"]
    assert lsefsl.count('data-split-nosplit="LSEFSL|') == 2  # consolidation + 10:1 split
    assert "<h3>Stock Splits</h3>" in lsefsl
    assert "2.63" in lsefsl  # consolidation no-split price (split still applied)
    assert bml.count('data-split-nosplit="BML|') == 1
    assert "3.11" in bml
    assert "1:18.99 reverse split (consolidation)" in bml
    assert icibl.count('data-split-nosplit="ICIBL|') == 1
    assert "2.53" in icibl


def test_tab_is_wired():
    records = (STATIC / "records1339.js").read_text()
    assert "['sharesplits','Split Shares']" in records
    assert "renderShareSplits1339(container)" in records
    html = (STATIC / "index.html").read_text()
    assert '<script src="/shareSplitsData1339.js?v=1.3.62"></script>' in html
    assert '<script src="/shareSplits1339.js?v=1.3.169"></script>' in html
    # Data file loads before the renderer, both before records1339.js.
    assert html.index("shareSplitsData1339.js") < html.index("shareSplits1339.js") < html.index("records1339.js")
    assert "Trading workspace · v1.3.169" in html
    assert '<script src="/app.js?v=1.3.169"></script>' in html
    assert '<script src="/heatMap1350.js?v=1.3.169"></script>' in html
    # Renderer files changed in this round carry the new version too, so
    # browsers fetch the changed code instead of a cached copy.
    assert '<script src="/quickView1343.js?v=1.3.105"></script>' in html
    assert '<script src="/insights1328.js?v=1.3.169"></script>' in html
    assert '<script src="/compare1333.js?v=1.3.60"></script>' in html
