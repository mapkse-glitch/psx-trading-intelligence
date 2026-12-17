/* Trade Plan: next-day entry / profit-book / short / cover levels
   (v1.3.108). Muhammad asked on 13 Dec 2026 for one table combining
   all the new ideas. Levels are classic daily pivots; direction is
   a transparent score over buildup, basis z, relative strength,
   volume climax and breadth regime. Data via
   /api/v139/market/trade-plan. */
const tradePlan13108={report:null,search:'',filter:'ALL',sector:'',held:null,heldLoading:false};
/* Held-symbol badge (v1.3.144, Muhammad 17 Dec 2026): holdings are
   fetched LIVE from /api/broker-statements at render time (latest
   statement date per account, CDC holdings) — never baked or
   hardcoded — so hedged inventory is visibly distinct from fresh
   trade ideas. If the fetch fails, the table renders normally
   without badges. Works in default, sector, Search and Action
   views because badges are applied in tradePlanRenderTable13108. */
function tpHeld13144(data){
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
function tpHeldBadges13144(row,held){
 const list=(held&&held[row.symbol])||[];
 return list.map(x=>`<span class="badge tp-held-badge13144">Held in ${h(x.account)} — ${fmtInt(x.q)} shares</span>`).join('');
}
function tpLoadHeld13144(){
 if(tradePlan13108.held||tradePlan13108.heldLoading||typeof panelGet1322!=='function')return;
 tradePlan13108.heldLoading=true;
 panelGet1322('/api/broker-statements').then(data=>{
  tradePlan13108.held=tpHeld13144(data);tradePlan13108.heldLoading=false;
  tradePlanRenderTable13108();
 }).catch(()=>{tradePlan13108.held={};tradePlan13108.heldLoading=false;});
}
function tradePlanSearch13108(input){tradePlan13108.search=input.value.trim().toUpperCase();tradePlanRenderTable13108();}
function tradePlanFilter13108(select){tradePlan13108.filter=select.value;tradePlanRenderTable13108();}
async function tradePlanSector13108(select){
 tradePlan13108.sector=select.value;
 const host=document.getElementById('tpTable13108');
 if(host)host.innerHTML='<p class="muted">Loading…</p>';
 try{
  tradePlan13108.report=await panelGet1322('/api/v139/market/trade-plan'+(tradePlan13108.sector?'?sector='+encodeURIComponent(tradePlan13108.sector):''));
  const r=tradePlan13108.report;
  const counts={};(r.rows||[]).forEach(row=>{counts[row.action]=(counts[row.action]||0)+1;});
  const actionSel=document.getElementById('tpAction13108');
  if(actionSel){actionSel.innerHTML=`<option value="ALL">All (${fmtInt(r.rows.length)})</option>`+['BUY','SHORT SELL','BUY ON DIP','SELL ON RISE','HOLD'].map(a=>`<option value="${a}">${a} (${fmtInt(counts[a]||0)})</option>`).join('');actionSel.value=tradePlan13108.filter;}
  const meta=document.getElementById('tpMeta13108');
  if(meta)meta.textContent=`${fmtDate(r.as_of)} · ${fmtInt(r.rows.length)} symbols${tradePlan13108.sector?' · '+tradePlan13108.sector:''} · breadth thrust ${r.thrust_10==null?'Not available':fmtInt(r.thrust_10)}`;
  tradePlanRenderTable13108();
 }catch(error){if(host)host.innerHTML=`<p>${h(error.message||'Could not load the trade plan.')}</p>`;}
}
function tpActionBadge13108(action){
 const cls=action==='BUY'?'badge-green':action==='SHORT SELL'?'badge-red':action==='BUY ON DIP'?'badge-green':action==='SELL ON RISE'?'badge-red':'badge-amber';
 return `<span class="badge ${cls}">${h(action)}</span>`;
}
function tradePlanRenderTable13108(){
 const host=document.getElementById('tpTable13108');
 if(!host)return;
 const r=tradePlan13108.report;
 let rows=(r&&r.rows)||[];
 if(tradePlan13108.filter!=='ALL')rows=rows.filter(row=>row.action===tradePlan13108.filter);
 const q=tradePlan13108.search;
 if(q)rows=rows.filter(row=>row.symbol.includes(q));
 tpLoadHeld13144();
 host.innerHTML=rows.length?`<div class="table-wrap"><table class="pos-table13106">
<thead><tr><th>Symbol</th><th class="num">Close</th><th>Action</th><th class="num">Score</th><th>Expected move</th><th class="num">Buy entry (S1)</th><th class="num">Profit book (R1)</th><th class="num">Profit book 2 (R2)</th><th class="num">Stop loss (S2)</th><th class="num">Short sell (R1)</th><th class="num">Short cover (S1)</th><th class="num">Short stop (R2)</th><th>Why</th></tr></thead>
<tbody>${rows.map(row=>{const heldBadges=tpHeldBadges13144(row,tradePlan13108.held);return `<tr${heldBadges?' class="tp-held-row13144"':''}>
<td><b>${h(row.symbol)}</b>${heldBadges?`<div class="tp-held-badges13144">${heldBadges}</div>`:''}${row.contract?`<br><small class="muted">${h(row.contract)}</small>`:''}</td>
<td class="num">${fmtNum(row.close)}</td>
<td>${tpActionBadge13108(row.action)}</td>
<td class="num ${pnlClass(row.score)}">${row.score>0?'+':''}${fmtInt(row.score)}</td>
<td class="${row.expected_move.includes('Up')||row.expected_move.includes('up')?'pos':row.expected_move.includes('Down')||row.expected_move.includes('down')?'neg':''}">${h(row.expected_move)}</td>
<td class="num pos">${fmtNum(row.buy_entry)}</td>
<td class="num pos">${fmtNum(row.profit_book)}</td>
<td class="num pos">${fmtNum(row.profit_book_2)}</td>
<td class="num neg">${fmtNum(row.stop_loss)}</td>
<td class="num neg">${fmtNum(row.short_sell)}</td>
<td class="num pos">${fmtNum(row.short_cover)}</td>
<td class="num neg">${fmtNum(row.short_stop)}</td>
<td><small>${h((row.reasons||[]).join(' · ')||'No signal')}</small></td></tr>`;}).join('')}</tbody></table></div>`
 :'<p class="muted">No symbol matches.</p>';
}
async function renderTradePlan13108(container,ticket){
 ticket=ticket||beginViewRender(container);
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='tradePlan';
 let html=marketTabs1321('tradePlan');
 try{
  tradePlan13108.report=await panelGet1322('/api/v139/market/trade-plan'+(tradePlan13108.sector?'?sector='+encodeURIComponent(tradePlan13108.sector):''));
  if(!current())return;
  const r=tradePlan13108.report;
  if(!r||r.status!=='OK'){
   html+=`<section class="card"><div class="card-header"><h3>Trade Plan</h3></div><p>No imported market data is available.</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  const counts={};
  (r.rows||[]).forEach(row=>{counts[row.action]=(counts[row.action]||0)+1;});
  html+=`<section class="card"><div class="card-header"><h3>Trade Plan — Next Day Levels</h3><span id="tpMeta13108">${h(fmtDate(r.as_of))} · ${fmtInt(r.rows.length)} symbols${tradePlan13108.sector?' · '+h(tradePlan13108.sector):''} · breadth thrust ${r.thrust_10==null?'Not available':fmtInt(r.thrust_10)}</span></div>
<div class="pos-filters13106 tp-filters13140"><label>Search <input type="search" value="${h(tradePlan13108.search)}" placeholder="Symbol" oninput="tradePlanSearch13108(this)"></label>
<label>Sector <select onchange="tradePlanSector13108(this)">
<option value="" ${!tradePlan13108.sector?'selected':''}>All Sectors</option>
${(r.sectors||[]).map(sec=>`<option value="${h(sec)}" ${tradePlan13108.sector===sec?'selected':''}>${h(sec)}</option>`).join('')}
</select></label>
<label>Action <select id="tpAction13108" onchange="tradePlanFilter13108(this)">
<option value="ALL" ${tradePlan13108.filter==='ALL'?'selected':''}>All (${fmtInt(r.rows.length)})</option>
${['BUY','SHORT SELL','BUY ON DIP','SELL ON RISE','HOLD'].map(a=>`<option value="${a}" ${tradePlan13108.filter===a?'selected':''}>${a} (${fmtInt(counts[a]||0)})</option>`).join('')}
</select></label></div>
<div id="tpTable13108"></div>
<p class="panels-note1321">How to read: Action and Expected move come from one score combining buildup, basis z-score, 1-month relative strength, volume climax and the breadth regime — the Why column shows every point. Buy entry is the S1 pivot (buy the dip to support), Profit book is R1 with R2 as the stretch target, Stop loss is S2. Short sell is R1 (sell the rise to resistance), Short cover is S1, Short stop is R2. Levels are classic daily pivots from the latest session. A green Held badge marks a symbol held in 91404/91269 (live holdings), so hedged inventory is distinct from a fresh trade idea. This is a plan from the dashboard's own data, not a guarantee of tomorrow's move — confirm with the open before trading.</p>
</section>`;
  if(current()){container.innerHTML=html;enhanceWorkspace();tradePlanRenderTable13108();}
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Trade Plan</h3></div><p>${h(error.message||'Could not load the trade plan.')}</p></section>`;enhanceWorkspace();}
 }
}
