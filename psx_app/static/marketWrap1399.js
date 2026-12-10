/* Market Wrap: KSE-100 Daily Performance Update (v1.3.99).
   Muhammad's reference: the PSX Market Wrap graphic — index
   Open/High/Low/Close, change in points and percent, index
   constituent volume, FYTD/CYTD, and the top 5 pullers & draggers
   by points contribution. All figures from the dashboard's own
   imported data via /api/v139/market/market-wrap. */
const marketWrap1399={date:'',report:null};
function marketWrapDate1399(input){marketWrap1399.date=input.value;renderMarketWrap1399(document.getElementById('viewContainer'));}
function marketWrapLatest1399(){marketWrap1399.date='';renderMarketWrap1399(document.getElementById('viewContainer'));}
function wrapSigned1399(v,decimals=2){
 if(v==null||!Number.isFinite(Number(v)))return 'Not available';
 const n=Number(v);
 return (n>0?'+':n<0?'\u2212':'')+fmtNum(Math.abs(n),decimals);
}
function wrapPct1399(v){
 if(v==null||!Number.isFinite(Number(v)))return 'Not available';
 return wrapSigned1399(v)+'%';
}
function wrapKpi1399(label,value,tone='',sub=''){
 return `<div class="kpi-box wrap-kpi1399"><div class="kpi-label">${h(label)}</div><div class="kpi-value ${tone}">${value}</div>${sub?`<div class="kpi-sub">${sub}</div>`:''}</div>`;
}
function wrapMovers1399(title,rows,tone){
 const list=Array.isArray(rows)?rows:[];
 const max=Math.max(0,...list.map(r=>Math.abs(Number(r.contribution)||0)));
 const body=list.map(r=>{
  const pts=Number(r.contribution)||0;
  const width=max?Math.max(2,Math.abs(pts)/max*100):0;
  return `<div class="wrap-mover1399"><span class="wrap-mover-sym1399" title="${h(r.company||r.symbol)}">${h(r.symbol)}</span><span class="wrap-bar1399"><span class="wrap-bar-fill1399 ${tone}" style="width:${width.toFixed(1)}%"></span></span><span class="wrap-mover-pts1399 ${tone}">${wrapSigned1399(pts)}</span><span class="wrap-mover-pct1399">${wrapPct1399(r.change_pct)}</span></div>`;
 }).join('');
 return `<section class="card wrap-movers1399"><div class="card-header"><h3 class="${tone}">${h(title)}</h3><span>Points contribution</span></div>${body||'<p class="muted">No data for this date.</p>'}</section>`;
}
async function renderMarketWrap1399(container,ticket){
 ticket=ticket||beginViewRender(container);
 const s=marketWrap1399;
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='marketWrap';
 let html=marketTabs1321('marketWrap');
 try{
  const url='/api/v139/market/market-wrap'+(s.date?`?date=${encodeURIComponent(s.date)}`:'');
  s.report=await panelGet1322(url);
  if(!current())return;
  const r=s.report;
  const filters=`<div class="kse100-filters1381"><label>Trading date <input type="date" min="2026-04-01" max="${h(r?.last||'')}" value="${h(s.date||r?.as_of||'')}" onchange="marketWrapDate1399(this)"></label><button class="btn btn-secondary" onclick="marketWrapLatest1399()">Latest trading day</button></div>`;
  if(!r||r.status!=='OK'){
   const reason=r&&r.reason?r.reason:'No imported index prices are available.';
   html+=`<section class="card"><div class="card-header"><h3>Market Wrap: KSE-100 Daily Performance Update</h3></div>${filters}<p>${h(reason)}</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  const idx=r.index||{},c=r.counts||{};
  const snapNote=r.requested&&r.requested!==r.as_of?(r.requested>r.last?`Showing ${h(fmtDate(r.as_of))}, the latest stored trading day.`:`${h(fmtDate(r.requested))} was not a trading day — showing the nearest earlier session, ${h(fmtDate(r.as_of))}.`):'';
  html+=`<section class="card wrap-head1399"><div class="card-header"><h3>Market Wrap: KSE-100 Daily Performance Update</h3><span>${h(fmtDate(r.as_of))}</span></div>
${snapNote?`<p class="muted">${snapNote}</p>`:''}
${filters}
<div class="wrap-row1399 wrap-row5-1399">
${wrapKpi1399('Open',idx.open==null?'Not available':fmtNum(idx.open))}
${wrapKpi1399('High',idx.high==null?'Not available':fmtNum(idx.high),'pos')}
${wrapKpi1399('Low',idx.low==null?'Not available':fmtNum(idx.low),'neg')}
${wrapKpi1399('Close',idx.close==null?'Not available':fmtNum(idx.close),'',idx.prev_date?`Previous close ${fmtNum(idx.prev_close)} · ${h(fmtDate(idx.prev_date))}`:'')}
${wrapKpi1399('Change in Points',wrapSigned1399(idx.change),pnlClass(idx.change))}
</div>
<div class="wrap-row1399 wrap-row4-1399">
${wrapKpi1399('% Change',wrapPct1399(idx.change_pct),pnlClass(idx.change_pct))}
${wrapKpi1399('Index Constituent Volume (Mn)',r.constituent_volume_mn==null?'Not available':fmtNum(r.constituent_volume_mn))}
${wrapKpi1399('FYTD',wrapPct1399(r.fytd_pct),pnlClass(r.fytd_pct),r.fytd_base?`Since ${h(fmtDate(r.fytd_base.trade_date))} close ${fmtNum(r.fytd_base.close)}`:'')}
${wrapKpi1399('CYTD',wrapPct1399(r.cytd_pct),pnlClass(r.cytd_pct),r.cytd_base?`Since ${h(fmtDate(r.cytd_base.trade_date))} close ${fmtNum(r.cytd_base.close)}`:'')}
</div>
<p class="wrap-breadth1399"><span class="pos">${fmtInt(c.gainers||0)} gainers</span> · <span class="neg">${fmtInt(c.draggers||0)} draggers</span> · ${fmtInt(c.flat||0)} flat · of ${fmtInt(c.total||0)} KSE-100 constituents</p>
</section>
<h3 class="wrap-movers-title1399">Pullers &amp; Draggers: KSE-100 Index</h3>
<div class="grid-2">${wrapMovers1399('Pullers',r.pullers,'pos')}${wrapMovers1399('Draggers',r.draggers,'neg')}</div>`;
 }catch(error){
  if(!current())return;
  html+=`<section class="card"><div class="card-header"><h3>Market Wrap: KSE-100 Daily Performance Update</h3></div><p>Could not load the market wrap. ${h(error?.message||'')}</p></section>`;
 }
 if(current()){container.innerHTML=html;enhanceWorkspace();}
}
