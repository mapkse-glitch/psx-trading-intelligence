/* Abnormal Behaviour (Market Explorer tab): every equity symbol with a run
   of 3+ consecutive estimated upper locks or 3+ consecutive lower locks,
   from 1 Oct 2023 to the latest stored session. Live backend endpoint
   /api/v139/market/abnormal-behaviour — no baked data file, so the tab
   stays current as new sessions are imported. */
const abnormal1377={filter:'all',search:'',sort:'gain_pct',direction:'desc',page:1,report:null};
function abnormalNorm1377(v){return String(v||'').toLowerCase().replace(/\s+/g,'');}
function abnormalSet1377(key,value){abnormal1377[key]=value;if(key!=='page')abnormal1377.page=1;return renderAbnormal1377(document.getElementById('viewContainer'));}
function abnormalSearch1377(input){abnormal1377.search=input.value;abnormal1377.page=1;renderAbnormal1377(document.getElementById('viewContainer'));const next=document.getElementById('abnormal-search1377');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function abnormalSort1377(key){const s=abnormal1377;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=(key==='symbol'||key==='qualified'||key==='below_pct')?'asc':'desc';}s.page=1;return renderAbnormal1377(document.getElementById('viewContainer'));}
function abnormalFiltered1377(){
 const s=abnormal1377,q=abnormalNorm1377(s.search);
 let rows=(s.report?.rows||[]).filter(r=>(s.filter==='all'||(s.filter==='upper'&&(r.qualified_by==='Upper'||r.qualified_by==='Both'))||(s.filter==='lower'&&(r.qualified_by==='Lower'||r.qualified_by==='Both')))&&(!q||abnormalNorm1377(r.symbol).includes(q)||abnormalNorm1377(r.company).includes(q)));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 const val=r=>key==='symbol'?r.symbol:key==='base'?r.base:key==='high'?r.high:key==='gain_rs'?r.gain_rs:key==='gain_pct'?r.gain_pct:key==='current'?r.current:key==='below_rs'?r.below_high_rs:key==='below_pct'?r.below_high_pct:key==='max_streak'?r.max_streak:key==='qualified'?r.qualified_by:r.gain_pct;
 rows=[...rows].sort((a,b)=>{const x=val(a),y=val(b);if(x==null&&y==null)return a.symbol.localeCompare(b.symbol);if(x==null)return 1;if(y==null)return -1;const c=(typeof x==='number'?x-y:String(x).localeCompare(String(y)))*dir;return c||a.symbol.localeCompare(b.symbol);});
 return rows;
}
function abnormalRsCell1377(v,tone){return v==null?'Not available':`<span class="${tone||''}">${fmtNum(v)}</span>`;}
function abnormalPctCell1377(v){return v==null?'Not available':`<span class="${pnlClass(v)}">${fmtPct(v,false)}</span>`;}
function abnormalDateCell1377(v){return v==null?'Not available':h(fmtDate(v));}
function abnormalHeadsHtml1377(s){
 const sortHead=(key,label)=>`<th aria-sort="${s.sort===key?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="abnormalSort1377('${key}')">${h(label)}${s.sort===key?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`;
 return sortHead('symbol','Symbol')+sortHead('base','Base (1 Oct 2023)')+sortHead('high','High since 1 Oct 2023')+'<th>High Date</th>'+sortHead('gain_rs','Gain (Rs)')+sortHead('gain_pct','Gain (%)')+sortHead('current','Current')+sortHead('below_rs','Below High (Rs)')+sortHead('below_pct','Below High (%)')+'<th class="num">Max Upper Streak</th><th class="num">Max Lower Streak</th>'+sortHead('qualified','Qualified By')+sortHead('max_streak','Longest Streak');
}
function abnormalRowHtml1377(r){
 const ls=r.longest_streak||{};
 const longest=ls.count?`${fmtInt(ls.count)} · ${h(ls.side)}<br><small class="muted">${h(fmtDate(ls.start))} – ${h(fmtDate(ls.end))}</small>`:'Not available';
 return `<tr><td><b>${h(r.symbol)}</b><br><small class="muted">${h(r.company||'Company name unavailable')}</small></td><td class="num">${r.base==null?'Not available':`${fmtNum(r.base)}<br><small class="muted">${h(fmtDate(r.base_date))}</small>`}</td><td class="num">${abnormalRsCell1377(r.high,'pos')}</td><td>${abnormalDateCell1377(r.high_date)}</td><td class="num">${abnormalRsCell1377(r.gain_rs,'pos')}</td><td class="num">${abnormalPctCell1377(r.gain_pct)}</td><td class="num">${r.current==null?'Not available':`${fmtNum(r.current)}<br><small class="muted">${h(fmtDate(r.current_date))}</small>`}</td><td class="num">${r.below_high_rs==null?'Not available':`<span class="${r.below_high_rs>0?'neg':''}">${fmtNum(r.below_high_rs)}</span>`}</td><td class="num">${abnormalPctCell1377(r.below_high_pct)}</td><td class="num">${fmtInt(r.max_upper_streak)}</td><td class="num">${fmtInt(r.max_lower_streak)}</td><td>${h(r.qualified_by)}</td><td>${longest}</td></tr>`;
}
async function renderAbnormal1377(container,ticket){
 ticket=ticket||beginViewRender(container);
 const s=abnormal1377;
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='abnormal';
 let html=marketTabs1321('abnormal');
 try{
  // Fresh read on every render: panelGet1322 caches for 30s and the cache
  // is revision-scoped, so a new import is picked up automatically.
  s.report=await panelGet1322('/api/v139/market/abnormal-behaviour');
  if(!current())return;
  const r=s.report;
  if(!r||r.status!=='OK'){container.innerHTML=html+'<section class="card"><h3>Abnormal Behaviour unavailable</h3><p>No imported cash prices are available.</p></section>';enhanceWorkspace();return;}
  const rows=abnormalFiltered1377(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
  const c=r.counts||{};
  const heads=abnormalHeadsHtml1377(s);
  const pageRows=rows.slice((page-1)*50,page*50);
  const body=pageRows.map(abnormalRowHtml1377).join('');
  html+=`<section class="card"><div class="card-header"><h3>Abnormal Behaviour</h3><span>${fmtInt(c.total||0)} qualifying ${plural1339(c.total||0,'symbol')} · as of ${h(fmtDate(r.as_of))}</span></div><p class="muted">Every equity symbol with a run of 3 or more consecutive estimated upper locks or 3 or more consecutive lower locks, from 1 Oct 2023 to the latest stored session (${h(fmtDate(r.first_session))} – ${h(fmtDate(r.as_of))}). ${fmtInt(c.upper_only||0)} qualified on upper locks only, ${fmtInt(c.lower_only||0)} on lower locks only, ${fmtInt(c.both||0)} on both — out of ${fmtInt(r.universe||0)} symbols with imported prices. Base is the last stored close on or before 1 Oct 2023 (1 Oct 2023 was a Sunday, so normally Fri 29 Sep 2023); a symbol listed later shows Not available for the base and the two gain columns. High is the highest session high since 1 Oct 2023 — the first date is shown when the same high occurs more than once. Gain is high minus base, in rupees and in percent. Current is the latest stored close. Below High is how far the current rate sits under that high, in rupees and in percent. Locks are estimated from imported prices using the Price Limit Checker rule (upper lock: the greater of the previous close +10% or +PKR 1; lower lock: the greater of −10% or −PKR 1, rounded to paisa) — they are estimates, not official PSX lock records. Prices are as imported, not split-adjusted, so a split after the base date makes the fall from the high look larger.</p><div class="si-search1336"><label>Lock direction <select aria-label="Filter by lock direction" onchange="abnormalSet1377('filter',this.value)"><option value="all"${s.filter==='all'?' selected':''}>All qualifying symbols</option><option value="upper"${s.filter==='upper'?' selected':''}>Upper locks</option><option value="lower"${s.filter==='lower'?' selected':''}>Lower locks</option></select></label><label>Search symbol or company <input id="abnormal-search1377" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="abnormalSearch1377(this)"></label></div><div class="table-wrap" tabindex="0" role="region" aria-label="Abnormal behaviour"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="13">No symbols match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'symbol')}</span>`:`<button class="btn btn-secondary" onclick="abnormalSet1377('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'symbol')}</span><button class="btn btn-secondary" onclick="abnormalSet1377('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div></section>`;
  if(current()){container.innerHTML=html;enhanceWorkspace();}
 }catch(e){if(current())container.innerHTML=html+`<section class="card"><h3>Abnormal Behaviour unavailable</h3><p>${h(e.message)}</p><button class="btn btn-secondary" onclick="renderAbnormal1377(document.getElementById('viewContainer'))">Retry</button></section>`;}
}
