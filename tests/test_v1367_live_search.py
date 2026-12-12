"""Live search everywhere (v1.3.67).

Two inputs still waited for Enter/submit and now run as the user types
(debounced): the Matching Rate 1 price range and the Trading Ideas custom
query. Everything else audited already filtered live (Records search inputs
use oninput; sector/screener/Top 5/analyst inputs are oninput or debounced;
selects and date inputs re-render synchronously in their change handler).

The Records year-filter quirk reported three times (count updating only
after leaving the filter) is NOT a code defect: every select handler calls
its render synchronously in the change handler, so there is no blur/Enter
dependency in code. Adding oninput to selects would destroy the select on
the first arrow-key press (the handler rebuilds the container) and
double-render, so selects keep onchange.
"""
import json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'


def _node(program):
    return json.loads(subprocess.check_output(
        ['node', '-e', program], text=True, timeout=60))


def _match1_program(scenario):
    src = (STATIC / 'matching1327.js').read_text()
    return (
        "const vm=require('node:vm');\n"
        "let refreshCalls=0;\n"
        "const fakeError={textContent:''};\n"
        "const context={\n"
        " state:{market:{}},\n"
        " setTimeout,clearTimeout,\n"
        " document:{getElementById:id=>id==='match1Error1327'?fakeError:null},\n"
        " marketRefresh139:()=>{refreshCalls++;return Promise.resolve();},\n"
        "};\n"
        "vm.createContext(context);\n"
        "vm.runInContext(" + json.dumps(src) + ",context);\n"
        "(async()=>{\n"
        " const s=vm.runInContext('match1State1327()',context);\n"
        + scenario +
        "})();\n"
    )


def test_match1_valid_range_applies_live():
    out = _node(_match1_program(
        " s.low='95';s.high='97';\n"
        " vm.runInContext(\"scheduleMatch1Apply1327('low')\",context);\n"
        " await new Promise(r=>setTimeout(r,700));\n"
        " console.log(JSON.stringify({applied:s.applied,refreshCalls}));\n"
    ))
    assert out == {'applied': {'low': 95, 'high': 97, 'includeRecent': True},
                    'refreshCalls': 1}


def test_match1_invalid_and_half_typed_ranges_do_nothing():
    out = _node(_match1_program(
        " s.low='97';s.high='95';\n"
        " vm.runInContext(\"scheduleMatch1Apply1327('low')\",context);\n"
        " await new Promise(r=>setTimeout(r,700));\n"
        " const invalid={applied:s.applied,refreshCalls};\n"
        " s.low='95';s.high='';s.applied=null;refreshCalls=0;\n"
        " vm.runInContext(\"scheduleMatch1Apply1327('high')\",context);\n"
        " await new Promise(r=>setTimeout(r,700));\n"
        " console.log(JSON.stringify({invalid,half:{applied:s.applied,refreshCalls}}));\n"
    ))
    assert out['invalid'] == {'applied': None, 'refreshCalls': 0}
    assert out['half'] == {'applied': None, 'refreshCalls': 0}


def test_match1_keystrokes_debounce_to_one_apply():
    out = _node(_match1_program(
        " s.low='9';s.high='97';\n"
        " vm.runInContext(\"scheduleMatch1Apply1327('low')\",context);\n"
        " await new Promise(r=>setTimeout(r,200));\n"
        " s.low='95';\n"
        " vm.runInContext(\"scheduleMatch1Apply1327('low')\",context);\n"
        " await new Promise(r=>setTimeout(r,700));\n"
        " console.log(JSON.stringify({applied:s.applied,refreshCalls}));\n"
    ))
    assert out == {'applied': {'low': 95, 'high': 97, 'includeRecent': True},
                    'refreshCalls': 1}


def test_match1_wiring_and_ideas_wiring():
    match1 = (STATIC / 'matching1327.js').read_text()
    assert "oninput=\"match1State1327().low=this.value;scheduleMatch1Apply1327('low')\"" in match1
    assert "oninput=\"match1State1327().high=this.value;scheduleMatch1Apply1327('high')\"" in match1
    assert "onchange=\"match1State1327().includeRecent=this.checked;if(match1State1327().applied)match1Apply1327()\"" in match1
    assert "function scheduleMatch1Apply1327(which)" in match1
    assert "setTimeout" in match1 and ",500)" in match1
    app = (STATIC / 'app.js').read_text()
    assert 'oninput="scheduleIdeas139()"' in app
    assert "onkeydown=\"if(event.key==='Enter'){clearTimeout(ideasTimer139);runTradingIdeasGenerator()}\"" in app
    up = (STATIC / 'upgrade139.js').read_text()
    assert "function scheduleIdeas139()" in up
    assert "ideasTimer139" in up and ",650)" in up
    assert "await runTradingIdeasGenerator();" in up
    # The inputs that were already live stay live (regression pins).
    for name, handler in (('dividends1339.js', 'oninput="dividendsSearch1339(this)"'),
                          ('symbolChanges1339.js', 'oninput="symbolSearch1339(this)"'),
                          ('shareSplits1339.js', 'oninput="shareSplitsSearch1339(this)"'),
                          ('sectorIntelligence1336.js', 'oninput="siSearch1336(this.value)"')):
        assert handler in (STATIC / name).read_text(), name


def test_ideas_scheduler_runs_once_and_restores_focus():
    src = (STATIC / 'upgrade139.js').read_text() + '\n' + (STATIC / 'market1321.js').read_text()
    program = (
        "const vm=require('node:vm');\n"
        "const input={value:'OGDC',isConnected:true,focused:false,sel:null,"
        "focus(){this.focused=true;},setSelectionRange(a,b){this.sel=[a,b];}};\n"
        "const context={state:{technical:{},ideas:{}},VIEW_TITLES:{},calls:{n:0},\n"
        " escapeHtml:x=>String(x??''),\n"
        " fmtDate:x=>String(x),fmtNum:x=>x==null?'Not available':Number(x).toFixed(2),"
        "fmtInt:x=>String(x),fmtPct:x=>x==null?'Not available':Number(x).toFixed(2)+'%',"
        "plural1339:(n,s,p)=>Number(n)===1?s:(p||s+'s'),pnlClass:x=>x>0?'pos':x<0?'neg':'',\n"
        " setTimeout,clearTimeout,\n"
        " document:{addEventListener:()=>{},querySelectorAll:()=>[],"
        "getElementById:id=>id==='ideasQueryInput'?input:null,body:{}},\n"
        " MutationObserver:class{observe(){}}};\n"
        "vm.createContext(context);\n"
        "vm.runInContext(" + json.dumps(src) + ",context);\n"
        "vm.runInContext('runTradingIdeasGenerator=async()=>{calls.n++;}',context);\n"
        "(async()=>{\n"
        " vm.runInContext('scheduleIdeas139()',context);\n"
        " await new Promise(r=>setTimeout(r,200));\n"
        " input.value='OGDCX';\n"
        " vm.runInContext('scheduleIdeas139()',context);\n"
        " await new Promise(r=>setTimeout(r,900));\n"
        " console.log(JSON.stringify({calls:context.calls.n,focused:input.focused,sel:input.sel}));\n"
        "})();\n"
    )
    out = _node(program)
    assert out == {'calls': 1, 'focused': True, 'sel': [5, 5]}


def test_version_and_pins():
    main = (ROOT / 'psx_app' / 'main.py').read_text()
    assert main.count('"1.3.106"') == 6
    assert '"1.3.88"' not in main
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.106' in html
    assert 'Trading workspace · v1.3.106' in html
    assert '<script src="/app.js?v=1.3.106"></script>' in html
    # upgrade139.js changed in v1.3.80 (KSE-100 contribution dispatch),
    # so its pin moves to 1.3.80; matching1327.js is unchanged (1.3.67).
    assert '<script src="/upgrade139.js?v=1.3.106"></script>' in html
    assert '<script src="/matching1327.js?v=1.3.67"></script>' in html
