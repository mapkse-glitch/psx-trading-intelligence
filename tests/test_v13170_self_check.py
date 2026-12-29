from tools.daily_announcement_check import parse_results, parse_actions

SHEET = """CORPORATE ANNOUNCEMENT SHEET
Corporate Financial Results & Payout Declarations
1 JDWS JDW Sugar Mills Limited
Annual/Yearly 
Accounts 
(SEP-2026)
Consolidated / 
Unconsolidated 2,947.91 / 5,627.12 3,712.45 / 5,802.74 64.07 / 100.43 100 - - -
2 MIRKS Mirpurkhas Sugar Mills Limited Annual/Yearly Accounts (SEP-2026) Unconsolidated (553.25) (577.15) (8.67) - - - -
Corporate Action & Entitlements
1 JDWS JDW Sugar Mills Limited Final Dividend 100 - - AGM 2027-01-11 2027-01-12 2027-01-19 2027-01-19
Board Meeting in Progress"""

def test_parse_results():
    rows = parse_results(SHEET)
    assert [r["symbol"] for r in rows] == ["JDWS", "JDWS", "MIRKS"]  # dual basis, v1.3.193
    assert rows[0]["period"] == "Annual" and rows[0]["year_ended"] == "2026-09-30"

def test_parse_actions_ex_date():
    rows = parse_actions(SHEET)
    assert rows[0]["cash_pct"] == 100 and rows[0]["ex_date"] == "2027-01-11"

def test_workflow_free_schedule():
    y = open(".github/workflows/daily-announcement-check.yml").read()
    assert "15 12 * * 1-5" in y and "35 13 * * 1-5" in y
