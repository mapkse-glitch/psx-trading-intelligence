"""v1.3.168: Comprehensive Detail PDF linked from Overview (Muhammad, 18 Dec 2026).

Standing rule: every future dashboard/schedule change also updates the
Comprehensive Detail .md + PDF in the same round and redeploys the PDF
(psx_app/static/PSX-Dashboard-Comprehensive-Detail.pdf) with that round.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "psx_app" / "static"


def test_pdf_present_in_static():
    pdf = STATIC / "PSX-Dashboard-Comprehensive-Detail.pdf"
    assert pdf.is_file()
    assert pdf.read_bytes()[:5] == b"%PDF-"
    assert pdf.stat().st_size > 10000


def test_overview_link_opens_pdf_new_tab():
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'href="/PSX-Dashboard-Comprehensive-Detail.pdf"' in app
    assert "Comprehensive Detail (PDF)" in app
    assert 'target="_blank"' in app


def test_version_13165():
    assert 'version="1.3.168"' in (ROOT / "psx_app" / "main.py").read_text(encoding="utf-8")
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    assert 'content="1.3.168"' in index
    assert "app.js?v=1.3.168" in index
