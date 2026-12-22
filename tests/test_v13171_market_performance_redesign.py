import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def node(expr):
    src=(ROOT/'psx_app/static/performance1325.js').read_text()
    code="""const vm=require('node:vm');const c={state:{},h:x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'),fmtDate:x=>String(x??'—'),fmtNum:(x,d=2)=>x==null?'N/A':Number(x).toFixed(d),fmtInt:x=>String(x),fmtPct:x=>String(x)+'%',pnlClass:x=>x>0?'pos':x<0?'neg':'',number1321:x=>String(x),plural1339:()=>'shares',clearCalendarNotice1311:()=>{},enhanceWorkspace:()=>{},URLSearchParams,console};vm.createContext(c);"""
    code+='vm.runInContext('+json.dumps(src)+',c);console.log(JSON.stringify(vm.runInContext('+json.dumps(expr)+',c)));'
    return json.loads(subprocess.check_output(['node','-e',code],text=True))

REPORT={'index':{'close':169085,'date':'2026-12-18','baseline_date':'2026-12-11','change':-1322,'pct':-0.78},
 'coverage':{'observed_dates':5,'volume':1000},
 'charts':[{'id':'scrip_percentage_gainers','rows':[{'name':'SSOM','value':11.12}]},
           {'id':'scrip_percentage_losers','rows':[{'name':'NATF','value':-79.16}]}],
 'combo':{'sectors':['BANKS','Other'],'volume_source':'Imported','buckets':[
   {'date':'2026-12-14','volume':600,'sectors':{'BANKS':400,'Other':200},'index_change':-205,'index_date':'2026-12-14','baseline_date':'2026-12-11'},
   {'date':'2026-12-15','volume':400,'sectors':{'BANKS':100,'Other':300},'index_change':100,'index_date':'2026-12-15','baseline_date':'2026-12-14'}]}}

def test_kpi_strip_and_deep_combo_hover():
    html=node(f"perfKpis171({json.dumps(REPORT)},'weekly')+perfCombo1325({json.dumps(REPORT['combo'])},'weekly',{json.dumps(REPORT)})")
    assert 'perf-kpis171' in html and 'Period return' in html and 'Best bucket' in html
    assert 'cumulative -205 pts' in html and '60.0% of period' in html
    assert 'Top sector: BANKS 66.7%' in html and 'data-tip171' in html

def test_leader_hover_deep_not_repeat():
    chart={'id':'scrip_percentage_gainers','title':'Gainers','tone':'pos','unit':'%','rows':[
      {'name':'SSOM','value':11.12,'difference':73.11,'sector':'VANASPATI','close':730.76,'baseline':657.65,'baseline_date':'2026-12-11','date':'2026-12-18'}]}
    html=node(f"perfChart1325({json.dumps(chart)},{json.dumps(REPORT)})")
    assert 'Sector: VANASPATI' in html and 'Close 730.76 PKR' in html
    assert 'Move +73.11 PKR (+11.12%)' in html and 'KSE100 same period: -0.78%' in html
    assert 'perf-rank171' in html

def test_version_and_colours():
    html=(ROOT/'psx_app/static/index.html').read_text()
    css=(ROOT/'psx_app/static/styles.css').read_text()
    assert 'performance1325.js?v=1.3.174' in html
    assert '#03D815' in css and '#F63131' in css

def test_doughnuts_share_and_deep_hover():
    html=node(f"perfDonuts171({json.dumps(REPORT)},'weekly')")
    assert 'Up vs down buckets' in html and 'Sector volume share' in html
    assert 'Net index move: -205 pts' in html and 'Share of period: 50.0%' in html
    assert '#03D815' in html and '#F63131' in html
