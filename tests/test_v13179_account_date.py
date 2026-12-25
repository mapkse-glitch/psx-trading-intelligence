"""v1.3.179 account top date: broker primary, trade summary secondary."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_data_dates_broker_keys():
    src=(ROOT/"psx_app/main.py").read_text()
    assert 'dates["broker" + account]' in src
    assert "MAX(statement_date) FROM broker_statements WHERE account_id=?" in src
    assert 'dates["acc" + account]' in src  # existing key kept
def test_badge_wiring():
    js=(ROOT/"psx_app/static/app.js").read_text()
    assert "acc91404:'broker91404'" in js and "acc91269:'broker91269'" in js
    assert "'Broker '+fmtDate(broker)" in js
    assert "' · Trade summary '+fmtDate(trade)" in js
def test_version():
    assert 'version="1.3.179"' in (ROOT/"psx_app/main.py").read_text()
    assert "1.3.179" in (ROOT/"psx_app/static/index.html").read_text()
