"""3-Year Financial Announcements tab (v1.3.76): REPLACES the 3-Year Dividend
History tab (v1.3.74), which only showed dividend announcements.

- 09 Records gains the 8th tab "3-Year Financial Announcements": ALL results
  announcements (Q1/HY/9M/Annual) for the KSE-100 constituents as of 1 Oct 2026
  (PSX Notice PSX/N-1128) plus 18 blue-chip companies outside the index,
  announcement years 2024–2026: 2,170 rows, 117 companies
  (2024: 698, 2025: 750, 2026: 722). The Financials (dividends) tab is unchanged.
- Columns: Symbol, Period, Period Ended, Basis, PBT (Rs mn), PAT
  (Rs mn), EPS (Rs), P/E, Price (announcement close), Cash Div %, Bonus %,
  Right %, Revenue, Gross Profit, Operating Profit, Announced. (The Company
  column was removed from the table in v1.3.79; the company name stays in
  the detail card and the company dropdown.)
- P/E = the dashboard's own close on the last stored session on/before the
  announcement date (within 30 days) / EPS; null when EPS is zero or negative.
- Revenue / Gross Profit / Operating Profit are NOT on the announcement sheet
  (they live in each company's full accounts): null everywhere (Not available).
- No exact-duplicate rows; a (symbol, period_ended, announcement_date) group
  has at most 2 rows (the Consolidated/Unconsolidated pair).
"""
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"


def _load_data_file():
    text = (STATIC / "finResultsData1339.js").read_text()
    body = text.split("const FINRESULTS_1339=", 1)[1].strip()
    assert body.endswith("];")
    return json.loads(body[:-1])


def test_row_counts_per_year():
    rows = _load_data_file()
    assert len(rows) == 2170
    by_year = Counter(r["announcement_date"][:4] for r in rows)
    assert dict(by_year) == {"2024": 698, "2025": 750, "2026": 722}
    assert len(set(r["symbol"] for r in rows)) == 117


def test_symbol_period_key_no_exact_duplicates():
    rows = _load_data_file()
    seen = set()
    for r in rows:
        k = (r["symbol"], r["period_ended"], r["basis"],
             r["announcement_date"], r["pbt_mn"], r["pat_mn"], r["eps"])
        assert k not in seen, k
        seen.add(k)
    # a (symbol, period_ended, announcement_date) group is at most the
    # Consolidated/Unconsolidated pair
    groups = Counter((r["symbol"], r["period_ended"], r["announcement_date"])
                     for r in rows)
    assert max(groups.values()) == 2
    assert sum(1 for v in groups.values() if v == 2) == 777


def test_pbt_pat_eps_present():
    rows = _load_data_file()
    assert sum(1 for r in rows if r["pbt_mn"] is not None) == 2167
    assert sum(1 for r in rows if r["pat_mn"] is not None) == 2170
    assert sum(1 for r in rows if r["eps"] is not None) == 2160
    # every row traces to a PSX sheet
    assert all(r["source"].startswith("PSX Announcement Sheet, ") for r in rows)
    assert all(r["status"] == "Official" for r in rows)


def test_pe_arithmetic():
    rows = _load_data_file()
    with_pe = [r for r in rows if r["pe_ratio"] is not None]
    assert len(with_pe) == 1940
    # every row has an announcement-date close (within 30 days)
    assert all(r["pe_close"] is not None for r in rows)
    for r in with_pe:
        assert r["eps"] > 0
        assert abs(r["pe_ratio"] - round(r["pe_close"] / r["eps"], 2)) <= 0.011, r
    # P/E is not shown for a loss (EPS <= 0)
    assert sum(1 for r in rows if r["eps"] is not None and r["eps"] <= 0) == 220
    assert all(r["pe_ratio"] is None for r in rows
               if r["eps"] is not None and r["eps"] <= 0)


def test_no_dividend_rows_present():
    rows = _load_data_file()
    no_div = [r for r in rows if r["cash_pct"] is None
              and r["bonus_pct"] is None and r["right_pct"] is None]
    assert len(no_div) == 1635
    assert len(rows) - len(no_div) == 535
    # a loss-making quarter with no dividend MUST appear: PIAHCLA 9M 2026
    pia = [r for r in rows if r["symbol"] == "PIAHCLA"
           and r["announcement_date"] == "2026-12-04"]
    assert len(pia) == 2
    assert {(r["basis"], r["pbt_mn"], r["pat_mn"], r["eps"])
            for r in pia} == {
        ("Consolidated", -98117.89, -99495.78, -19.03),
        ("Unconsolidated", -35877.86, -36005.8, -6.88),
    }
    assert all(r["cash_pct"] is None for r in pia)


def test_spot_rows_mari_and_lotchem():
    rows = _load_data_file()
    mari = [r for r in rows if r["symbol"] == "MARI"
            and r["announcement_date"] == "2024-08-08"]
    assert len(mari) == 1
    assert (mari[0]["cash_pct"], mari[0]["bonus_pct"],
            mari[0]["div_type"]) == (1340.0, 800.0, "Final")
    assert mari[0]["pbt_mn"] == 110362.105 and mari[0]["eps"] == 579.36
    # NOVENTRA's results were announced as LOTCHEM (renamed 30 Nov 2026)
    nov = [r for r in rows if r["symbol"] == "NOVENTRA"]
    assert len(nov) == 12
    assert all("announced-as-LOTCHEM" in (r["note"] or "") or
               "LOTCHEM" in (r["note"] or "") for r in nov)
    # HGFA (a fund) has no results rows in this table
    assert not any(r["symbol"] == "HGFA" for r in rows)
    # ENGROH's 2024 results were announced as ENGRO (renamed Jan 2025)
    engroh = [r for r in rows if r["symbol"] == "ENGROH"]
    assert len(engroh) == 24
    assert sum(1 for r in engroh if "ENGRO" in (r["note"] or "")) == 8


def test_full_accounts_columns_not_available():
    rows = _load_data_file()
    # Revenue / Gross Profit / Operating Profit are not on the announcement
    # sheet: every row shows them as Not available (null), never zero.
    for col in ("revenue_mn", "gross_profit_mn", "operating_profit_mn"):
        assert all(r[col] is None for r in rows), col


def test_tab_replaces_dividend_history():
    records = (STATIC / "records1339.js").read_text()
    assert "finresults" in records
    assert "3-Year Financial Announcements" in records
    assert "renderFinResults1339" in records
    assert "divhistory" not in records
    assert "renderDivHistory1339" not in records
    assert "3-Year Dividend History" not in records
    fin = (STATIC / "finResults1339.js").read_text()
    assert "function renderFinResults1339" in fin
    assert "function finResultsFiltered1339" in fin
    dividends = (STATIC / "dividends1339.js").read_text()
    assert "renderDivHistory1339" not in dividends
    assert "divHistory1339" not in dividends
    # the Financials (dividends) tab itself is untouched
    assert "function renderDividends1339" in dividends
    assert "DIVIDENDS_1339" in dividends


def test_version_bump_1376():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.155"') == 6
    assert '"1.3.75"' not in main
    assert 'psx-build-version" content="1.3.155' in html
    assert "Trading workspace · v1.3.155" in html
    assert '<script src="/app.js?v=1.3.109"></script>' in html
    assert '<script src="/finResultsData1339.js?v=1.3.76"></script>' in html
    assert '<script src="/finResults1339.js?v=1.3.79"></script>' in html
    assert '<script src="/dividends1339.js?v=1.3.79"></script>' in html
    assert '<script src="/records1339.js?v=1.3.142"></script>' in html
    # the new scripts load before records1339.js (which calls the renderer)
    assert html.index("finResults1339.js") < html.index("records1339.js")
    assert html.index("finResultsData1339.js") < html.index("finResults1339.js")
    # the old dividend-history tab leaves no script behind
    assert "divHistory" not in html
