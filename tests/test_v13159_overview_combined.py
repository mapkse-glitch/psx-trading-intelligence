"""v1.3.168: Overview combined-total card first, sums of both accounts."""
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATIC = REPO / "psx_app" / "static"


def _extract(src, name):
    m = re.search(r"(?:async\s+)?function\s+" + re.escape(name) + r"\s*\(", src)
    assert m, name
    i = src.index("{", m.end())
    depth = 0
    for j in range(i, len(src)):
        depth += {"{": 1, "}": -1}.get(src[j], 0)
        if depth == 0:
            return src[m.start():j + 1]
    raise AssertionError(name)


def test_combined_card_first_and_sums(tmp_path):
    app = (STATIC / "app.js").read_text()
    assert "BOTH ACCOUNTS — TOTAL" in app
    assert app.index("overviewCombinedCardHtml13159(a,b") < app.index(
        "overviewAccountCardHtml(acc,id,brokerRows13159([id]))")
    assert 'class="grid-3 account-overview"' in app
    names = ("fmtMonthYear", "fmtNum", "fmtInt", "fmtDate", "pnlClass",
             "plural1339", "overviewBrokerTotals13159",
             "overviewBrokerRowsHtml13159", "overviewCombinedCardHtml13159")
    fns = "\n".join(_extract(app, n) for n in names)
    harness = tmp_path / "h.js"
    harness.write_text(fns + """
const a={latest_trading_day:'2026-12-17',trading_days_count:68,symbols_count:104,has_commission_review:true,mtd:{net_pnl:23202.56,trading_days:11,symbols_count:23}};
const b={latest_trading_day:'2026-12-17',trading_days_count:42,symbols_count:57,has_commission_review:true,mtd:{net_pnl:15056.86,trading_days:7,symbols_count:19}};
const r1={date:'2026-12-17',net_worth:-11924705.12,ledger_total:-1717557.93,holdings_total:{mv:9767270},futures_total:{out:9799530},withheld:439877.19,next_day:[{narration:'DFC DEMAND',credit:697718,debit:0}]};
const r2={date:'2026-12-17',net_worth:-19137388.22,ledger_total:-1878605.01,holdings_total:{mv:16439740},futures_total:{out:16493310},withheld:819043.21,next_day:[{narration:'DFC DEMAND',credit:1207941,debit:0}]};
const t=overviewBrokerTotals13159([r1,r2]);
console.log(JSON.stringify({card:overviewCombinedCardHtml13159(a,b,overviewBrokerRowsHtml13159(t)),t}));
""")
    proc = subprocess.run(["node", str(harness)], capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    card, t = out["card"], out["t"]
    assert "38,259.42" in card  # MTD Net P&L total
    assert "18 days" not in card and "42 symbols" not in card  # counts removed v1.3.170
    assert "Dec 2026" in card
    assert abs(t["netWorth"] - 31062093.34) < 0.01
    assert abs(t["ledger"] - (-1690503.94)) < 0.01
    assert "Rs 31,062,093.34" in card
    assert "Rs 1,690,503.94 Cr" in card
    assert "Rs 26,207,010" in card and "Rs 26,292,840" in card
    assert "Rs 85,830" in card  # hedge difference unsigned
    assert "Rs 1,258,920.40" in card and "Rs 1,905,659" in card


def test_version_13160():
    main = (REPO / "psx_app" / "main.py").read_text()
    html = (STATIC / "index.html").read_text()
    assert main.count('"1.3.170"') == 6
    assert 'psx-build-version" content="1.3.170' in html
    assert "/app.js?v=1.3.170" in html and "/styles.css?v=1.3.170" in html
