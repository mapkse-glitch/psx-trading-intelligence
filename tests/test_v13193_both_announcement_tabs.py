"""v1.3.193: every financial announcement updates BOTH Announcement & XD
Dates and 3-Year Financial Announcements in the same self-check run
(Muhammad, 29 Dec 2026). KPUS 28 Dec was in AXD only; now in both."""
import json
from tools.daily_announcement_check import parse_results

SHEET = """CORPORATE ANNOUNCEMENT SHEET
Corporate Financial Results & Payout Declarations
1 ABHI ABHI Microfinance Bank Limited 3rd Quarter/ Nine Months (SEP-2026) Consolidated 3,782.83 2,401.46 2.88 - - - -
2 MQTM Maqbool Textile Mills Limited 1st Quarter (SEP-2026) Consolidated (174.49) (186.32) (10.11) - - - -
3 TICL The Thal Industries Corporation Limited Annual/Yearly Accounts (SEP-2026) Consolidated 331.66 514.62 34.26 20 - - -
Corporate Action & Entitlements
1 TICL The Thal Industries Corporation Limited Final Dividend 20 - - AGM 2027-01-18 2027-01-19 2027-01-26 2027-01-26
Board Meeting in Progress"""

def test_parse_figures_all_period_names():
    rows = parse_results(SHEET)
    assert [(r["symbol"], r["period"]) for r in rows] == [
        ("ABHI", "Third Quarter"), ("MQTM", "First Quarter"), ("TICL", "Annual")]
    assert rows[0]["pat_mn"] == 2401.46 and rows[0]["eps"] == 2.88
    assert rows[1]["pbt_mn"] == -174.49 and rows[1]["eps"] == -10.11
    assert rows[2]["cash_pct"] == 20.0

def test_dual_basis_two_rows():
    sheet = SHEET.replace(
        "1 ABHI ABHI Microfinance Bank Limited 3rd Quarter/ Nine Months (SEP-2026) Consolidated 3,782.83 2,401.46 2.88 - - - -",
        "1 JDWS JDW Sugar Mills Limited Annual/Yearly Accounts (SEP-2026) Consolidated / Unconsolidated 2,947.91 / 5,627.12 3,712.45 / 5,802.74 64.07 / 100.43 100 - - -")
    rows = [r for r in parse_results(sheet) if r["symbol"] == "JDWS"]
    assert [(r["basis"], r["eps"]) for r in rows] == [
        ("Consolidated", 64.07), ("Unconsolidated", 100.43)]

def _load(fname, const):
    s = open(f"psx_app/static/{fname}").read()
    return json.JSONDecoder().raw_decode(s[s.index("[", s.index(const)):])[0]

def test_kpus_in_both_tabs():
    axd = _load("announcementXdData13161.js", "ANNOUNCEMENT_XD_13161")
    fin = _load("finResultsData1339.js", "FINRESULTS_1339")
    assert any(r["symbol"] == "KPUS" and r["announcement_date"] == "2026-12-28" for r in axd)
    k = [r for r in fin if r["symbol"] == "KPUS"]
    assert len(k) == 1 and k[0]["pat_mn"] == 89.19 and k[0]["eps"] == 5.57
    assert k[0]["announcement_date"] == "2026-12-28"

def test_workflow_commits_fin_results():
    y = open(".github/workflows/daily-announcement-check.yml").read()
    assert "finResultsData1339.js" in y and "announcementXdData13161.js" in y

def test_version():
    assert "1.3.193" in open("psx_app/main.py").read()
    assert "v1.3.193" in open("psx_app/static/index.html").read()
