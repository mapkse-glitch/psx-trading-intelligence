const shareSplits1339={search:'',year:'',sort:'date',direction:'desc',page:1,detail:null};
/* Client date in YYYY-MM-DD (local). */
function shareSplitsToday1339(override){
 if(override)return override;
 const d=new Date();
 return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
}
function shareSplitsData1339(){return (typeof SHARE_SPLITS_1339!=='undefined'&&Array.isArray(SHARE_SPLITS_1339))?SHARE_SPLITS_1339:[];}
/* DATE-AWARE Upcoming rule (lesson from the NOVENTRA badge bug): a split is Upcoming
   only while its effective date is after today. Never driven by a static note. */
function shareSplitsIsUpcoming1339(r, today){
 const now=shareSplitsToday1339(today);
 return String(r.effective_date)>now;
}
function shareSplitsUpcomingBadge1339(r, today){
 return shareSplitsIsUpcoming1339(r, today)?' <span class="badge badge-amber">Upcoming</span>':'';
}
function shareSplitsSet1339(key,value){shareSplits1339[key]=value;if(key!=='page')shareSplits1339.page=1;return renderShareSplits1339(document.getElementById('viewContainer'));}
function shareSplitsSearch1339(input){shareSplits1339.search=input.value;shareSplits1339.page=1;renderShareSplits1339(document.getElementById('viewContainer'));const next=document.getElementById('share-split-search1339');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function shareSplitsSort1339(key){const s=shareSplits1339;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=key==='date'?'desc':'asc';}s.page=1;return renderShareSplits1339(document.getElementById('viewContainer'));}
function shareSplitsDetail1339(sym, date){shareSplits1339.detail={symbol:sym,date:date};return renderShareSplits1339(document.getElementById('viewContainer'));}
function shareSplitsDetailClose1339(){shareSplits1339.detail=null;return renderShareSplits1339(document.getElementById('viewContainer'));}
function shareSplitsFiltered1339(){
 const s=shareSplits1339,q=s.search.trim().toLowerCase();
 let rows=shareSplitsData1339().filter(r=>(!s.year||r.effective_date.slice(0,4)===s.year)&&(!q||[r.symbol,r.company].some(v=>String(v).toLowerCase().includes(q))));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 rows=[...rows].sort((a,b)=>{let x=key==='date'?a.effective_date:key==='symbol'?a.symbol:a.company,y=key==='date'?b.effective_date:key==='symbol'?b.symbol:b.company;return String(x).localeCompare(String(y))*dir||b.effective_date.localeCompare(a.effective_date);});
 return rows;
}
function shareSplitsHighCell1339(value, date){
 if(value==null)return 'N/A';
 return `${fmtNum(value)}<br><small class="muted">${h(fmtDate(date))}</small>`;
}
/* Face value per share before and after the split, e.g. "Rs.10 → Rs.2". */
function shareSplitsFaceCell1339(r){
 if(r.face_value_before==null||r.face_value_after==null)return 'N/A';
 const f=v=>v===1?'Re.1':'Rs.'+v;
 return `${f(r.face_value_before)} → ${f(r.face_value_after)}`;
}
/* Last closing price from the dashboard's own data (baked at build time, refreshed live). */
function shareSplitsLastCloseCell1339(r){
 if(r.last_close==null)return 'N/A';
 return `${fmtNum(r.last_close)}<br><small class="muted">${h(fmtDate(r.last_close_date))}</small>`;
}
/* What one share would cost today if the split had never happened: last close scaled
   back to pre-split terms. For a split not yet effective the split has not happened,
   so the no-split price is simply today's close. */
function shareSplitsNoSplitPrice1339(r, today){
 if(r.last_close==null)return null;
 if(shareSplitsIsUpcoming1339(r, today))return r.last_close;
 // Consolidation (reverse split): the price rose by the factor, so undoing it
 // divides by the exact consolidation factor, not by the rounded ratio.
 const factor=Number(r.consolidation_factor);
 if(Number.isFinite(factor)&&factor>1)return r.last_close/factor;
 const num=parseInt(String(r.ratio).split(':')[0],10);
 return Number.isFinite(num)?r.last_close*num:null;
}
function shareSplitsNoSplitCell1339(r, today){
 const v=shareSplitsNoSplitPrice1339(r, today);
 if(v==null)return 'N/A';
 return fmtNum(v);
}
/* Shared split block for the Explorer company/title cards (Quick View, Symbol vs
   Index, Symbol Insights): one compact table per symbol, newest first. Returns ''
   when the symbol has no split, so symbols without splits render nothing extra. */
function splitInfoHtml1339(sym, today){
 if(!sym)return '';
 const rows=shareSplitsData1339().filter(r=>String(r.symbol).toUpperCase()===String(sym).trim().toUpperCase()).sort((a,b)=>b.effective_date.localeCompare(a.effective_date));
 if(!rows.length)return '';
 const label=rows.length>1?'Stock Splits':'Stock Split';
 const body=rows.map(r=>`<tr><td><b>${h(r.symbol)}</b></td><td>${h(r.ratio_label)}</td><td>${h(fmtDate(r.effective_date))}${shareSplitsUpcomingBadge1339(r, today)}</td><td class="num">${shareSplitsHighCell1339(r.pre_split_high,r.pre_split_high_date)}</td><td class="num">${shareSplitsHighCell1339(r.post_split_high,r.post_split_high_date)}</td><td class="num">${shareSplitsFaceCell1339(r)}</td><td class="num" data-split-nosplit="${h(r.symbol)}|${h(r.effective_date)}">${shareSplitsNoSplitCell1339(r, today)}</td></tr>`).join('');
 return `<section class="card split-info1339"><div class="card-header"><h3>${label}</h3></div><div class="table-wrap" tabindex="0" role="region" aria-label="Stock splits for ${h(rows[0].symbol)}"><table class="data-table"><thead><tr><th>Symbol</th><th>Ratio</th><th>Effective Date</th><th class="num">Pre-Split High</th><th class="num">Post-Split High</th><th class="num">Face Value</th><th class="num">Price if No Split</th></tr></thead><tbody>${body}</tbody></table></div><p class="muted"><button class="text-button" onclick="openSplitShares1339()">View all splits in Records</button></p></section>`;
}
function openSplitShares1339(){
 if(typeof records1339==='undefined'||typeof switchView!=='function')return;
 records1339.tab='sharesplits';
 switchView('records');
}
/* Live refresh of the last close: the baked value is shown immediately and kept as the
   fallback; when the dashboard's symbol API answers, the stored rows and the visible
   cells are updated in place (no full re-render, so search focus is never lost). */
let shareSplitsRefreshAt1339=0, shareSplitsRefreshBusy1339=false, shareSplitsLiveDone1339=false;
function shareSplitsLive1339(){
 if(shareSplitsLiveDone1339||typeof fetch!=='function')return;shareSplitsLiveDone1339=true;
 const items=shareSplitsData1339().map(r=>({symbol:r.symbol,old_symbol:r.old_symbol,effective_date:r.effective_date}));
 fetch('/api/v139/records/share-splits-live?items='+encodeURIComponent(JSON.stringify(items))).then(r=>r.json()).then(d=>{
  let changed=false;
  (d.rows||[]).forEach(x=>{const r=shareSplitsData1339().find(y=>y.symbol===x.symbol&&y.effective_date===x.effective_date);if(!r)return;
   ['close_before','close_before_date','pre_split_high','pre_split_high_date','post_split_high','post_split_high_date'].forEach(k=>{if(x[k]!=null&&r[k]!==x[k]){r[k]=x[k];changed=true;}});});
  if(changed&&document.getElementById('share-split-search1339'))renderShareSplits1339(document.getElementById('viewContainer'));
 }).catch(()=>{});
}
function shareSplitsRefreshCloses1339(){
 if(typeof fetch!=='function'||shareSplitsRefreshBusy1339)return;
 const now=Date.now();
 if(now-shareSplitsRefreshAt1339<300000)return; /* at most once every 5 minutes */
 shareSplitsRefreshBusy1339=true;shareSplitsRefreshAt1339=now;
 const syms=[...new Set(shareSplitsData1339().map(r=>r.symbol))];
 Promise.all(syms.map(sym=>fetch('/api/v139/market/symbol/'+encodeURIComponent(sym)+'?n=1').then(res=>res.json()).then(d=>{
  const ls=d&&d.latest_symbol;
  if(!ls||ls.close==null||!ls.trade_date)return;
  shareSplitsData1339().forEach(r=>{if(r.symbol===sym){r.last_close=ls.close;r.last_close_date=ls.trade_date;}});
  document.querySelectorAll('[data-split-close="'+sym+'"]').forEach(el=>{const row=shareSplitsData1339().find(r=>r.symbol===sym);if(row)el.innerHTML=shareSplitsLastCloseCell1339(row);});
  document.querySelectorAll('[data-split-nosplit^="'+sym+'|"]').forEach(el=>{const key=el.getAttribute('data-split-nosplit').split('|');const row=shareSplitsData1339().find(r=>r.symbol===key[0]&&r.effective_date===key[1]);if(row)el.textContent=shareSplitsNoSplitCell1339(row);});
 }).catch(()=>{}))).finally(()=>{shareSplitsRefreshBusy1339=false;});
}
function renderShareSplits1339(container){
 const s=shareSplits1339,all=shareSplitsData1339();
 const official=all.filter(r=>r.status==='Official').length;
 const rows=shareSplitsFiltered1339(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
 const years=[...new Set(all.map(r=>r.effective_date.slice(0,4)))].sort().reverse();
 const yearOptions=['<option value="">All years</option>'].concat(years.map(y=>`<option value="${y}"${s.year===y?' selected':''}>${y}</option>`)).join('');
 const sortHead=(key,label)=>`<th aria-sort="${s.sort===key?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="shareSplitsSort1339('${key}')">${h(label)}${s.sort===key?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`;
 const heads=sortHead('symbol','Symbol')+'<th>Company</th><th>Ratio</th>'+sortHead('date','Effective Date')+'<th class="num">Close Before Split</th><th class="num">Pre-Split High</th><th class="num">Post-Split High</th><th class="num">Face Value</th><th class="num">Last Close</th><th class="num">Price if No Split</th>';
 const d=s.detail?all.find(r=>r.symbol===s.detail.symbol&&r.effective_date===s.detail.date):null;
 const detailHtml=!d?'':`<section class="card"><div class="card-header"><h3>Split detail: ${h(d.symbol)} — ${h(d.company)}</h3><button class="btn btn-secondary" onclick="shareSplitsDetailClose1339()">Close</button></div><div class="table-wrap" tabindex="0" role="region" aria-label="Split detail"><table class="data-table"><tbody><tr><th>Ratio</th><td>${h(d.ratio_label)}</td></tr><tr><th>Face Value</th><td>${shareSplitsFaceCell1339(d)}</td></tr><tr><th>Effective Date</th><td>${h(fmtDate(d.effective_date))}${shareSplitsUpcomingBadge1339(d)}</td></tr><tr><th>Close Before Split</th><td>${d.close_before==null?'N/A':`${fmtNum(d.close_before)} (${h(fmtDate(d.close_before_date))})`}</td></tr><tr><th>Pre-Split High</th><td>${d.pre_split_high==null?'N/A':`${fmtNum(d.pre_split_high)} (${h(fmtDate(d.pre_split_high_date))})`}</td></tr><tr><th>Post-Split High</th><td>${d.post_split_high==null?'N/A':`${fmtNum(d.post_split_high)} (${h(fmtDate(d.post_split_high_date))})`}</td></tr><tr><th>Last Close</th><td>${shareSplitsLastCloseCell1339(d)}</td></tr><tr><th>Price if No Split</th><td>${shareSplitsNoSplitCell1339(d)}</td></tr><tr><th>Source</th><td>${h(d.source)}</td></tr><tr><th>Verification Status</th><td>${h(d.status)}</td></tr><tr><th>Note</th><td>${h(d.note||'')}</td></tr></tbody></table></div></section>`;
 const body=rows.slice((page-1)*50,page*50).map(r=>`<tr><td><button class="text-button" onclick="shareSplitsDetail1339('${h(r.symbol)}','${h(r.effective_date)}')"><b>${h(r.symbol)}</b></button></td><td><button class="text-button" onclick="shareSplitsDetail1339('${h(r.symbol)}','${h(r.effective_date)}')">${h(r.company)}</button></td><td>${h(r.ratio_label)}</td><td>${h(fmtDate(r.effective_date))}${shareSplitsUpcomingBadge1339(r)}</td><td class="num">${shareSplitsHighCell1339(r.close_before,r.close_before_date)}</td><td class="num">${shareSplitsHighCell1339(r.pre_split_high,r.pre_split_high_date)}</td><td class="num">${shareSplitsHighCell1339(r.post_split_high,r.post_split_high_date)}</td><td class="num">${shareSplitsFaceCell1339(r)}</td><td class="num" data-split-close="${h(r.symbol)}">${shareSplitsLastCloseCell1339(r)}</td><td class="num" data-split-nosplit="${h(r.symbol)}|${h(r.effective_date)}">${shareSplitsNoSplitCell1339(r)}</td></tr>`).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>Split Shares</h3><span>${fmtInt(all.length)} splits · ${fmtInt(official)} Official</span></div><p class="muted">Close Before Split, Pre/Post High from dashboard price data (last session before, first session on/after effective date), refreshed live. 2014 splits pre-date data (Jan 2016): N/A.</p><div class="si-search1336"><label>Search symbol or company <input id="share-split-search1339" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="shareSplitsSearch1339(this)"></label><label>Year <select aria-label="Filter by year" onchange="shareSplitsSet1339('year',this.value)">${yearOptions}</select></label></div>${detailHtml}<div class="table-wrap splits-compact1339" tabindex="0" role="region" aria-label="Split shares"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="10">No splits match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'split','splits')}</span>`:`<button class="btn btn-secondary" onclick="shareSplitsSet1339('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'split','splits')}</span><button class="btn btn-secondary" onclick="shareSplitsSet1339('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div></section>`;enhanceWorkspace();shareSplitsRefreshCloses1339();shareSplitsLive1339();
}
