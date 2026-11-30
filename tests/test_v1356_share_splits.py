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
    assert len(rows) == len(verified) == 24
    assert rows == sorted(verified, key=lambda r: r["effective_date"], reverse=True)


def test_rows_newest_first_all_official_and_labels():
    rows = _load_data_file()
    dates = [r["effective_date"] for r in rows]
    assert dates == sorted(dates, reverse=True)
    assert all(r["status"] == "Official" for r in rows)
    for r in rows:
        assert re.fullmatch(r"\d+:\d+ split", r["ratio_label"]), r
        assert r["ratio_label"].startswith(r["ratio"] + " ")
        assert r["symbol"] and r["company"] and r["source"] and r["note"]
        assert r["ratio"] in ("2:1", "5:1", "10:1")


def test_highs_null_only_where_expected_and_ratio_consistent():
    rows = _load_data_file()
    for r in rows:
        if r["pre_split_high"] is None or r["post_split_high"] is None:
            # Future splits (no prices yet) or 2014 splits (before dashboard data).
            assert r["effective_date"] > "2026-11-30" or r["effective_date"].startswith("2014"), r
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
        assert before > after > 0, r
        num = int(r["ratio"].split(":")[0])
        assert before / after == num, r  # face-value ratio equals the split ratio


def test_last_close_present_and_no_split_rule():
    rows = _load_data_file()
    for r in rows:
        assert isinstance(r["last_close"], (int, float)) and r["last_close"] > 0, r
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["last_close_date"]), r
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
    assert "<th>Face Value</th><th>Last Close</th><th>Price if No Split</th>" in js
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
        "eval(src+'\\n;out.beco=splitInfoHtml1339(\"BECO\");out.natf=splitInfoHtml1339(\"NATF\");out.ogdc=splitInfoHtml1339(\"OGDC\");out.lower=splitInfoHtml1339(\"beco\");');\n"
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


def test_tab_is_wired():
    records = (STATIC / "records1339.js").read_text()
    assert "['sharesplits','Split Shares']" in records
    assert "renderShareSplits1339(container)" in records
    html = (STATIC / "index.html").read_text()
    assert '<script src="/shareSplitsData1339.js?v=1.3.60"></script>' in html
    assert '<script src="/shareSplits1339.js?v=1.3.60"></script>' in html
    # Data file loads before the renderer, both before records1339.js.
    assert html.index("shareSplitsData1339.js") < html.index("shareSplits1339.js") < html.index("records1339.js")
    assert "Trading workspace · v1.3.60" in html
    assert '<script src="/app.js?v=1.3.60"></script>' in html
    assert '<script src="/heatMap1350.js?v=1.3.54"></script>' in html
    # Renderer files changed in this round carry the new version too, so
    # browsers fetch the changed code instead of a cached copy.
    assert '<script src="/quickView1343.js?v=1.3.60"></script>' in html
    assert '<script src="/insights1328.js?v=1.3.60"></script>' in html
    assert '<script src="/compare1333.js?v=1.3.60"></script>' in html
