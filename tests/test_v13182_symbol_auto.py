"""v1.3.183 symbol/name changes: ACPL->FALCON + LSEVL->MVL rows and
GitHub Actions self-check auto-append of PSX 'Change of Security Name &
Symbol' notices (Muhammad 26 Dec 2026). Exact notice strings used."""
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "dac", ROOT / "tools" / "daily_announcement_check.py")
dac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dac)

# Exact titles: PSX/N-1644 image (LSEVL) and PSX notices list (ACPL).
LSEVL_TITLE = ("Change of Security Name & Symbol from "
               "‘LSE Ventures Limited’ “LSEVL” to "
               "‘Market Ventures Limited’ “MVL”")
ACPL_TITLE = ("Change of Security Name & Symbol from Attock Cement "
              "Pakistan Limited (ACPL) to Falcon Cement Limited (FALCON)")
# Exact notice body text from PSX/N-1644 (Muhammad's image, 24 Dec 2026).
LSEVL_NOTICE = (
    "PSX/N-1644 December 24, 2026 Change of Security Name & Symbol from "
    "‘LSE Ventures Limited’ “LSEVL” to ‘Market Ventures Limited’ “MVL” "
    "All market participants are hereby informed that the security name of "
    "LSE Ventures Limited has been changed as Market Ventures Limited and "
    "the National Clearing Company of Pakistan Limited (NCCPL) has assigned "
    "new Security Symbol i.e. MVL, as per request of the Company. "
    "The new Security Name and Symbol, as mentioned above, shall be "
    "effective from Tuesday, December 29, 2026.")


def _rows():
    proc = subprocess.run(
        ["node", "-e",
         "const fs=require('fs');eval(fs.readFileSync("
         f"'{ROOT}/psx_app/static/symbolChangesData1339.js','utf8')"
         "+'\\n;console.log(JSON.stringify(SYMBOL_CHANGES_1339));');"],
        capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_two_new_rows_top():
    rows = _rows()
    assert len(rows) == 180
    assert rows[0] == {"old": "ACPL", "nw": "FALCON", "date": "2026-12-29",
                       "oldCompany": "Attock Cement Pakistan Limited",
                       "newCompany": "Falcon Cement Limited",
                       "source": "PSX Notice (24-Dec-2026)", "status": "Official"}
    assert rows[1]["old"] == "LSEVL" and rows[1]["nw"] == "MVL"
    assert rows[1]["date"] == "2026-12-29"
    assert rows[1]["source"] == "PSX Notice PSX/N-1644 (24-Dec-2026)"


def test_title_parse_exact_strings():
    assert dac.parse_symbol_title(LSEVL_TITLE) == {
        "old": "LSEVL", "nw": "MVL", "oldCompany": "LSE Ventures Limited",
        "newCompany": "Market Ventures Limited"}
    assert dac.parse_symbol_title(ACPL_TITLE) == {
        "old": "ACPL", "nw": "FALCON",
        "oldCompany": "Attock Cement Pakistan Limited",
        "newCompany": "Falcon Cement Limited"}
    # Name-only / junk never invents a symbol.
    assert dac.parse_symbol_title(
        "Change of Security Name from Foo Limited to Bar Limited") is None
    assert dac.parse_symbol_title("UNUSUAL MOVEMENT IN PRICE") is None


def test_notice_parse_exact_string():
    n = dac.parse_notice_text(LSEVL_NOTICE)
    assert n == {"effective_date": "2026-12-29", "notice_no": "PSX/N-1644",
                 "notice_date": "2026-12-24"}
    # Older format (SICL->SWL, PSX/N-673): no weekday.
    n2 = dac.parse_notice_text(
        "PSX/N-673 June 25, 2025 ... shall be effective from July 02, 2025.")
    assert n2["effective_date"] == "2025-07-02"
    assert dac.parse_notice_text("no date here") is None


def test_process_appends_and_dedupes(tmp_path, monkeypatch):
    data = tmp_path / "symbolChangesData1339.js"
    data.write_text(
        "// changes (1 entries, newest first).\nconst SYMBOL_CHANGES_1339=[\n"
        '{old:"LOTCHEM",nw:"NOVENTRA",date:"2026-11-30",'
        'oldCompany:"Lotte Chemical Pakistan Limited",'
        'newCompany:"Noventra Limited",source:"PSX Notice PSX/N-1399 '
        '(13-Nov-2026)",status:"Official"},\n];\n')
    monkeypatch.setattr(dac, "STATIC", tmp_path)
    page = (f'<a href="/download/document/1.pdf">{LSEVL_TITLE}</a>'
            f'<a href="/download/document/2.pdf">{ACPL_TITLE}</a>'
            '<a href="/x">UNUSUAL MOVEMENT</a>')
    pdfs = {"https://dps.psx.com.pk/download/document/1.pdf": LSEVL_NOTICE,
            "https://dps.psx.com.pk/download/document/2.pdf":
            "December 24, 2026 effective from Tuesday, December 29, 2026"}
    monkeypatch.setattr(dac, "sheet_text", lambda b: b.decode())
    added = dac.process_symbol_changes(
        fetch_page=lambda: page,
        fetch_pdf=lambda u: b"%PDF" + pdfs[u].encode())
    assert added == 2
    text = data.read_text()
    assert "(3 entries, newest first)" in text
    assert text.index('"ACPL"') < text.index('"LOTCHEM"')  # newest first
    assert '"MVL"' in text and "PSX/N-1644 (24-Dec-2026)" in text
    # Second run: dedupe, nothing added, file unchanged.
    before = data.read_text()
    assert dac.process_symbol_changes(
        fetch_page=lambda: page,
        fetch_pdf=lambda u: b"%PDF" + pdfs[u].encode()) == 0
    assert data.read_text() == before


def test_workflow_commits_symbol_file_and_version():
    wf = (ROOT / ".github/workflows/daily-announcement-check.yml").read_text()
    assert "symbolChangesData1339.js" in wf
    assert 'version="1.3.183"' in (ROOT / "psx_app/main.py").read_text()
    assert "1.3.183" in (ROOT / "psx_app/static/index.html").read_text()
