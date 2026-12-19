"""Overview account cards show the CURRENT MONTH's Net P&L (v1.3.75).

Before: the 01 Overview cards showed YTD net P&L (acc.ytd.net_pnl) under the
label "Net P&L" and the heading "YTD within imported coverage".
After: the cards show the current calendar month's Net P&L (acc.mtd.net_pnl)
under "Net P&L — <Mon YYYY>", the month taken from the account's own latest
trading day, so the card rolls to the new month when fresh data is imported.
The MTD figure is the same summary the account detail page shows (same month
boundaries — 1st of the latest month to the latest trading day — and the same
commission treatment), so the two always agree. The account detail pages
(04/05) are untouched: they still show MTD / QTD / YTD.

Seed dates are Feb 2027: no other test seeds account rows in Feb 2027
(v1.3.73 seeds 2026-12-01/02), so the hand-computed figures below are
order-independent within the shared isolated test DB.
"""
import json
import os
import re
import sqlite3
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"

# (account, date, symbol, buy_qty, buy_value, sell_qty, sell_value,
#  commission, sst, total_charges) — net = (sell-buy) - total_charges.
_SEED = [
    # 91404: Jan 2027 net +988.70; Feb 2027 net -9.605.
    ("91404", "2027-01-15", "OGDC", 100, 10000.0, 100, 11000.0, 10.0, 1.30, 11.30),
    ("91404", "2027-02-02", "OGDC", 50, 5000.0, 50, 5200.0, 5.0, 0.65, 5.65),
    ("91404", "2027-02-04", "PRL", 200, 10000.0, 200, 9800.0, 3.50, 0.455, 3.955),
    # 91269: Jan 2027 net +488.70; Feb 2027 net -111.30.
    ("91269", "2027-01-15", "LUCK", 10, 10000.0, 10, 10500.0, 10.0, 1.30, 11.30),
    ("91269", "2027-02-03", "LUCK", 10, 10000.0, 10, 9900.0, 10.0, 1.30, 11.30),
]

# Hand-computed from the seed: (MTD net, YTD net).
_EXPECTED = {
    "91404": (-9.605, 979.095),
    "91269": (-111.30, 377.40),
}


def _seed_db():
    db_path = Path(os.environ["PSX_DB_PATH"])
    with sqlite3.connect(db_path) as c:
        for row in _SEED:
            c.execute(
                """INSERT OR IGNORE INTO account_daily_symbol_summary
                   (account_id, trade_date, symbol, buy_qty, buy_value,
                    sell_qty, sell_value, commission_amount, sst_amount,
                    total_charges, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?, '2027-02-04')""",
                row,
            )
    return db_path


def test_overview_mtd_equals_account_detail_mtd():
    _seed_db()
    import psx_app.main as main_mod

    main_mod._API_CACHE.clear()
    client = TestClient(main_mod.app)

    ov = client.get("/api/overview?brief=true")
    assert ov.status_code == 200
    data = ov.json()
    for account_id, (mtd_net, ytd_net) in _EXPECTED.items():
        key = f"account_{account_id}"
        dash = data[key]
        # The Overview payload carries the same MTD dict the detail page uses.
        assert pytest.approx(dash["mtd"]["net_pnl"], abs=1e-6) == mtd_net
        assert pytest.approx(dash["ytd"]["net_pnl"], abs=1e-6) == ytd_net
        # MTD really is the latest month only, not the year: it differs from YTD.
        assert dash["mtd"]["net_pnl"] != pytest.approx(dash["ytd"]["net_pnl"], abs=1e-6)
        # The account detail endpoint agrees exactly, same day, same data.
        detail = client.get(f"/api/accounts/{account_id}")
        assert detail.status_code == 200
        mtd_summary = detail.json()["mtd_summary"]
        assert pytest.approx(mtd_summary["net_pnl"], abs=1e-9) == dash["mtd"]["net_pnl"]
        # Month boundaries: 1st of the latest trading day's month to that day.
        latest = dash["latest_trading_day"]
        assert mtd_summary["start"] == latest[:8] + "01"
        assert mtd_summary["end"] == latest


def test_overview_cards_render_mtd_not_ytd():
    app_js = (STATIC / "app.js").read_text()
    # The card builder uses MTD; no YTD figure remains in the Overview cards.
    assert "acc.mtd.net_pnl" in app_js
    assert "YTD within imported coverage" not in app_js
    assert "Current month within imported coverage" in app_js
    assert "overviewAccountCardHtml(acc,id,brokerRows13159([id]))" in app_js
    card_fn = _extract_function(app_js, "overviewAccountCardHtml")
    assert "acc.mtd.net_pnl" in card_fn
    assert "acc.ytd.net_pnl" not in card_fn
    assert "Net P&amp;L" in card_fn and "fmtMonthYear(acc.latest_trading_day)" in card_fn


def test_version_bump_1375():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.169"') == 6
    assert '"1.3.74"' not in main
    assert 'psx-build-version" content="1.3.169' in html
    assert "Trading workspace · v1.3.169" in html
    # app.js changed this round, so its pin moves to 1.3.76; records1339.js
    # also changed (the dividend-history tab was replaced), so its pin moves
    # to 1.3.76; dividendsData1339.js is unchanged (1.3.74). dividends1339.js
    # changed again in v1.3.79 (the Financials intro paragraph was removed).
    assert '<script src="/app.js?v=1.3.169"></script>' in html
    assert '<script src="/dividendsData1339.js?v=1.3.169"></script>' in html
    assert '<script src="/dividends1339.js?v=1.3.169"></script>' in html
    assert '<script src="/records1339.js?v=1.3.169"></script>' in html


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


def _run_card_renderer(tmp_path):
    """Render the Overview account cards in node with canned data."""
    app_js = (STATIC / "app.js").read_text()
    names = ("fmtMonthYear", "overviewAccountCardHtml", "fmtNum", "fmtInt",
             "fmtDate", "pnlClass", "plural1339", "escapeHtml")
    fns = "\n".join(_extract_function(app_js, n) for n in names)
    harness = tmp_path / "overview_mtd_harness.js"
    harness.write_text(
        fns + "\n"
        "const accA={latest_trading_day:'2026-12-04',trading_days_count:4,symbols_count:12,"
        "has_commission_review:false,mtd:{net_pnl:19072.86},ytd:{net_pnl:289406.29}};\n"
        "const accB={latest_trading_day:'2026-11-28',trading_days_count:20,symbols_count:8,"
        "has_commission_review:true,mtd:{net_pnl:-1322.80},ytd:{net_pnl:52490.20}};\n"
        "console.log(JSON.stringify({cardA:overviewAccountCardHtml(accA,'91404'),"
        "cardB:overviewAccountCardHtml(accB,'91269'),"
        "dec:fmtMonthYear('2026-12-04'),jan:fmtMonthYear('2027-01-15'),"
        "none:fmtMonthYear(null),bad:fmtMonthYear('not-a-date')}));\n"
    )
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def test_card_renders_current_month_mtd(tmp_path):
    out = _run_card_renderer(tmp_path)
    card_a, card_b = out["cardA"], out["cardB"]
    # 91404: the card shows December's 19,072.86 — not the YTD 289,406.29.
    assert "19,072.86" in card_a
    assert "289,406.29" not in card_a
    assert "Net P&amp;L — Dec 2026" in card_a
    assert "ACCOUNT 91404" in card_a
    assert "account-value pos" in card_a
    # 91269: its own latest day is in November, so its label is Nov 2026 —
    # the month is per-account, not a hardcoded page-wide month.
    assert "-1,322.80" in card_b
    assert "52,490.20" not in card_b
    assert "Net P&amp;L — Nov 2026" in card_b
    assert "account-value neg" in card_b
    assert "Commission review required" in card_b
    # The month helper itself.
    assert out["dec"] == "Dec 2026"
    assert out["jan"] == "Jan 2027"
    assert out["none"] == "—"
    assert out["bad"] == "not-a-date"
