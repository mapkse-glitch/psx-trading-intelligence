"""Basis Change (v1.3.166; inside Broker Statement since v1.3.168)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "psx_app/static/app.js").read_text()
MAIN = (ROOT / "psx_app/main.py").read_text()
SERVICE = (ROOT / "psx_app/services/basis_change13166.py").read_text()


def test_version():
    assert MAIN.count('"1.3.170"') >= 6


def test_table_in_both_accounts_no_tab():
    # v1.3.168: tab removed; table inside Broker Statement both accounts
    assert '["basis_change", "Basis Change"]' not in APP
    assert "basisChangeFill13168" in APP
    assert "/basis-change" in APP
    assert "Difference Change (Rs/share)" in APP
    assert "Amount (Rs)" in APP


def test_colour_rule_decreased_green_increased_red():
    # change < 0 -> pos (green #03D815), change > 0 -> neg (red #F63131)
    assert 'v < 0 ? "pos" : "neg"' in APP
    assert "Green = difference decreased, red = difference increased" in APP


def test_service_formula_and_na():
    assert "ft - rt" in SERVICE and "fy - ry" in SERVICE
    assert "diff_today - diff_yesterday" in SERVICE
    assert "change * quantity" in SERVICE
    assert "total_amount" in SERVICE


def test_endpoint():
    assert '/api/accounts/{account_id}/basis-change' in MAIN
