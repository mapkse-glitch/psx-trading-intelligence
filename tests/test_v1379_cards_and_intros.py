"""Small Cards 5-per-row grid + Records intro removal (v1.3.79).

Small Cards (08 Market Explorer) used to be a horizontally scrolling strip;
they now wrap in a 5-per-row grid with the rest on the rows below. The
Financials tab and the 3-Year Financial Announcements tab keep only their
headings — the descriptive intro paragraphs above the tables are gone.

Refinements in the same v1.3.79 round: the Company column is removed from
both tabs' tables (the Symbol cell shows only the symbol; the company name
stays in the detail card and the company dropdown), and both tabs' filter
bars are aligned in one row with the label above each 44px control.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "psx_app" / "static"


def test_small_cards_wrap_five_per_row_no_horizontal_scroll():
    css = (STATIC / "styles.css").read_text()
    # The symbol-cards container is a wrapping 5-column grid, not a
    # horizontal flex strip.
    assert ".sector-cards1321{display:grid;grid-template-columns:repeat(5,minmax(0,1fr))" in css
    assert ".sector-cards1321,.index-rail1322{display:flex;flex-wrap:nowrap;overflow-x:auto" not in css
    assert "overflow-x:auto" not in css.split(".sector-cards1321{display:grid")[1].split("}")[0]
    # The shared index rail (two index cards) keeps its horizontal scroll.
    assert ".index-rail1322{display:flex;flex-wrap:nowrap;overflow-x:auto" in css
    # Narrow screens fall back to a single column.
    assert ".sector-cards1321{grid-template-columns:repeat(1,minmax(0,1fr))}" in css
    js = (STATIC / "market1321.js").read_text()
    assert 'aria-label="Symbol cards"' in js
    assert "Scrollable symbol cards" not in js


def test_small_symbol_card_content_unchanged_in_node():
    """Render a real card in node: content and metrics are untouched —
    only the container layout changed (checked in CSS above)."""
    import json
    import subprocess
    source = (STATIC / "upgrade139.js").read_text() + "\n" + (STATIC / "market1321.js").read_text()
    setup = (
        "const vm=require('node:vm');const context={state:{technical:{},market:{tab:'smallcards',card_sessions:14}},VIEW_TITLES:{},"
        "escapeHtml:x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('\"','&quot;'),"
        "fmtDate:x=>String(x),fmtNum:x=>x==null?'Not available':Number(x).toFixed(2),fmtInt:x=>String(x),"
        "fmtPct:x=>x==null?'Not available':Number(x).toFixed(2)+'%',"
        "plural1339:(n,singular,plural)=>Number(n)===1?singular:(plural||singular+'s'),"
        "pnlClass:x=>x>0?'pos':x<0?'neg':'',"
        "document:{addEventListener:()=>{},querySelectorAll:()=>[],getElementById:()=>null,body:{}},"
        "MutationObserver:class{observe(){}}};vm.createContext(context);"
    )
    cards = [{"symbol": s, "company": s, "status": "OK", "close": 10, "change": 1, "pct": 1,
              "high": 11, "low": 9, "avg_price": 10, "volume": 100, "session_count": 14,
              "session_first": "2026-12-01", "session_high": 11, "session_low": 9,
              "week": {"change": 1, "pct": 1}, "month": {"change": 1, "pct": 1}}
             for s in ["AGTLA", "ATL", "ATLH", "DFML", "GAIL", "GHNI", "GHNL"]]
    expr = "smallSymbolCard1321(" + json.dumps(cards[0]) + ", {requested:14,index:null})"
    code = setup + "vm.runInContext(" + json.dumps(source) + ",context);console.log(JSON.stringify(vm.runInContext(" + json.dumps(expr) + ",context)));"
    html = json.loads(subprocess.check_output(["node", "-e", code], text=True))
    assert html.count("<article ") == 1 and "AGTLA" in html
    for label in ["Latest close", "DoD change", "Latest high", "Latest low",
                  "Average", "Volume", "Week to date", "Month to date"]:
        assert label in html


def test_financials_intro_removed_heading_and_controls_kept():
    js = (STATIC / "dividends1339.js").read_text()
    assert "<h3>Financials</h3>" in js
    # Header counts, search, year filter, table and detail card stay.
    assert "dividends ·" in js and "Official" in js
    assert "dividend-search1339" in js and "dividendsDetail1339" in js
    assert "Page ${page} of ${pages}" in js
    # The intro paragraph is gone.
    assert '<p class="muted">' not in js
    assert "Cash dividends on PSX for the last 5 years" not in js
    assert "Still missing" not in js


def test_finresults_intro_removed_heading_and_controls_kept():
    js = (STATIC / "finResults1339.js").read_text()
    assert "<h3>3-Year Financial Announcements</h3>" in js
    assert "announcements ·" in js and "companies" in js
    assert "finresults-search1339" in js and "finResultsDetail1339" in js
    assert "Page ${page} of ${pages}" in js
    # The intro paragraph is gone.
    assert '<p class="muted">' not in js
    assert "Every financial results announcement" not in js
    assert "Pick a company below, or search, to see its announcements" not in js


def test_version_bump_1379():
    main = (ROOT / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.107"') == 6
    assert '"1.3.78"' not in main
    assert 'psx-build-version" content="1.3.107' in html
    assert "Trading workspace · v1.3.107" in html
    assert '<link rel="stylesheet" href="/styles.css?v=1.3.107" />' in html
    assert '<script src="/market1321.js?v=1.3.107"></script>' in html
    assert '<script src="/dividends1339.js?v=1.3.79"></script>' in html
    assert '<script src="/finResults1339.js?v=1.3.79"></script>' in html
    # Unchanged files keep their pins; app.js and abnormal1377.js
    # changed in v1.3.84, so their pins move to 1.3.86.
    assert '<script src="/abnormal1377.js?v=1.3.86"></script>' in html
    assert '<script src="/app.js?v=1.3.106"></script>' in html


# --- v1.3.79 refinements: no Company column in the tables, aligned filters ---

def _node_eval(source_file, call_expr, extra_context=""):
    """Run one expression against a renderer file in node, with the small
    global helpers the renderers rely on stubbed."""
    import json
    import subprocess
    source = (STATIC / source_file).read_text()
    setup = (
        "const vm=require('node:vm');const context={"
        "h:x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('\"','&quot;'),"
        "fmtNum:x=>x==null?'Not available':Number(x).toFixed(2),"
        "fmtDate:x=>String(x),fmtInt:x=>String(x),"
        "plural1339:(n,s,p)=>Number(n)===1?s:(p||s+'s'),"
        "DIVIDENDS_1339:[],FINRESULTS_1339:[],"
        "document:{getElementById:()=>null},"
        + extra_context
        + "};vm.createContext(context);"
    )
    code = (setup + "vm.runInContext(" + json.dumps(source) + ",context);"
            "console.log(vm.runInContext(" + json.dumps(call_expr) + ",context));")
    return subprocess.check_output(["node", "-e", code], text=True)


_DIV_ROW = {
    "symbol": "SNGP", "company": "Sui Northern Gas Pipelines Limited",
    "type": "Final", "fy_ended": "2022-06-30",
    "announcement_date": "2022-09-28", "ex_date": "2022-10-20", "dps": 4.0,
    "cash_pct": 40.0, "face_value": 10, "price_before_ex": 44.9,
    "price_before_ex_date": "2022-10-19", "price_after_ex": 41.0,
    "price_after_ex_date": "2022-10-20", "yield_pct": 8.91,
    "dps_so_far": 4.0, "yield_so_far_pct": 8.91,
    "announcement_close": 44.5, "announcement_close_date": "2022-09-28",
    "source": "PSX Announcement Sheet, 2022-09-28", "status": "Official",
    "note": None,
}
_FIN_ROW = {
    "symbol": "MARI", "company": "Mari Energies Limited",
    "period_type": "Annual", "period_ended": "2024-06-30",
    "basis": "Consolidated", "pbt_mn": 110362.105, "pat_mn": 50000.0,
    "eps": 579.36, "pe_ratio": 4.5, "pe_close": 2600.0,
    "pe_close_date": "2024-08-08", "cash_pct": 1340.0, "bonus_pct": 800.0,
    "right_pct": None, "div_type": "Final",
    "announcement_date": "2024-08-08",
    "source": "PSX Announcement Sheet, 2024-08-08", "status": "Official",
    "note": None,
}


def test_company_column_removed_from_both_tables():
    import json
    div = (STATIC / "dividends1339.js").read_text()
    fin = (STATIC / "finResults1339.js").read_text()
    # No Company header in either table; empty-state colspans drop by one.
    assert "<th>Company</th>" not in div
    assert "<th>Company</th>" not in fin
    assert 'colspan="12"' in div and 'colspan="13"' not in div
    assert 'colspan="16"' in fin and 'colspan="17"' not in fin
    # Render one real row of each table in node: the Symbol cell shows only
    # the symbol, and the company full name appears nowhere in the row.
    div_row = _node_eval(
        "dividends1339.js",
        "dividendsRowHtml1339(" + json.dumps(_DIV_ROW) + ",'dividendsDetail1339')")
    assert "<b>SNGP</b>" in div_row
    assert "Sui Northern Gas Pipelines Limited" not in div_row
    assert div_row.count("<td") == 12
    fin_row = _node_eval(
        "finResults1339.js",
        "finResultsRowHtml1339(" + json.dumps(_FIN_ROW) + ",0)")
    assert "<b>MARI</b>" in fin_row
    assert "Mari Energies Limited" not in fin_row
    assert fin_row.count("<td") == 16
    # ...but the company name stays in both detail cards and in the
    # Financial Announcements company dropdown.
    div_detail = _node_eval(
        "dividends1339.js",
        "dividendsDetailHtml1339(" + json.dumps(_DIV_ROW) + ",'dividendsDetailClose1339')",
        extra_context="DIVIDENDS_1339:[" + json.dumps(_DIV_ROW) + "],")
    assert "Dividend detail: SNGP — Sui Northern Gas Pipelines Limited" in div_detail
    fin_detail = _node_eval(
        "finResults1339.js",
        "finResultsDetailHtml1339(" + json.dumps(_FIN_ROW) + ")")
    assert "Results detail: MARI — Mari Energies Limited" in fin_detail
    assert "['Company',h(d.company)]" in fin
    assert "${h(sym)} — ${h(name)}" in fin


def test_records_filter_bars_aligned():
    css = (STATIC / "styles.css").read_text()
    # The scoped bar is one flex row, labels above the controls, every
    # control the same 44px height.
    assert ".records-filters1379{display:flex;align-items:flex-end;gap:16px;flex-wrap:wrap" in css
    assert ".records-filters1379 label{display:flex;flex-direction:column;gap:6px" in css
    assert ".records-filters1379 label>input,.records-filters1379 label>select{height:44px" in css
    # The scoped label rule comes after the shared .si-search1336 label
    # rule, so it wins where they overlap.
    assert css.index(".records-filters1379 label") > css.index(".si-search1336 label")
    # Both tabs' filter bars carry the scoped class; the shared class stays
    # so the other tabs' bars are untouched.
    div = (STATIC / "dividends1339.js").read_text()
    fin = (STATIC / "finResults1339.js").read_text()
    assert 'class="si-search1336 records-filters1379"' in div
    assert 'class="si-search1336 records-filters1379"' in fin
    assert ".si-search1336 label{display:flex;gap:8px;align-items:center;flex-wrap:wrap}" in css
    # All four Financial Announcements controls and both Financials
    # controls are inside the aligned bar.
    for fragment in ("finResultsSet1339('company'",
                     "finresults-search1339",
                     "finResultsSet1339('year'",
                     "finResultsSet1339('period'"):
        assert fragment in fin
    assert "dividend-search1339" in div and "dividendsSet1339('year'" in div
