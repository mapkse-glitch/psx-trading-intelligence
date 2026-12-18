"""KSE 100 Index Point Contribution tab (v1.3.80): free-float
market-cap-weighted contributions, date-effective compositions,
split-adjusted free-float shares, PSX-portal regression for 4 Dec 2026.

The 4 Dec 2026 fixture is the PSX data portal's own KSE100 table for
that session: LDCP (previous close) and CURRENT (close) per symbol.
The portal also published each symbol's IDX POINT that day, so the
test asserts the service reproduces PSX's own numbers — UBL -1203.68,
FFC +77.88, MEBL +242.31, FCCL -103.04 — and that the contributions
sum to the actual index change -453.49.
"""
import tempfile
from pathlib import Path

from psx_app.database.schema import get_connection, init_db
from psx_app.services.kse100_contribution1380 import (
    Kse100Contribution,
    _composition_on,
    _ff_on_date,
    _load_data,
)

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "psx_app/static"

DEC04=[
    ('ABL', 170.21, 170.58),
    ('ABOT', 1025.0, 1016.51),
    ('AGP', 152.21, 152.03),
    ('AHCL', 14.12, 14.17),
    ('AICL', 83.09, 82.1),
    ('AIRLINK', 109.41, 108.86),
    ('AKBL', 110.99, 114.82),
    ('APL', 565.25, 565.51),
    ('ATLH', 1606.95, 1609.98),
    ('ATRL', 900.53, 903.33),
    ('BAFL', 57.97, 58.87),
    ('BAHL', 160.22, 164.11),
    ('BML', 67.71, 65.45),
    ('BNWM', 64.95, 66.47),
    ('BOP', 30.1, 30.47),
    ('BWCL', 449.56, 446.05),
    ('CHCC', 291.99, 291.0),
    ('CNERGY', 11.25, 11.5),
    ('COLG', 1224.64, 1223.62),
    ('CPHL', 62.87, 61.67),
    ('DCR', 38.65, 38.66),
    ('DGKC', 202.47, 196.98),
    ('EFERT', 217.53, 220.94),
    ('ENGROH', 294.85, 300.18),
    ('FABL', 93.29, 93.6),
    ('FATIMA', 154.65, 154.92),
    ('FCCL', 61.65, 58.32),
    ('FFC', 576.73, 579.46),
    ('FFL', 15.11, 15.29),
    ('FHAM', 28.66, 28.71),
    ('GADT', 294.21, 294.58),
    ('GAL', 520.36, 525.81),
    ('GHGL', 39.84, 39.98),
    ('GHNI', 1197.23, 1199.06),
    ('GLAXO', 328.99, 332.54),
    ('HALEON', 667.62, 661.71),
    ('HBL', 294.66, 296.16),
    ('HCAR', 202.9, 203.85),
    ('HGFA', 13.43, 13.65),
    ('HINOON', 988.16, 988.51),
    ('HMB', 101.03, 101.59),
    ('HUBC', 210.47, 213.84),
    ('IBFL', 241.94, 241.94),
    ('ILP', 101.92, 101.31),
    ('IMAGE', 21.96, 21.98),
    ('INDU', 1808.54, 1830.43),
    ('INIL', 147.9, 147.89),
    ('ISL', 84.0, 83.94),
    ('JDWS', 898.0, 898.14),
    ('JVDC', 136.11, 137.83),
    ('KAPCO', 27.15, 27.1),
    ('KEL', 5.82, 5.76),
    ('KOHC', 92.64, 90.32),
    ('KTML', 45.26, 44.75),
    ('LCI', 180.94, 181.17),
    ('LUCK', 419.88, 418.0),
    ('MARI', 720.32, 719.04),
    ('MCB', 391.98, 395.21),
    ('MEBL', 530.19, 545.07),
    ('MLCF', 107.59, 100.94),
    ('MTL', 296.59, 297.81),
    ('MUREB', 895.37, 898.01),
    ('NATF', 331.52, 336.9),
    ('NBP', 171.87, 173.34),
    ('NCPL', 49.07, 48.95),
    ('NESTLE', 7020.0, 7009.32),
    ('NML', 129.59, 129.48),
    ('NOVENTRA', 24.28, 24.32),
    ('NPL', 52.37, 51.66),
    ('OGDC', 306.34, 306.85),
    ('PAEL', 33.51, 33.36),
    ('PAKT', 1540.92, 1566.57),
    ('PGLC', 18.92, 18.56),
    ('PIBTL', 13.17, 13.24),
    ('PIOC', 282.46, 265.71),
    ('PKGS', 630.34, 630.02),
    ('POL', 667.38, 668.59),
    ('POWER', 21.74, 21.56),
    ('PPL', 216.2, 218.59),
    ('PSEL', 1128.48, 1147.2),
    ('PSO', 353.06, 353.46),
    ('PSX', 42.67, 42.63),
    ('PTC', 43.75, 44.04),
    ('SAZEW', 1431.28, 1421.43),
    ('SCBPL', 59.48, 59.49),
    ('SEARL', 79.05, 80.26),
    ('SHFA', 448.2, 446.16),
    ('SNGP', 89.17, 88.79),
    ('SRVI', 170.01, 168.94),
    ('SSGC', 24.25, 23.98),
    ('SSOM', 454.72, 497.13),
    ('SYS', 118.84, 116.63),
    ('TGL', 190.92, 192.25),
    ('THALL', 523.02, 530.0),
    ('THCCL', 75.25, 74.54),
    ('TPLRF1', 9.11, 9.04),
    ('TRG', 54.55, 54.74),
    ('UBL', 380.97, 342.87),
    ('UPFL', 26536.14, 26566.33),
    ('YOUW', 6.65, 6.59)
]


def _bar(c, sym, d, close, pr, o=None, h=None, l=None):
    c.execute(
        "INSERT INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (d, sym, o if o is not None else close, h if h is not None else close,
         l if l is not None else close, close, pr, close, 1000),
    )


def _idx(c, d, close):
    c.execute("INSERT INTO index_ohlcv(trade_date,pr_close,open,high,low,close) VALUES (?,?,?,?,?,?)",
              (d, close, close, close, close, close))


def _fresh_db():
    tmp = Path(tempfile.mkdtemp(prefix="psx-kse100contrib-"))
    db = tmp / "app.db"
    init_db(db)
    return db


def test_data_file_loads():
    data = _load_data()
    assert data["meta"]["snapshot_date"] == "2026-12-04"
    assert len(data["free_float_shares"]) == 104  # 100 current + 4 outgoing
    assert all(v > 0 for v in data["free_float_shares"].values())
    comps = {c["effective_from"]: c for c in data["compositions"]}
    assert len(comps["2026-04-01"]["symbols"]) == 100
    assert len(comps["2026-10-01"]["symbols"]) == 100
    assert "PSX/N-305" in comps["2026-04-01"]["source"]
    assert "PSX/N-1128" in comps["2026-10-01"]["source"]
    assert data["aliases"]["NOVENTRA"][0]["symbol"] == "LOTCHEM"
    assert data["aliases"]["NOVENTRA"][0]["until"] == "2026-11-29"
    adj = {(a["symbol"], a["effective_date"]): a["factor"] for a in data["split_adjustments"]}
    assert adj[("BAFL", "2026-04-20")] == 2
    assert adj[("MTL", "2026-06-22")] == 2
    assert adj[("SRVI", "2026-08-24")] == 10
    assert adj[("NATF", "2026-12-14")] == 5
    divs = {(d["symbol"], d["ex_date"]): d["dps"] for d in data["dividend_ex_dates"]}
    assert len(divs) == 139  # constituent cash-dividend ex-dates, 1 Apr - 4 Dec 2026
    assert divs[("AGP", "2026-04-13")] == 6.0
    assert divs[("NESTLE", "2026-04-09")] == 256.0


def test_ff_adjustment_across_splits():
    data = _load_data()
    from datetime import date
    snap = date(2026, 12, 4)
    ff = data["free_float_shares"]["BAFL"]
    assert _ff_on_date(data, "BAFL", date(2026, 4, 19), snap) == ff / 2
    assert _ff_on_date(data, "BAFL", date(2026, 4, 20), snap) == ff
    assert _ff_on_date(data, "BAFL", date(2026, 12, 4), snap) == ff
    natf = data["free_float_shares"]["NATF"]
    assert _ff_on_date(data, "NATF", date(2026, 12, 13), snap) == natf
    assert _ff_on_date(data, "NATF", date(2026, 12, 14), snap) == natf * 5
    # No split for UBL inside the range: snapshot value throughout.
    ubl = data["free_float_shares"]["UBL"]
    assert _ff_on_date(data, "UBL", date(2026, 4, 1), snap) == ubl
    assert _ff_on_date(data, "UBL", date(2026, 11, 1), snap) == ubl


def test_composition_selection():
    data = _load_data()
    from datetime import date
    apr = _composition_on(data, date(2026, 6, 1))
    assert apr["effective_from"] == "2026-04-01"
    assert "HUMNL" in apr["symbols"] and "IMAGE" not in apr["symbols"]
    assert "MEHT" in apr["symbols"] and "BML" not in apr["symbols"]
    oct_ = _composition_on(data, date(2026, 11, 1))
    assert oct_["effective_from"] == "2026-10-01"
    assert "IMAGE" in oct_["symbols"] and "HUMNL" not in oct_["symbols"]
    assert "BML" in oct_["symbols"] and "RMPL" not in oct_["symbols"]
    assert _composition_on(data, date(2026, 3, 31)) is None


def test_formula_and_reconciliation_synthetic():
    data = _load_data()
    db = _fresh_db()
    with get_connection(db) as c:
        # 1 Jun 2026 (Apr composition): UBL down 10, FFC up 10, LUCK flat.
        _idx(c, "2026-05-29", 100000.0)
        _bar(c, "UBL", "2026-06-01", 990.0, 1000.0)
        _bar(c, "FFC", "2026-06-01", 510.0, 500.0)
        _bar(c, "LUCK", "2026-06-01", 200.0, 200.0)
        ff = {s: float(data["free_float_shares"][s]) for s in ("UBL", "FFC", "LUCK")}
        ffmc = ff["UBL"] * 1000.0 + ff["FFC"] * 500.0 + ff["LUCK"] * 200.0
        divisor = ffmc / 100000.0
        expected = {
            "UBL": ff["UBL"] * -10.0 / divisor,
            "FFC": ff["FFC"] * 10.0 / divisor,
            "LUCK": 0.0,
        }
        net = sum(expected.values())
        _idx(c, "2026-06-01", 100000.0 + net)
        c.commit()
    r = Kse100Contribution(db).report("2026-06-01")
    assert r["status"] == "OK" and r["as_of"] == "2026-06-01"
    assert r["composition"]["effective_from"] == "2026-04-01"
    rows = {x["symbol"]: x for x in r["rows"]}
    for sym, want in expected.items():
        assert abs(rows[sym]["contribution"] - want) < 0.01, sym
    assert rows["UBL"]["type"] == "Dragger"
    assert rows["FFC"]["type"] == "Gainer"
    assert rows["LUCK"]["type"] == "Flat"
    weights = sum(x["weight_pct"] for x in r["rows"] if x["weight_pct"] is not None)
    assert abs(weights - 100.0) < 0.01
    assert abs(r["totals"]["net"] - r["totals"]["actual"]) < 0.01
    assert abs(r["totals"]["residual"]) < 0.01
    assert r["top_gainers"][0]["symbol"] == "FFC"
    assert r["top_draggers"][0]["symbol"] == "UBL"
    assert r["sectors"]  # sector grouping populated from the reference
    assert abs(sum(s["points"] for s in r["sectors"]) - r["totals"]["net"]) < 0.01
    assert r["counts"]["missing"] == 97  # the other 97 constituents have no bars


def test_dec04_matches_psx_portal():
    """The 4 Dec 2026 session, seeded from the PSX portal's own table:
    the service must reproduce the portal's published IDX POINT values
    and the contributions must sum to the actual index change."""
    db = _fresh_db()
    with get_connection(db) as c:
        _idx(c, "2026-12-03", 174242.79)
        _idx(c, "2026-12-04", 173789.30)
        for sym, ldcp, cur in DEC04:
            _bar(c, sym, "2026-12-03", ldcp, ldcp)
            _bar(c, sym, "2026-12-04", cur, ldcp)
        c.commit()
    r = Kse100Contribution(db).report("2026-12-04")
    assert r["status"] == "OK" and r["as_of"] == "2026-12-04"
    assert r["composition"]["effective_from"] == "2026-10-01"
    rows = {x["symbol"]: x for x in r["rows"]}
    assert abs(rows["UBL"]["contribution"] - (-1203.68)) < 0.05
    assert abs(rows["FFC"]["contribution"] - 77.88) < 0.05
    assert abs(rows["MEBL"]["contribution"] - 242.31) < 0.05
    assert abs(rows["FCCL"]["contribution"] - (-103.04)) < 0.05
    assert abs(rows["LUCK"]["contribution"] - (-29.78)) < 0.05
    assert abs(rows["ENGROH"]["contribution"] - 173.52) < 0.05
    assert abs(rows["HUBC"]["contribution"] - 118.17) < 0.05
    assert abs(r["totals"]["net"] - (-453.49)) < 0.05
    assert abs(r["totals"]["actual"] - (-453.49)) < 0.01
    assert abs(r["totals"]["residual"]) < 0.05
    assert r["top_draggers"][0]["symbol"] == "UBL"
    assert r["top_gainers"][0]["symbol"] == "MEBL"
    assert r["counts"]["with_data"] == 100 and r["counts"]["missing"] == 0


def test_dividend_ex_date_uses_unadjusted_previous_close():
    # AGP went ex-dividend Rs 6.00 on 13 Apr 2026: 10 Apr close 197.70,
    # 13 Apr pr_close 191.70 (dividend-adjusted), 13 Apr close 180.96.
    # The KSE-100 is a price index and does not adjust for cash
    # dividends, so the base must be 197.70, not 191.70.
    db = _fresh_db()
    with get_connection(db) as c:
        _idx(c, "2026-04-10", 100000.0)
        _idx(c, "2026-04-13", 100000.0)
        _bar(c, "AGP", "2026-04-10", 197.70, 194.47)
        _bar(c, "AGP", "2026-04-13", 180.96, 191.70)
        c.commit()
    r = Kse100Contribution(db).report("2026-04-13")
    assert r["status"] == "OK"
    row = {x["symbol"]: x for x in r["rows"]}["AGP"]
    assert row["prev_close"] == 197.70
    assert row["pr_close_feed"] == 191.70
    assert row["ex_dividend"] is True and row["dps"] == 6.0
    assert abs(row["change_rs"] - (-16.74)) < 0.01
    assert r["ex_dividend"] == [{"symbol": "AGP", "dps": 6.0}]


def test_date_snapping_and_range():
    db = _fresh_db()
    with get_connection(db) as c:
        _idx(c, "2026-04-01", 100000.0)
        _idx(c, "2026-04-03", 100100.0)
        _idx(c, "2026-04-06", 100200.0)
        _bar(c, "UBL", "2026-04-03", 1000.0, 990.0)
        _bar(c, "UBL", "2026-04-06", 1010.0, 1000.0)
        c.commit()
    svc = Kse100Contribution(db)
    # Saturday 4 Apr snaps to Friday 3 Apr.
    r = svc.report("2026-04-04")
    assert r["status"] == "OK" and r["as_of"] == "2026-04-03" and r["requested"] == "2026-04-04"
    # A date after the latest stored session snaps to the latest session.
    r = svc.report("2026-04-20")
    assert r["status"] == "OK" and r["as_of"] == "2026-04-06"
    # Before the supported range: NOT_SUPPORTED, not a crash.
    r = svc.report("2026-03-31")
    assert r["status"] == "NOT_SUPPORTED" and r["supported_from"] == "2026-04-01"
    # No date: latest stored session.
    r = svc.report()
    assert r["status"] == "OK" and r["as_of"] == "2026-04-06"
    try:
        svc.report("not-a-date")
    except ValueError:
        pass
    else:
        raise AssertionError("bad date must raise ValueError")


def test_alias_noventra_uses_lotchem_bars():
    db = _fresh_db()
    with get_connection(db) as c:
        _idx(c, "2026-09-30", 100000.0)
        _idx(c, "2026-10-01", 100050.0)
        # Only LOTCHEM traded before the 30 Nov 2026 rename.
        _bar(c, "LOTCHEM", "2026-10-01", 5.50, 5.00)
        c.commit()
    r = Kse100Contribution(db).report("2026-10-01")
    assert r["status"] == "OK"
    rows = {x["symbol"]: x for x in r["rows"]}
    assert rows["NOVENTRA"]["close"] == 5.50
    assert rows["NOVENTRA"]["prev_close"] == 5.00
    assert rows["NOVENTRA"]["contribution"] is not None


def test_frontend_wiring_and_ticket_idiom():
    market = (STATIC / "market1321.js").read_text()
    assert "['kse100contrib','KSE 100 Index Point Contribution']" in market
    upgrade = (STATIC / "upgrade139.js").read_text()
    assert "renderKse100Contrib1380" in upgrade
    index = (STATIC / "index.html").read_text()
    assert "/kse100contrib1380.js?v=1.3.168" in index
    js = (STATIC / "kse100contrib1380.js").read_text()
    assert "ticket=ticket||beginViewRender(container)" in js
    assert "/api/v139/market/kse100-contribution" in js
    assert "Top 10 Gainers" in js and "Top 10 Draggers" in js
    assert "Reconciliation residual" in js
    assert "Went ex-dividend today" in js
    routes = (ROOT / "psx_app/upgrade_routes.py").read_text()
    assert "/market/kse100-contribution" in routes and "Kse100Contribution" in routes
    assert (ROOT / "psx_app/reference/kse100_contribution.json").exists()
    main = (ROOT / "psx_app/main.py").read_text()
    assert 'version="1.3.168"' in main
    assert 'content="1.3.168"' in index


def test_v1381_no_intro_text_and_aligned_filters():
    """v1.3.81: the tab keeps only the heading — the intro paragraph and
    the free-float method paragraph are gone (a one-line snap note shows
    only when the picked date was not a trading day); the filter bar uses
    the aligned .kse100-filters1381 row (labels above same-height 44px
    controls, button aligned to the bottom)."""
    js = (STATIC / "kse100contrib1380.js").read_text()
    assert "KSE 100 Index Point Contribution" in js
    assert "For a chosen trading day, every KSE-100 company" not in js
    assert "free-float market capitalisation divided by the index divisor" not in js
    assert "kse100-filters1381" in js
    assert "si-search1336" not in js
    css = (STATIC / "styles.css").read_text()
    assert ".kse100-filters1381{display:flex;align-items:flex-end;gap:16px" in css
    assert ".kse100-filters1381 label>input{height:44px" in css
    assert ".kse100-filters1381 .btn{height:44px}" in css
    index = (STATIC / "index.html").read_text()
    assert "/styles.css?v=1.3.168" in index
