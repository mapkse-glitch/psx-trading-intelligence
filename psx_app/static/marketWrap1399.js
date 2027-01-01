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
 if(v==null||!Number.isFinite(Number(v)))return 'N/A';
 const n=Number(v);
 return (n>0?'+':n<0?'\u2212':'')+fmtNum(Math.abs(n),decimals);
}
function wrapPct1399(v){
 if(v==null||!Number.isFinite(Number(v)))return 'N/A';
 return wrapSigned1399(v)+'%';
}
const WRAP_ICONS1399={
 open:'<path d="M4 20h16"/><path d="M7 20v-6"/><path d="M12 20V9"/><path d="M17 20v-9"/>',
 high:'<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
 low:'<path d="M3 7l6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
 close:'<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/><circle cx="12" cy="15.5" r="1.4"/>',
 points:'<path d="M4 8h13"/><path d="M13 4l4 4-4 4"/><path d="M20 16H7"/><path d="M11 12l-4 4 4 4"/>',
 pct:'<circle cx="7" cy="7" r="2.6"/><circle cx="17" cy="17" r="2.6"/><path d="M18.5 5.5L5.5 18.5"/>',
 volume:'<path d="M5 20v-7"/><path d="M10 20V5"/><path d="M15 20v-10"/><path d="M20 20V8"/>',
 advance:'<path d="M12 19V5"/><path d="M5 12l7-7 7 7"/>',
 decline:'<path d="M12 5v14"/><path d="M19 12l-7 7-7-7"/>',
 unchanged:'<path d="M5 9h14"/><path d="M5 15h14"/>',
 total:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18"/><path d="M8 3v4"/><path d="M16 3v4"/><path d="M7 14h.01"/><path d="M12 14h.01"/><path d="M17 14h.01"/><path d="M7 17.5h.01"/><path d="M12 17.5h.01"/>'
};
function wrapIcon1399(name,tone=''){
 return `<div class="wrap-icon1399 ${tone}" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${WRAP_ICONS1399[name]||''}</svg></div>`;
}
function wrapKpi1399(label,value,tone='',sub='',icon=''){
 return `<div class="kpi-box wrap-kpi1399"><div class="kpi-label">${h(label)}</div>${icon?wrapIcon1399(icon,tone):''}<div class="kpi-value ${tone}">${value}</div>${sub?`<div class="kpi-sub">${sub}</div>`:''}</div>`;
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
  const filters=`<div class="wrap-filters1399"><label>Trading date <input type="date" min="2026-04-01" max="${h(r?.last||'')}" value="${h(s.date||r?.as_of||'')}" onchange="marketWrapDate1399(this)"></label><button class="btn btn-secondary" onclick="marketWrapLatest1399()">Latest trading day</button></div>`;
  if(!r||r.status!=='OK'){
   const reason=r&&r.reason?r.reason:'No imported index prices are available.';
   html+=`<section class="card"><div class="card-header"><h3>Market Wrap: KSE-100 Daily Performance Update</h3></div>${filters}<p>${h(reason)}</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  const idx=r.index||{},c=r.counts||{},b=r.market_breadth||{};
  const snapNote=r.requested&&r.requested!==r.as_of?(r.requested>r.last?`Showing ${h(fmtDate(r.as_of))}, the latest stored trading day.`:`${h(fmtDate(r.requested))} was not a trading day — showing the nearest earlier session, ${h(fmtDate(r.as_of))}.`):'';
  html+=`<section class="card wrap-head1399"><div class="card-header"><h3>Market Wrap: KSE-100 Daily Performance Update</h3><span>${h(fmtDate(r.as_of))}</span></div>
${snapNote?`<p class="muted">${snapNote}</p>`:''}
${filters}
<div class="wrap-row1399 wrap-row4-1399 wrap-breadth-cards1399">
${wrapKpi1399('Advance',b.advancing==null?'N/A':fmtInt(b.advancing),'pos','','advance')}
${wrapKpi1399('Decline',b.declining==null?'N/A':fmtInt(b.declining),'neg','','decline')}
${wrapKpi1399('Unchanged',b.unchanged==null?'N/A':fmtInt(b.unchanged),'wrap-blue1399','','unchanged')}
${wrapKpi1399('Total Symbols Traded',b.total==null?'N/A':fmtInt(b.total),'wrap-white1399','','total')}
</div>
<div class="wrap-row1399 wrap-row5-1399">
${wrapKpi1399('Open',idx.open==null?'N/A':fmtNum(idx.open),'',idx.open!=null&&idx.prev_close!=null?`<span class="${pnlClass(idx.open-idx.prev_close)}">${wrapSigned1399(idx.open-idx.prev_close)} points</span>`:'','open')}
${wrapKpi1399('High',idx.high==null?'N/A':fmtNum(idx.high),'pos',idx.high!=null&&idx.prev_close!=null?`<span class="pos">${wrapSigned1399(idx.high-idx.prev_close)} points</span>`:'','high')}
${wrapKpi1399('Low',idx.low==null?'N/A':fmtNum(idx.low),'neg',idx.low!=null&&idx.prev_close!=null?`<span class="neg">${wrapSigned1399(idx.low-idx.prev_close)} points</span>`:'','low')}
${wrapKpi1399('Close',idx.close==null?'N/A':fmtNum(idx.close),'',idx.prev_date?`Previous close ${fmtNum(idx.prev_close)} · ${h(fmtDate(idx.prev_date))}`:'','close')}
${wrapKpi1399('Change in Points',wrapSigned1399(idx.change),pnlClass(idx.change),'','points')}
</div>
<div class="wrap-row1399 wrap-row4-1399">
${wrapKpi1399('% Change',wrapPct1399(idx.change_pct),pnlClass(idx.change_pct),'','pct')}
${wrapKpi1399('Index Constituent Volume (Mn)',r.constituent_volume_mn==null?'N/A':fmtNum(r.constituent_volume_mn),'',r.prev_constituent_volume_mn==null?'':`Previous day: ${fmtNum(r.prev_constituent_volume_mn)} Mn · <span class="${pnlClass(r.constituent_volume_change_pct)}">${wrapPct1399(r.constituent_volume_change_pct)}</span>`,'volume')}
${wrapKpi1399('FYTD',wrapPct1399(r.fytd_pct),pnlClass(r.fytd_pct),r.fytd_base?`<span class="${pnlClass(r.fytd_points)}">${wrapSigned1399(r.fytd_points)} points</span> · Since ${h(fmtDate(r.fytd_base.trade_date))} close ${fmtNum(r.fytd_base.close)}`:'','calendar')}
${wrapKpi1399('CYTD',wrapPct1399(r.cytd_pct),pnlClass(r.cytd_pct),r.cytd_base?`<span class="${pnlClass(r.cytd_points)}">${wrapSigned1399(r.cytd_points)} points</span> · Since ${h(fmtDate(r.cytd_base.trade_date))} close ${fmtNum(r.cytd_base.close)}`:'','calendar')}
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
