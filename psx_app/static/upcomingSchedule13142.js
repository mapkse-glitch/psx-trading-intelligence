/* Upcoming Schedule (v1.3.142, Muhammad 17 Dec 2026): one card per
   upcoming cash dividend, bonus issue and rights issue, like the
   sample card he sent. Only upcoming events — an event drops off
   automatically once all its dates pass. Reads the existing
   Financials and Rights & Bonus datasets; no separate data file. */
const upcomingSchedule13142={type:'ALL',held:null,heldLoading:false};
/* Held-symbol flag (v1.3.143, Muhammad 17 Dec 2026): holdings are
   fetched LIVE from /api/broker-statements at render time (latest
   statement date, CDC holdings) — never baked or hardcoded. If the
   fetch fails, cards render normally without flags. */
function upcomingHeld13143(data){
 const held={};
 ['91404','91269'].forEach(account=>{
  const dates=data&&data[account]&&data[account].dates;
  const latest=Array.isArray(dates)&&dates.length?dates[dates.length-1]:null;
  ((latest&&latest.holdings)||[]).forEach(hd=>{
   if(hd&&hd.s&&hd.q>0)(held[hd.s]=held[hd.s]||[]).push({account,q:hd.q});
  });
 });
 return held;
}
function upcomingHeldBadges13143(e,held){
 const list=(held&&held[e.symbol])||[];
 return list.map(x=>`<span class="badge up-held-badge13143">Held in ${h(x.account)} — ${fmtInt(x.q)} shares</span>`).join('');
}
function upcomingSet13142(value){upcomingSchedule13142.type=value;renderUpcomingSchedule13142(document.getElementById('viewContainer'));}
function upcomingDates13142(r){
 const dates=[];
 const push=v=>{const m=String(v||'').match(/\d{4}-\d{2}-\d{2}/g);if(m)m.forEach(d=>dates.push(d));};
 [r.ex_date,r.entitlement_date,r.book_closure,r.rights_trading_start,r.rights_trading_end,r.last_payment_date,r.allotment_date].forEach(push);
 return dates.sort();
}
function upcomingEvents13142(today){
 const events=[];
 (typeof DIVIDENDS_1339!=='undefined'&&Array.isArray(DIVIDENDS_1339)?DIVIDENDS_1339:[]).forEach(r=>{
  if(r.ex_date&&String(r.ex_date)>=today)events.push({kind:'Cash Dividend',symbol:r.symbol,company:r.company,
   headline:`${r.symbol} — ${r.type||''} Cash Dividend ${r.cash_pct==null?'':fmtNum(r.cash_pct)+'%'}`.trim(),
   boxes:[['DPS',r.dps==null?'Not available':'Rs '+fmtNum(r.dps)],['Cash',r.cash_pct==null?'Not available':fmtNum(r.cash_pct)+'%'],['Ex-Date',fmtDate(r.ex_date)],['Announced',r.announcement_date?fmtDate(r.announcement_date):'Not available']],
   dates:[['Announced',r.announcement_date],['Ex-Date',r.ex_date]],
   note:r.note||'',sort:r.ex_date,raw:r});
 });
 rightsBonusData13141().forEach(r=>{
  const dates=upcomingDates13142(r);
  if(!dates.length||dates[dates.length-1]<today)return;
  const next=dates.find(d=>d>=today)||dates[dates.length-1];
  if(r.type==='Rights'){
   events.push({kind:'Rights',symbol:r.symbol,company:r.company,
    headline:`${r.symbol} — ${r.ratio_pct||''} Rights Issue`.trim(),
    boxes:[['Rights Issue',r.ratio_pct||'Not available'],['Issue Price',r.issue_price_rs==null?'Not available':'Rs '+fmtNum(r.issue_price_rs)],['Total Amount',r.total_amount||'Not available'],['Entitlement',r.ratio_text||'Not available'],['Entitlement Date',r.entitlement_date?fmtDate(r.entitlement_date):'Not available']],
    dates:[['Entitlement Date',r.entitlement_date],['Book Closure',r.book_closure],['Rights Trading Starts',r.rights_trading_start],['Rights Trading Ends',r.rights_trading_end],['Last Payment Date',r.last_payment_date],['Allotment',r.allotment_date]],
    note:[r.purpose,r.project_cost?'Total project cost: '+r.project_cost:''].filter(Boolean).join(' · '),sort:next,raw:r});
  }else{
   events.push({kind:'Bonus',symbol:r.symbol,company:r.company,
    headline:`${r.symbol} — ${r.ratio_pct||''} Bonus Issue`.trim(),
    boxes:[['Bonus',r.ratio_pct||'Not available'],['Entitlement',r.ratio_text||'Not available'],['Entitlement / Ex-Date',r.entitlement_date?fmtDate(r.entitlement_date):'Not available'],['Announced',r.announced_date?fmtDate(r.announced_date):'Not available']],
    dates:[['Announced',r.announced_date],['Entitlement / Ex-Date',r.entitlement_date],['Book Closure',r.book_closure]],
    note:r.purpose||'',sort:next,raw:r});
  }
 });
 return events.sort((a,b)=>String(a.sort).localeCompare(String(b.sort))||String(a.symbol).localeCompare(String(b.symbol)));
}
function upcomingCard13142(e,today,held){
 const badgeCls=e.kind==='Rights'?'badge-amber':e.kind==='Bonus'?'badge-green':'badge-green';
 const dateRows=e.dates.map(([label,v])=>{
  const shown=!v?'Not available':(/^\d{4}-\d{2}-\d{2}$/.test(String(v))?fmtDate(v):String(v).replace(/\d{4}-\d{2}-\d{2}/g,d=>fmtDate(d)));
  const past=v&&/^\d{4}-\d{2}-\d{2}$/.test(String(v))&&String(v)<today;
  return `<div class="up-date13142${past?' up-past13142':''}"><span>${h(label)}</span><b>${h(shown)}</b></div>`;
 }).join('');
 const heldBadges=upcomingHeldBadges13143(e,held);
 return `<article class="up-card13142${heldBadges?' up-held13143':''}">
  <div class="up-head13142"><div><h4>${h(e.headline)}</h4><small>${h(e.company||'')}</small>${heldBadges?`<div class="up-held-row13143">${heldBadges}</div>`:''}</div><span class="badge ${badgeCls}">${h(e.kind)}</span></div>
  <div class="up-boxes13142">${e.boxes.map(([label,v])=>`<div class="up-box13142"><small>${h(label)}</small><b>${h(v)}</b></div>`).join('')}</div>
  <div class="up-dates13142"><h5>Important Dates</h5>${dateRows}</div>
  ${e.note?`<p class="up-note13142">${h(e.note)}</p>`:''}
 </article>`;
}
function renderUpcomingSchedule13142(container){
 const s=upcomingSchedule13142,today=dividendsToday1339();
 const all=upcomingEvents13142(today);
 const rows=all.filter(e=>s.type==='ALL'||e.kind===s.type);
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>Upcoming Schedule</h3><span>${fmtInt(all.length)} upcoming ${plural1339(all.length,'event')} · cash dividends, bonus &amp; rights</span></div>
<div class="si-search1336 records-filters1379"><label>Type <select aria-label="Filter by type" onchange="upcomingSet13142(this.value)">${['ALL','Cash Dividend','Bonus','Rights'].map(t=>`<option value="${t}" ${s.type===t?'selected':''}>${t==='ALL'?'All':t}</option>`).join('')}</select></label></div>
${rows.length?`<div class="up-grid13142">${rows.map(e=>upcomingCard13142(e,today,s.held)).join('')}</div>`:'<p class="muted">No upcoming events.</p>'}
<p class="panels-note1321">Only upcoming cash dividends, bonus issues and rights issues, soonest first; an event leaves this tab automatically once all its dates pass. From the Financials and Rights &amp; Bonus Issues datasets (PSX Announcement Sheets and company filings). Missing details show Not available.</p></section>`;
 enhanceWorkspace();
 if(!s.held&&!s.heldLoading&&typeof panelGet1322==='function'){
  s.heldLoading=true;
  panelGet1322('/api/broker-statements').then(data=>{
   s.held=upcomingHeld13143(data);s.heldLoading=false;
   if(container.isConnected&&container.querySelector('.up-grid13142'))renderUpcomingSchedule13142(container);
  }).catch(()=>{s.held={};s.heldLoading=false;});
 }
}
