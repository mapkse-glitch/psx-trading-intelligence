"""v1.3.166: Overview cards — no days/symbols counts; yellow separator
lines aligned across all three cards (equal-height flex, fixed header,
footer pinned to bottom, note space reserved)."""
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"


def test_no_days_symbols_counts_on_overview_cards():
    app = (STATIC / "app.js").read_text()
    start = app.index("function overviewAccountCardHtml")
    end = app.index("async function renderOverview")
    block = app[start:end]
    assert "trading_days_count" not in block
    assert "symbols_count" not in block
    assert "This month" not in block
    assert block.count('class="account-footer"') == 2
    assert block.count("account-note13160") == 2  # reserved in every card


def test_yellow_lines_aligned_css():
    css = (STATIC / "styles.css").read_text()
    assert ".grid-3.account-overview{align-items:stretch}" in css
    assert ".grid-3.account-overview>.account-card{display:flex;flex-direction:column;height:100%}" in css
    assert ".grid-3.account-overview .account-card-top{min-height:44px}" in css
    assert ".grid-3.account-overview .account-value{white-space:nowrap}" in css
    assert ".grid-3.account-overview .account-broker13159{flex:1 1 auto}" in css
    assert ".grid-3.account-overview .account-footer{margin-top:auto}" in css
    assert ".grid-3.account-overview .account-note13160{min-height:2.6em" in css


def test_version_13160():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.166"') == 6
    assert 'psx-build-version" content="1.3.166' in html
    assert "/app.js?v=1.3.166" in html and "/styles.css?v=1.3.166" in html
