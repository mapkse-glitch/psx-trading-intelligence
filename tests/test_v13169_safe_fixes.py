"""Safe-fix round v1.3.169 (audit of 19 Dec 2026, safe items only).

1. JAN/FEB contract matching in Broker Statement holdings.
2. Ledger Balance change colour (more credit green, more debit red).
3. Saved-copy label + retry after a failed broker-statement API load.
4. fmtNum/fmtInt/fmtPct('') -> N/A, never a fabricated zero.
5. Ticker zero change neutral (no green up arrow).
6. Market Explorer top-bar title (VIEW_TITLES market key).
7. Pagination hidden when one page (Sector Intelligence, Monthly Sector).
8. /docs, /redoc, /openapi.json disabled.
Colours #03D815/#F63131, dark default and calculations unchanged.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "psx_app/static"
MAIN = (ROOT / "psx_app/main.py").read_text()
INDEX = (STATIC / "index.html").read_text()
APP = (STATIC / "app.js").read_text()

NODE = shutil.which("node")


def run_node(script):
    if not NODE:
        pytest.skip("node not available")
    proc = subprocess.run([NODE, "-e", script], capture_output=True,
                          text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


STUBS = """
const fmtNum=(v,d=2)=>v==null?'N/A':Number(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const fmtInt=v=>v==null?'N/A':String(Math.round(Number(v)));
const fmtDate=v=>String(v||'—');
const escapeHtml=v=>String(v??'').replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));
const h=escapeHtml;
const pnlClass=v=>v==null?'':Number(v)>0?'pos':Number(v)<0?'neg':'';
const plural1339=(n,s,p)=>Number(n)===1?s:(p||s+'s');
"""


def test_version():
    assert MAIN.count('"1.3.171"') == 6
    assert 'content="1.3.171"' in INDEX
    assert "Trading workspace · v1.3.171" in INDEX
    for asset in ("app.js", "brokerStatement1382.js", "oilTicker13146.js",
                  "marketTickers13151.js", "sectorIntelligence1336.js",
                  "analytics1335.js"):
        assert f"/{asset}?v=1.3.171" in INDEX, asset


def test_broker_jan_feb_matching_ledger_colour_and_saved_label():
    broker = (STATIC / "brokerStatement1382.js").read_text()
    script = STUBS + """
const rec=(date,ledger,ct1,ct2)=>({date,ledger_total:ledger,ledger_total_side:ledger<0?'Cr':'Dr',
 net_worth:-500000,withheld:1000,next_day:[],withdrawals:[],
 holdings:[{s:'OGDC',q:100,close:200},{s:'PPL',q:50,close:100}],
 holdings_total:{mv:25000,q:150},
 futures:[{ct:ct1,q:-100,close:205,diff:0},{ct:ct2,q:-50,close:98,diff:0}],
 futures_total:{out:25400,q:150}});
const BROKER_STATEMENTS_1382={'91404':{name:'Test',cdc:'1',dates:[
 rec('2026-12-18',-100000,'OGDC-DEC','PPL-DECB'),
 rec('2027-01-05',-150000,'OGDC-JANB','PPL-FEB')]}};
let panelCalls=0;
const panelGet1322=async()=>{panelCalls++;throw new Error('down');};
""" + broker + """
(async()=>{
 const out={};
 // JANB/FEB contracts match holdings: future closes + differences shown
 const html=renderBrokerStatement1382('91404');
 out.janFuture=html.includes('205.00')&&html.includes('98.00');
 out.janDiff=html.includes('\\u22125.00')&&html.includes('+2.00');
 out.noSavedLabelInitially=!html.includes('Saved copy');
 // more credit (-100k -> -150k) is green; more debit is red; zero neutral
 out.moreCredit=brokerStmtLedgerChangeClass1382(-150000,-100000);
 out.moreDebit=brokerStmtLedgerChangeClass1382(-50000,-100000);
 out.zeroChange=brokerStmtLedgerChangeClass1382(-100000,-100000);
 out.ledgerCardGreen=/Change vs[^<]*<span class="pos">Rs \\u221250,000/.test(html);
 // failed load: labelled saved copy, not cached forever, retries later
 out.firstLoad=await brokerStmtLoad1385();
 out.failedFlag=brokerStmtApi1385.failed;
 out.loadingCleared=brokerStmtApi1385.loading===null;
 out.savedLabel=renderBrokerStatement1382('91404').includes('Saved copy — live statement data unavailable');
 const callsAfterFail=panelCalls;
 await brokerStmtLoad1385();
 out.throttled=panelCalls===callsAfterFail;
 brokerStmtApi1385.failedAt=0;  // pause elapsed -> next visit retries
 await brokerStmtLoad1385();
 out.retried=panelCalls===callsAfterFail+1;
 console.log(JSON.stringify(out));
})();
"""
    out = run_node(script)
    assert out["janFuture"] and out["janDiff"]
    assert out["noSavedLabelInitially"]
    assert out["moreCredit"] == "pos" and out["moreDebit"] == "neg"
    assert out["zeroChange"] == "" and out["ledgerCardGreen"]
    assert out["firstLoad"] is None and out["failedFlag"]
    assert out["loadingCleared"] and out["savedLabel"]
    assert out["throttled"] and out["retried"]


def test_broker_empty_api_response_retries_and_labels():
    broker = (STATIC / "brokerStatement1382.js").read_text()
    script = STUBS + """
const BROKER_STATEMENTS_1382={'91404':{name:'Test',cdc:'1',dates:[{date:'2026-12-07',
 ledger_total:-1,ledger_total_side:'Cr',net_worth:-2,withheld:0,next_day:[],withdrawals:[],
 holdings:[],holdings_total:{mv:0,q:0},futures:[],futures_total:{out:0,q:0}}]}};
let panelCalls=0;
const panelGet1322=async()=>{panelCalls++;
 return panelCalls===1?{}:{'91404':BROKER_STATEMENTS_1382['91404']};};
""" + broker + """
(async()=>{
 const out={};
 out.emptyLoad=await brokerStmtLoad1385();
 out.failedAfterEmpty=brokerStmtApi1385.failed&&brokerStmtApi1385.data===null;
 out.savedLabel=renderBrokerStatement1382('91404').includes('Saved copy');
 brokerStmtApi1385.failedAt=0;
 const data=await brokerStmtLoad1385();
 out.retryLoaded=!!data&&brokerStmtApi1385.failed===false;
 out.noLabelWhenLive=!renderBrokerStatement1382('91404').includes('Saved copy');
 console.log(JSON.stringify(out));
})();
"""
    out = run_node(script)
    assert out == {"emptyLoad": None, "failedAfterEmpty": True,
                   "savedLabel": True, "retryLoaded": True,
                   "noLabelWhenLive": True}


def test_fmt_empty_is_na_and_market_title():
    start = APP.index("const VIEW_TITLES")
    end = APP.index("function showToast")
    script = APP[start:end] + """
console.log(JSON.stringify({
 title:VIEW_TITLES.market,
 fmtNumEmpty:fmtNum(''),fmtNumSpaces:fmtNum('  '),fmtNumZero:fmtNum(0),
 fmtIntEmpty:fmtInt(''),fmtPctEmpty:fmtPct(''),fmtPctZero:fmtPct(0)}));
"""
    out = run_node(script)
    assert out["title"] == "08 • Market Explorer"
    assert out["fmtNumEmpty"] == out["fmtNumSpaces"] == "N/A"
    assert out["fmtIntEmpty"] == out["fmtPctEmpty"] == "N/A"
    # a real zero still displays as zero
    assert out["fmtNumZero"] == "0.00" and out["fmtPctZero"] == "0.00%"


TICKER_STUBS = """
function makeEl(){return {children:[],style:{},className:'',textContent:'',innerHTML:'',
 classList:{add(){},remove(){}},appendChild(c){this.children.push(c);}};}
const tracks={};
global.document={readyState:'complete',addEventListener(){},
 createElement:()=>makeEl(),
 getElementById:id=>tracks[id]||(tracks[id]=Object.assign(makeEl(),{id}))};
global.setInterval=()=>0;
"""


def test_oil_ticker_zero_neutral():
    js = (STATIC / "oilTicker13146.js").read_text()
    script = TICKER_STUBS + """
global.fetch=async()=>({json:async()=>({
 brent:{price:80,change:0,change_pct:0},
 wti:{price:75,change:1,change_pct:1.33}})});
""" + js + """
setTimeout(()=>{const kids=tracks['oilTickerTrack13146'].children;
 console.log(JSON.stringify({brent:kids[0].innerHTML,wti:kids[1].innerHTML}));},50);
"""
    out = run_node(script)
    assert "oil-up13146" not in out["brent"] and "▲" not in out["brent"]
    assert "$0.00" in out["brent"] and "(0.00%)" in out["brent"]
    assert "oil-up13146" in out["wti"] and "▲" in out["wti"]


def test_market_tickers_zero_neutral_and_missing_pct():
    js = (STATIC / "marketTickers13151.js").read_text()
    script = TICKER_STUBS + """
global.fetch=async()=>({json:async()=>({
 bitcoin:{price:100000,change:0,change_pct:0},
 gold:{price:2600,change:-5,change_pct:-0.19},
 sp500:{price:6000},dow:{price:44000,change:10,change_pct:0.02}})});
""" + js + """
setTimeout(()=>{const kids=tracks['goldBtcTickerTrack13151'].children;
 const idx=tracks['indicesTickerTrack13151'].children;
 console.log(JSON.stringify({btc:kids[0].innerHTML,gold:kids[1].innerHTML,
  sp:idx[0].innerHTML}));},50);
"""
    out = run_node(script)
    assert "oil-up13146" not in out["btc"] and "▲" not in out["btc"]
    assert "$0.00" in out["btc"] and "(0.00%)" in out["btc"]
    assert "oil-down13146" in out["gold"] and "▼" in out["gold"]
    assert "(N/A)" in out["sp"]  # missing change_pct: no throw, no fabrication


def test_pagination_hidden_when_one_page():
    sector = (STATIC / "sectorIntelligence1336.js").read_text()
    analytics = (STATIC / "analytics1335.js").read_text()
    row = ("{symbol:'OGDC',company:'Oil',performance_difference:0,rank_movement:0,"
           "current:{rank:1,return_pct:1,volume:10,score:50,baseline_date:'2026-12-01',"
           "start:100,end:101,change:1,volume_pct:1,sessions:5,expected:5,relative_pct:0,"
           "rating:'Hold',components:{price:1,activity:1,volume_momentum:1,relative:1,consistency:1}},"
           "previous:{return_pct:0,volume:9},equivalent:{return_pct:0,volume:9}}")
    script = STUBS + """
const fmtPct=(v,f)=>v==null?'N/A':Number(v).toFixed(2)+'%';
const el={innerHTML:'',querySelector:()=>null};
global.document={getElementById:()=>el,activeElement:{}};
""" + sector + "\n" + analytics + f"""
const out={{}};
sectorIntel1336.report={{rows:[{row}]}};
siTable1336();
out.sectorOnePage=el.innerHTML;
sectorIntel1336.report={{rows:Array.from({{length:31}},()=>({row}))}};
sectorIntel1336.page=1;siTable1336();
out.sectorTwoPages=el.innerHTML;
const mrow={{symbol:'OGDC',ytd:{{change:1,pct:1,baseline_date:'2026-01-01'}},months:{{}}}};
out.monthlyOnePage=sectorTable1335({{sector:'Energy',months:[],rows:[mrow]}});
analytics1335.page=1;
out.monthlyTwoPages=sectorTable1335({{sector:'Energy',months:[],
 rows:Array.from({{length:51}},()=>mrow)}});
console.log(JSON.stringify(out));
"""
    out = run_node(script)
    for key in ("sectorOnePage", "monthlyOnePage"):
        assert "daily-pages1331" not in out[key], key
        assert "Page 1 of 1" not in out[key], key
    for key in ("sectorTwoPages", "monthlyTwoPages"):
        assert "daily-pages1331" in out[key], key
        assert "Previous" in out[key] and "Next" in out[key], key


def test_docs_and_openapi_disabled():
    assert "docs_url=None" in MAIN
    assert "redoc_url=None" in MAIN
    assert "openapi_url=None" in MAIN
    from fastapi.testclient import TestClient
    from psx_app.main import app
    client = TestClient(app)
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404, path
    # the in-app document endpoints are separate and still routed
    assert client.get("/api/docs").status_code == 200


def test_colours_and_dark_default_preserved():
    css = (STATIC / "styles.css").read_text()
    assert "#03D815" in css and "#F63131" in css
    assert "theme = 'dark'" in INDEX
