/* KSE 100 Index Point Contribution (Market Explorer tab): for a chosen
   trading day, every KSE-100 constituent's signed point contribution to
   the index, its index weightage, close and day change — plus Top 10
   Gainers / Top 10 Draggers by points, a sector-wise contribution
   table, and a summary header that reconciles the contributions
   against the actual index change. Live backend endpoint
   /api/v139/market/kse100-contribution?date=YYYY-MM-DD — no baked
   prices, so the tab stays current as new sessions are imported.
   Free-float shares and compositions live in
   psx_app/reference/kse100_contribution.json. */
const kse100contrib1380={date:'',search:'',sort:'contribution',direction:'desc',page:1,report:null};
function kse100Norm1380(v){return String(v||'').toLowerCase().replace(/\s+/g,'');}
function kse100Set1380(key,value){kse100contrib1380[key]=value;if(key!=='page')kse100contrib1380.page=1;return renderKse100Contrib1380(document.getElementById('viewContainer'));}
function kse100Date1380(input){kse100contrib1380.date=input.value;kse100contrib1380.page=1;renderKse100Contrib1380(document.getElementById('viewContainer'));}
function kse100Latest1380(){kse100contrib1380.date='';kse100contrib1380.page=1;renderKse100Contrib1380(document.getElementById('viewContainer'));}
function kse100Search1380(input){kse100contrib1380.search=input.value;kse100contrib1380.page=1;renderKse100Contrib1380(document.getElementById('viewContainer'));const next=document.getElementById('kse100-search1380');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function kse100Sort1380(key){const s=kse100contrib1380;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=(key==='symbol'||key==='company'||key==='sector'||key==='type')?'asc':'desc';}s.page=1;return renderKse100Contrib1380(document.getElementById('viewContainer'));}
function kse100Signed1380(v){if(v==null)return 'Not available';const n=Number(v);return `<span class="${pnlClass(n)}">${n>0?'+':''}${fmtNum(n)}</span>`;}
function kse100Pct1380(v){return v==null?'Not available':`<span class="${pnlClass(v)}">${fmtPct(v,false)}</span>`;}
function kse100Filtered1380(){
 const s=kse100contrib1380,q=kse100Norm1380(s.search);
 let rows=(s.report?.rows||[]).filter(r=>!q||kse100Norm1380(r.symbol).includes(q)||kse100Norm1380(r.company).includes(q)||kse100Norm1380(r.sector).includes(q));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 const val=r=>key==='symbol'?r.symbol:key==='company'?r.company||'':key==='sector'?r.sector||'':key==='close'?r.close:key==='change_rs'?r.change_rs:key==='change_pct'?r.change_pct:key==='weight'?r.weight_pct:key==='contribution'?r.contribution:key==='type'?r.type||'':r.contribution;
 rows=[...rows].sort((a,b)=>{const x=val(a),y=val(b);if(x==null&&y==null)return a.symbol.localeCompare(b.symbol);if(x==null)return 1;if(y==null)return -1;const c=(typeof x==='number'?x-y:String(x).localeCompare(String(y)))*dir;return c||a.symbol.localeCompare(b.symbol);});
 return rows;
}
function kse100Heads1380(s){
 const sortHead=(key,label)=>`<th aria-sort="${s.sort===key?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="kse100Sort1380('${key}')">${h(label)}${s.sort===key?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`;
 return sortHead('symbol','Symbol')+sortHead('company','Company')+sortHead('sector','Sector')+sortHead('close','Close (Rs)')+sortHead('change_rs','Change (Rs)')+sortHead('change_pct','Change (%)')+sortHead('weight','Weightage (%)')+sortHead('contribution','Contribution (points)')+sortHead('type','Type');
}
function kse100Row1380(r){
 const type=r.type==='Gainer'?'<span class="pos">Gainer</span>':r.type==='Dragger'?'<span class="neg">Dragger</span>':r.type==='Flat'?'<span class="muted">Flat</span>':'Not available';
 return `<tr><td><b>${h(r.symbol)}</b></td><td>${h(r.company||'Company name unavailable')}</td><td>${h(r.sector||'Not available')}</td><td class="num">${r.close==null?'Not available':fmtNum(r.close)}</td><td class="num">${kse100Signed1380(r.change_rs)}</td><td class="num">${kse100Pct1380(r.change_pct)}</td><td class="num">${r.weight_pct==null?'Not available':fmtNum(r.weight_pct)}</td><td class="num"><b>${kse100Signed1380(r.contribution)}</b></td><td>${type}</td></tr>`;
}
function kse100TopList1380(title,rows,tone){
 const body=rows.map(r=>`<tr><td><b>${h(r.symbol)}</b><br><small class="muted">${h(r.company||'')}</small></td><td class="num"><b class="${tone}">${r.contribution>0?'+':''}${fmtNum(r.contribution)}</b></td><td class="num">${kse100Pct1380(r.change_pct)}</td></tr>`).join('');
 return `<section class="card"><h4>${h(title)}</h4><div class="table-wrap" tabindex="0" role="region" aria-label="${h(title)}"><table class="data-table"><thead><tr><th>Symbol</th><th class="num">Contribution (points)</th><th class="num">Change (%)</th></tr></thead><tbody>${body||'<tr><td colspan="3">None on this day.</td></tr>'}</tbody></table></div></section>`;
}
async function renderKse100Contrib1380(container,ticket){
 ticket=ticket||beginViewRender(container);
 const s=kse100contrib1380;
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='kse100contrib';
 let html=marketTabs1321('kse100contrib');
 try{
  const url='/api/v139/market/kse100-contribution'+(s.date?`?date=${encodeURIComponent(s.date)}`:'');
  s.report=await panelGet1322(url);
  if(!current())return;
  const r=s.report;
  if(!r||r.status!=='OK'){
   const reason=r&&r.reason?r.reason:'No imported index prices are available.';
   const supported=r&&r.supported_from?` Contributions are available from ${h(fmtDate(r.supported_from))}.`:'';
   html+=`<section class="card"><div class="card-header"><h3>KSE 100 Index Point Contribution</h3><span>From 1 Apr 2026</span></div><p class="muted">For a chosen trading day, every KSE-100 company's signed point contribution to the index, its index weightage, close and day change — plus the Top 10 Gainers and Top 10 Draggers by points, a sector-wise contribution table, and a summary header that reconciles the contributions against the actual index change.</p><div class="si-search1336"><label>Trading date <input type="date" min="2026-04-01" value="${h(s.date||'')}" onchange="kse100Date1380(this)"></label><button class="btn btn-secondary" onclick="kse100Latest1380()">Latest trading day</button></div><p>${h(reason)}${supported}</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  const t=r.totals,idx=r.index,c=r.counts;
  const snapNote=r.requested&&r.requested!==r.as_of?(r.requested>r.last?`Showing ${h(fmtDate(r.as_of))}, the latest stored trading day.`:`${h(fmtDate(r.requested))} was not a trading day — showing the nearest earlier session, ${h(fmtDate(r.as_of))}.`):`Latest trading day: ${h(fmtDate(r.as_of))}.`;
  const rows=kse100Filtered1380(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
  const pageRows=rows.slice((page-1)*50,page*50);
  const body=pageRows.map(kse100Row1380).join('');
  const sectorBody=(r.sectors||[]).map(x=>`<tr><td><b>${h(x.sector)}</b></td><td class="num">${fmtInt(x.symbols)}</td><td class="num"><b>${kse100Signed1380(x.points)}</b></td><td class="num">${fmtInt(x.gainers)}</td><td class="num">${fmtInt(x.draggers)}</td><td class="num">${fmtInt(x.flat)}</td></tr>`).join('');
  html+=`<section class="card"><div class="card-header"><h3>KSE 100 Index Point Contribution</h3><span>${h(fmtDate(r.as_of))} · ${fmtInt(c.total)} ${plural1339(c.total,'constituent')} · composition effective ${h(fmtDate(r.composition.effective_from))}</span></div>
<p class="muted">Each company's contribution is the change in its free-float market capitalisation divided by the index divisor — positive when it pushed the index up, negative when it dragged it down. Weightage is the company's share of the index's total free-float market capitalisation at the previous close, which is the weight that determined that day's contribution. Free-float shares are the PSX data portal's values as of 4 Dec 2026, adjusted across split dates; the composition is the one effective on the chosen date (${h(r.composition.source)}). On a company's cash-dividend ex-date the previous close is used unadjusted, because the KSE-100 is a price index and does not adjust for cash dividends (the imported previous close is dividend-adjusted); dividend ex-dates are loaded to 4 Dec 2026. Sectors use the dashboard's existing company reference. ${snapNote} Contributions are available from 1 Apr 2026.</p>
<div class="si-search1336"><label>Trading date <input type="date" min="2026-04-01" max="${h(r.last)}" value="${h(s.date||r.as_of)}" onchange="kse100Date1380(this)"></label><button class="btn btn-secondary" onclick="kse100Latest1380()">Latest trading day</button><label>Search symbol, company or sector <input id="kse100-search1380" type="search" aria-label="Search symbol, company or sector" value="${h(s.search)}" oninput="kse100Search1380(this)"></label></div>
<div class="grid-4"><div class="kpi-box"><div class="kpi-label">KSE-100 close</div><div class="kpi-value">${fmtNum(idx.close)}</div><div class="kpi-sub">${h(fmtDate(r.index.prev_date))} close ${fmtNum(idx.prev_close)}</div></div><div class="kpi-box"><div class="kpi-label">Index change</div><div class="kpi-value ${pnlClass(idx.change)}">${idx.change>0?'+':''}${fmtNum(idx.change)}</div><div class="kpi-sub">${kse100Pct1380(idx.change_pct)}</div></div><div class="kpi-box"><div class="kpi-label">Total positive contribution</div><div class="kpi-value pos">+${fmtNum(t.positive)}</div><div class="kpi-sub">${fmtInt(c.gainers)} ${plural1339(c.gainers,'gainer')}</div></div><div class="kpi-box"><div class="kpi-label">Total negative contribution</div><div class="kpi-value neg">${fmtNum(t.negative)}</div><div class="kpi-sub">${fmtInt(c.draggers)} ${plural1339(c.draggers,'dragger')}</div></div><div class="kpi-box"><div class="kpi-label">Net contribution</div><div class="kpi-value ${pnlClass(t.net)}">${t.net>0?'+':''}${fmtNum(t.net)}</div><div class="kpi-sub">Must equal the index change</div></div><div class="kpi-box"><div class="kpi-label">Reconciliation residual</div><div class="kpi-value">${fmtNum(t.residual)}</div><div class="kpi-sub">Net − index change (${fmtNum(t.net)} − ${fmtNum(t.actual)})</div></div></div>
${c.missing?`<p class="muted">${fmtInt(c.missing)} ${plural1339(c.missing,'constituent')} had no usable price on this date (${(r.missing||[]).map(h).join(', ')}) and are excluded from the totals.</p>`:''}
${(r.ex_dividend||[]).length?`<p class="muted">Went ex-dividend today (previous close used unadjusted): ${(r.ex_dividend||[]).map(x=>`${h(x.symbol)} (Rs ${fmtNum(x.dps)})`).join(', ')}.</p>`:''}
<div class="grid-2">${kse100TopList1380('Top 10 Gainers by points contributed',r.top_gainers||[],'pos')}${kse100TopList1380('Top 10 Draggers by points contributed',r.top_draggers||[],'neg')}</div>
<h4>All constituents — ${h(fmtDate(r.as_of))}</h4><div class="table-wrap" tabindex="0" role="region" aria-label="KSE-100 point contributions"><table class="data-table"><thead><tr>${kse100Heads1380(s)}</tr></thead><tbody>${body||'<tr><td colspan="9">No constituents match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'constituent')}</span>`:`<button class="btn btn-secondary" onclick="kse100Set1380('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'constituent')}</span><button class="btn btn-secondary" onclick="kse100Set1380('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div>
<h4>Sector-wise contribution — ${h(fmtDate(r.as_of))}</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Sector-wise point contributions"><table class="data-table"><thead><tr><th>Sector</th><th class="num">Symbols</th><th class="num">Points contributed</th><th class="num">Gainers</th><th class="num">Draggers</th><th class="num">Flat</th></tr></thead><tbody>${sectorBody||'<tr><td colspan="6">No sector data for this date.</td></tr>'}</tbody></table></div>
</section>`;
  if(current()){container.innerHTML=html;enhanceWorkspace();}
 }catch(e){if(current())container.innerHTML=html+`<section class="card"><h3>KSE 100 Index Point Contribution unavailable</h3><p>${h(e.message)}</p><button class="btn btn-secondary" onclick="renderKse100Contrib1380(document.getElementById('viewContainer'))">Retry</button></section>`;}
}
