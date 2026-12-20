"""Abnormal Behaviour controls (v1.3.78): filter/search/sort/pagination must
actually update the table.

v1.3.77 shipped a render-ticket bug: the Market Explorer dispatch passed a
ticket to renderAbnormal1377, but the control handlers (abnormalSet1377 /
abnormalSearch1377 / abnormalSort1377) called it with NO ticket, so the
currentViewRender guard in app.js (the passed token must be the token stored
for the container) dropped every handler-triggered render and the table
never changed — the setter assigned the value, the render silently did
nothing. The fix mints a ticket when none is passed
(`ticket = ticket || beginViewRender(container)`, the analytics1335.js
idiom). This test exercises the real failure in node with the REAL
abnormal1377.js source, the REAL ticket functions from app.js, and canned
API data: dispatch render with a ticket, then drive the handlers with no
ticket, and assert the DOM actually updates at each step.
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'


def _extract_function(src, name):
    """Return one top-level `function name(...) {...}` from JS source."""
    m = re.search(r"(?:async\s+)?function\s+" + re.escape(name) + r"\s*\(", src)
    assert m, name
    i = src.index("{", m.end())
    depth = 0
    for j in range(i, len(src)):
        ch = src[j]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[m.start():j + 1]
    raise AssertionError(f"unbalanced braces in {name}")


def _run_controls_harness(tmp_path, abnormal_src=None):
    """Drive the real tab code in node with canned API data.

    Returns the JSON the harness prints: row counts and first symbols after
    each interaction. `abnormal_src` defaults to the real abnormal1377.js;
    pass the pre-fix source to prove the test catches the bug.
    """
    app_js = (STATIC / 'app.js').read_text()
    names = ("beginViewRender", "currentViewRender", "fmtNum", "fmtDate",
             "fmtInt", "fmtPct", "plural1339", "pnlClass", "escapeHtml")
    fns = "\n".join(_extract_function(app_js, n) for n in names)
    for n in names:
        assert f"function {n}" in fns, n
    abnormal_js = abnormal_src if abnormal_src is not None else (STATIC / 'abnormal1377.js').read_text()
    harness = tmp_path / "abnormal_controls_harness.js"
    harness.write_text(
        "const viewTickets=new WeakMap();\n" + fns + "\n"
        "const h=escapeHtml;\n"
        "const state={market:{tab:'abnormal'}};\n"
        "const marketTabs1321=()=>'';\n"
        "const enhanceWorkspace=()=>{};\n"
        "const container={isConnected:true,innerHTML:''};\n"
        "const document={getElementById:id=>id==='viewContainer'?container:null};\n"
        "function sleep(ms){return new Promise(r=>setTimeout(r,ms));}\n"
        "function mkRow(symbol,qualified,gain){\n"
        " return {symbol:symbol,company:symbol+' Test Ltd',base:10,base_date:'2023-09-29',"
        "high:20,high_date:'2024-01-02',gain_rs:gain/10,gain_pct:gain,current:15,"
        "current_date:'2026-12-04',below_high_rs:5,below_high_pct:-25,"
        "max_upper_streak:(qualified==='Upper'||qualified==='Both')?3:0,"
        "max_lower_streak:(qualified==='Lower'||qualified==='Both')?3:0,max_streak:3,"
        "qualified_by:qualified,longest_streak:{side:qualified==='Both'?'Lower':qualified,"
        "count:3,start:'2023-10-02',end:'2023-10-04'}};\n"
        "}\n"
        "const rows=[];\n"
        "rows.push(mkRow('BELA','Both',500));\n"
        "rows.push(mkRow('UP3X','Upper',400));\n"
        "rows.push(mkRow('LOW3X','Lower',300));\n"
        "for(let i=0;i<55;i++){rows.push(mkRow('PAG'+String(i).padStart(2,'0'),i%2===0?'Upper':'Lower',100-i));}\n"
        "const REPORT={status:'OK',as_of:'2026-12-04',first_session:'2023-10-02',universe:892,"
        "counts:{total:58,upper_only:29,lower_only:28,both:1},rows:rows};\n"
        "const panelGet1322=async()=>REPORT;\n"
        "function countRows(){const m=container.innerHTML.match(/<tr><td><b>/g);return m?m.length:0;}\n"
        "function rowSyms(){return [...container.innerHTML.matchAll(/<tr><td><b>([^<]+)<\\/b>/g)].map(m=>m[1]);}\n"
        + abnormal_js + "\n"
        "(async()=>{\n"
        " const out={};\n"
        " await renderAbnormal1377(container,beginViewRender(container));\n"
        " out.step1_rows=countRows();out.step1_first=rowSyms()[0];\n"
        " await abnormalSet1377('filter','lower');\n"
        " out.step2_rows=countRows();const s2=rowSyms();"
        "out.step2_has_up3x=s2.includes('UP3X');out.step2_has_low3x=s2.includes('LOW3X');out.step2_has_bela=s2.includes('BELA');\n"
        " await abnormalSet1377('filter','all');\n"
        " out.step3_rows=countRows();\n"
        " abnormalSearch1377({value:'BELA'});await sleep(60);\n"
        " out.step4_rows=countRows();const s4=rowSyms();"
        "out.step4_has_bela=s4.includes('BELA');out.step4_has_pag00=s4.includes('PAG00');\n"
        " abnormalSearch1377({value:''});await sleep(60);\n"
        " out.step5_rows=countRows();\n"
        " await abnormalSort1377('symbol');\n"
        " const s6=rowSyms();out.step6_first=s6[0];out.step6_second=s6[1];\n"
        " await abnormalSet1377('page',2);\n"
        " out.step7_rows=countRows();const s7=rowSyms();"
        "out.step7_has_up3x=s7.includes('UP3X');out.step7_has_bela=s7.includes('BELA');"
        "out.step7_page2=container.innerHTML.includes('Page 2 of 2');\n"
        " console.log(JSON.stringify(out));\n"
        "})();\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_controls_update_the_table(tmp_path):
    out = _run_controls_harness(tmp_path)
    # Step 1 — dispatch render with a ticket: page 1 of 58 rows, BELA first
    # (default sort is % gain descending, BELA's gain is the largest).
    assert out["step1_rows"] == 50
    assert out["step1_first"] == "BELA"
    # Step 2 — filter to Lower locks, via the handler with NO ticket: the
    # table must shrink to the 29 lower-qualified rows (27 PAG + LOW3X +
    # BELA, which qualified on both). With the v1.3.77 bug this stayed 50.
    assert out["step2_rows"] == 29
    assert out["step2_has_up3x"] is False
    assert out["step2_has_low3x"] is True
    assert out["step2_has_bela"] is True
    # Step 3 — back to All: page 1 again.
    assert out["step3_rows"] == 50
    # Step 4 — typing BELA in search narrows the table to that one row.
    assert out["step4_rows"] == 1
    assert out["step4_has_bela"] is True
    assert out["step4_has_pag00"] is False
    # Step 5 — clearing the search restores page 1.
    assert out["step5_rows"] == 50
    # Step 6 — sort by symbol: BELA, then LOW3X, then the PAG rows.
    assert out["step6_first"] == "BELA"
    assert out["step6_second"] == "LOW3X"
    # Step 7 — Next to page 2 (symbol order): the last 8 rows, ending in
    # UP3X; BELA is not on page 2.
    assert out["step7_rows"] == 8
    assert out["step7_has_up3x"] is True
    assert out["step7_has_bela"] is False
    assert out["step7_page2"] is True


def test_harness_catches_the_prefixed_bug(tmp_path):
    """Negative control: the same harness against the pre-fix source must
    FAIL at the filter step — the table stays at 50 rows. This proves the
    test above would have caught the v1.3.77 defect."""
    import subprocess as sp
    # The pre-fix source is the v1.3.77 commit, not origin/main: origin/main
    # now carries the v1.3.78 fix, so reading it here would return the
    # fixed source and the negative control would be vacuous.
    src = sp.run(["git", "show", "34cb9c19:psx_app/static/abnormal1377.js"],
                 capture_output=True, text=True, cwd=ROOT, timeout=30)
    assert src.returncode == 0, src.stderr
    assert "ticket=ticket||beginViewRender(container);" not in src.stdout
    out = _run_controls_harness(tmp_path, abnormal_src=src.stdout)
    assert out["step1_rows"] == 50 and out["step1_first"] == "BELA"
    # The bug: the handler-triggered render never writes, so the filter
    # does nothing and the row set is unchanged.
    assert out["step2_rows"] == 50
    assert out["step2_has_up3x"] is True


def test_fix_is_the_one_line_ticket_mint():
    js = (STATIC / 'abnormal1377.js').read_text()
    assert "ticket=ticket||beginViewRender(container);" in js
    # The dispatch path is unchanged — it still passes its own ticket.
    ui = (STATIC / 'upgrade139.js').read_text()
    assert "if(m.tab==='abnormal'){await renderAbnormal1377(container,ticket);return;}" in ui
    # The ticket guard itself is untouched: the latest interaction still wins.
    assert "const current=()=>currentViewRender(container,ticket)&&state.market.tab==='abnormal';" in js
    # app.js ticket functions untouched by this round.
    app = (STATIC / 'app.js').read_text()
    assert "function beginViewRender(container) { const token = {}; viewTickets.set(container, token); return token; }" in app


def test_version_bump_1378():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.171"') == 6
    assert '"1.3.77"' not in main
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.171' in html
    assert 'Trading workspace · v1.3.171' in html
    # upgrade139.js changed in v1.3.80 (KSE-100 contribution tab), so its
    # pin moves to 1.3.80; market1321.js changed again in v1.3.89
    # (Quick View row order), so its pin moves to 1.3.89; app.js and
    # abnormal1377.js changed in v1.3.84, so their pins move to 1.3.86.
    assert '<script src="/app.js?v=1.3.171"></script>' in html
    assert '<script src="/upgrade139.js?v=1.3.171"></script>' in html
    assert '<script src="/market1321.js?v=1.3.171"></script>' in html
    assert '<script src="/abnormal1377.js?v=1.3.171"></script>' in html
