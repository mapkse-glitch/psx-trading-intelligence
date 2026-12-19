"""Basis Change moved inside Broker Statement (v1.3.168).

Muhammad: remove the Basis Change tab; shift the table inside the
Broker Statement tab, before the Daily History table (after CDC
Holdings + Futures (Hedge)), both accounts. Columns, colours, total
and dates heading unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "psx_app/static/app.js").read_text()
BROKER = (ROOT / "psx_app/static/brokerStatement1382.js").read_text()
MAIN = (ROOT / "psx_app/main.py").read_text()
INDEX = (ROOT / "psx_app/static/index.html").read_text()


def test_version():
    assert MAIN.count('"1.3.169"') >= 6
    assert 'content="1.3.169"' in INDEX
    assert "/app.js?v=1.3.169" in INDEX
    assert "/brokerStatement1382.js?v=1.3.169" in INDEX


def test_no_basis_change_tab_ten_account_tabs():
    assert '["basis_change", "Basis Change"]' not in APP
    assert 'activeTab === "basis_change"' not in APP
    for tab in ("broker_statement", "dashboard", "daily_summary",
                "daily_detail", "mtd_qtd_ytd", "weekly_summary",
                "monthly_yearly", "symbol_perf", "trade_log", "data_checks"):
        assert f'["{tab}"' in APP


def test_table_inside_broker_statement_before_daily_history():
    slot = BROKER.index('id="basisChange13168-')
    assert BROKER.index("CDC Holdings") < slot
    assert BROKER.index("Futures (Hedge)") < slot
    assert slot < BROKER.index(">Daily History<")
    assert BROKER.index(">Daily History<") < BROKER.index("Withdrawals — all dates")
    assert "basisChangeFill13168(accountId)" in APP


def test_columns_colours_total_kept():
    assert "Basis Change — Ready-Future Difference Change" in APP
    assert "Difference Change (Rs/share)" in APP
    assert "Amount (Rs)" in APP
    assert 'class="data-table basis-change13167"' in APP
    assert 'const colour = v => v == null || v === 0 ? "" : (v < 0 ? "pos" : "neg");' in APP
    assert "Green = difference decreased, red = difference increased" in APP
