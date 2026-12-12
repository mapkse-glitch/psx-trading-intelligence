/* Basis & Positioning + Relative Strength (v1.3.106).
   Muhammad approved ideas 1, 2, 3, 9 and 5 on 12 Dec 2026:
   1 futures basis history with z-score, 2 implied financing rate vs
   a 12% reference, 3 futures volume-share momentum with a buildup
   label, 5 relative strength vs KSE-100 (idea 9 lives in Muse
   Forecast). All figures from the dashboard's own imported ready
   and futures data via /api/v139/market/positioning. */
const positioning13106={report:null,search:'',sort:'z'};
function positioningSearch13106(input){positioning13106.search=input.value.trim().toUpperCase();positioningRenderTable13106();}
function positioningSort13106(key){positioning13106.sort=key;positioningRenderTable13106();}
function posSigned13106(v,decimals=2){
 if(v==null||!Number.isFinite(Number(v)))return 'Not available';
 const n=Number(v);
 return (n>0?'+':n<0?'\u2212':'')+fmtNum(Math.abs(n),decimals);
}
function posSpark13106(values){
 if(!values||values.length<2)return '';
 const w=72,hgt=22,min=Math.min(...values),max=Math.max(...values),span=(max-min)||1;
 const pts=values.map((v,i)=>`${(i/(values.length-1)*w).toFixed(1)},${(hgt-2-((v-min)/span)*(hgt-4)).toFixed(1)}`).join(' ');
 const tone=values[values.length-1]>=0?'var(--pos-green)':'var(--neg-red)';
 return `<svg class="pos-spark13106" width="${w}" height="${hgt}" viewBox="0 0 ${w} ${hgt}" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${tone}" stroke-width="1.6"/></svg>`;
}
function posBuildupBadge13106(label){
 if(!label)return 'Not available';
 const cls=label==='Long buildup'?'badge-green':label==='Short buildup'?'badge-red':label==='Short covering'?'badge-green':label==='Long unwinding'?'badge-red':'badge-amber';
 return `<span class="badge ${cls}">${h(label)}</span>`;
}
function positioningRows13106(){
 const r=positioning13106.report;
 let rows=(r&&r.rows)||[];
 const q=positioning13106.search;
 if(q)rows=rows.filter(row=>row.symbol.includes(q)||row.contract.includes(q));
 const key=positioning13106.sort;
 const val=row=>key==='basis'?row.basis_pct:key==='implied'?row.implied_rate_pct:key==='share'?row.fut_share_change_pp:key==='symbol'?null:row.basis_z;
 rows=[...rows].sort((a,b)=>{
  if(key==='symbol')return a.symbol.localeCompare(b.symbol);
  const av=val(a),bv=val(b);
  if(av==null&&bv==null)return a.symbol.localeCompare(b.symbol);
  if(av==null)return 1;
  if(bv==null)return -1;
  return Math.abs(bv)-Math.abs(av);
 });
 return rows;
}
function positioningRenderTable13106(){
 const host=document.getElementById('posTable13106');
 if(!host)return;
 const rows=positioningRows13106();
 host.innerHTML=rows.length?`<div class="table-wrap"><table class="pos-table13106">
<thead><tr><th>Symbol</th><th>Contract</th><th class="num">Ready</th><th class="num">Futures</th><th class="num">Basis (Rs)</th><th class="num">Basis %</th><th class="num">Basis z (30d)</th><th>Basis history (30d)</th><th class="num">Implied rate %</th><th class="num">vs 12% ref</th><th class="num">Days to expiry</th><th class="num">Fut vol % of ready</th><th class="num">Share change (pp)</th><th>Buildup</th></tr></thead>
<tbody>${rows.map(row=>`<tr>
<td><b>${h(row.symbol)}</b></td><td>${h(row.contract)}</td>
<td class="num">${fmtNum(row.ready_close)}</td><td class="num">${fmtNum(row.futures_close)}</td>
<td class="num ${pnlClass(row.basis)}">${posSigned13106(row.basis)}</td>
<td class="num ${pnlClass(row.basis_pct)}">${posSigned13106(row.basis_pct,2)}%</td>
<td class="num ${row.basis_z!=null&&Math.abs(row.basis_z)>=1.5?pnlClass(row.basis_z):''}">${row.basis_z==null?'Not available':posSigned13106(row.basis_z,2)}</td>
<td>${posSpark13106(row.basis_history)}</td>
<td class="num">${row.implied_rate_pct==null?'Not available':fmtNum(row.implied_rate_pct,2)+'%'}</td>
<td class="num ${pnlClass(row.spread_vs_reference)}">${row.spread_vs_reference==null?'Not available':posSigned13106(row.spread_vs_reference,2)+' pp'}</td>
<td class="num">${row.days_to_expiry==null?'Not available':fmtInt(row.days_to_expiry)}</td>
<td class="num">${row.fut_share_pct==null?'Not available':fmtNum(row.fut_share_pct,2)+'%'}</td>
<td class="num ${pnlClass(row.fut_share_change_pp)}">${row.fut_share_change_pp==null?'Not available':posSigned13106(row.fut_share_change_pp,2)}</td>
<td>${posBuildupBadge13106(row.buildup)}</td></tr>`).join('')}</tbody></table></div>`
 :'<p class="muted">No futures contract traded on the latest market date matches.</p>';
}
function posRsTable13106(title,block){
 if(!block||block.index_return_pct==null)return `<section class="card"><div class="card-header"><h3>${h(title)}</h3></div><p class="muted">Not enough index history.</p></section>`;
 const table=rows=>`<div class="table-wrap"><table class="pos-table13106"><thead><tr><th>Symbol</th><th class="num">Return %</th><th class="num">RS vs KSE-100</th></tr></thead><tbody>${rows.map(r=>`<tr><td><b>${h(r.symbol)}</b></td><td class="num ${pnlClass(r.return_pct)}">${posSigned13106(r.return_pct,2)}%</td><td class="num ${pnlClass(r.rs_pct)}">${posSigned13106(r.rs_pct,2)} pp</td></tr>`).join('')}</tbody></table></div>`;
 return `<section class="card"><div class="card-header"><h3>${h(title)}</h3><span>KSE-100 ${posSigned13106(block.index_return_pct,2)}% over ${block.sessions} sessions</span></div>
<div class="pos-rs13106"><div><h4 class="pos">Strongest 20</h4>${table(block.top)}</div><div><h4 class="neg">Weakest 20</h4>${table(block.bottom)}</div></div></section>`;
}
async function renderPositioning13106(container,ticket){
 ticket=ticket||beginViewRender(container);
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='positioning';
 let html=marketTabs1321('positioning');
 try{
  positioning13106.report=await panelGet1322('/api/v139/market/positioning');
  if(!current())return;
  const r=positioning13106.report;
  if(!r||r.status!=='OK'){
   html+=`<section class="card"><div class="card-header"><h3>Basis &amp; Positioning</h3></div><p>No imported futures data is available.</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  const rs=r.relative_strength||{};
  html+=`<section class="card"><div class="card-header"><h3>Basis &amp; Positioning</h3><span>${h(fmtDate(r.as_of))} · ${fmtInt(r.rows.length)} contracts traded</span></div>
<div class="pos-filters13106"><label>Search <input type="search" value="${h(positioning13106.search)}" placeholder="Symbol or contract" oninput="positioningSearch13106(this)"></label>
<label>Sort by <select onchange="positioningSort13106(this.value)">
<option value="z" ${positioning13106.sort==='z'?'selected':''}>Basis z-score (most extreme)</option>
<option value="basis" ${positioning13106.sort==='basis'?'selected':''}>Basis %</option>
<option value="implied" ${positioning13106.sort==='implied'?'selected':''}>Implied rate</option>
<option value="share" ${positioning13106.sort==='share'?'selected':''}>Futures share change</option>
<option value="symbol" ${positioning13106.sort==='symbol'?'selected':''}>Symbol A–Z</option>
</select></label></div>
<div id="posTable13106"></div>
<p class="panels-note1321">Basis is the front-contract futures close minus the ready close. The z-score says how extreme today's basis % is versus its own last 30 sessions — beyond ±1.5 is unusual. Implied rate annualises the basis to expiry; the reference is the 12% SBP policy rate, not a live T-bill feed. Futures share is futures volume as a percentage of ready volume, and its change is versus the previous five sessions. Buildup combines today's ready price direction with that share change: price up with share up is Long buildup, price down with share up is Short buildup, price up with share down is Short covering, price down with share down is Long unwinding.</p>
</section>
${posRsTable13106('Relative Strength — 1 Month (21 sessions)',rs['1m'])}
${posRsTable13106('Relative Strength — 3 Months (63 sessions)',rs['3m'])}`;
  if(current()){container.innerHTML=html;enhanceWorkspace();positioningRenderTable13106();}
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Basis &amp; Positioning</h3></div><p>${h(error.message||'Could not load positioning data.')}</p></section>`;enhanceWorkspace();}
 }
}
