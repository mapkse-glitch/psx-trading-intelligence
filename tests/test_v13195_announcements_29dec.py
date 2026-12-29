import json, pathlib
S=pathlib.Path(__file__).resolve().parent.parent/"psx_app/static"
def load(f,c):
 s=(S/f).read_text(); i=s.index("[",s.index(c)); return json.JSONDecoder().raw_decode(s[i:])[0]
def test_29dec_both_tabs():
 axd=load("announcementXdData13161.js","ANNOUNCEMENT_XD_13161")
 fin=load("finResultsData1339.js","FINRESULTS_1339")
 for sym in ["HABSM","JSML","NONS","SANE","GLOT"]:
  assert any(r["symbol"]==sym and r["year_ended"]=="2026-09-30" for r in axd),sym
  assert any(r["symbol"]==sym and r["period_ended"]=="2026-09-30" for r in fin),sym
 div=load("dividendsData1339.js","DIVIDENDS_1339")
 assert any(r["symbol"]=="HABSM" and r["announcement_date"]=="2026-12-29" and r["dps"]==6.0 for r in div)
 assert "1.3.195" in (S/"index.html").read_text()
