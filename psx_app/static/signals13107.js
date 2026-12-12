/* Market Signals: breadth, volume climax/dry-up, lock follow-through
   (v1.3.107). Muhammad approved ideas 6, 7 and 8 on 12 Dec 2026.
   All figures from the dashboard's own imported ready data via
   /api/v139/market/signals. Locks are estimated (greater of 10% or
   PKR 1), never official PSX lock records. */
function sigSigned13107(v,decimals=2){
 if(v==null||!Number.isFinite(Number(v)))return 'Not available';
 const n=Number(v);
 return (n>0?'+':n<0?'\u2212':'')+fmtNum(Math.abs(n),decimals);
}
function sigSpark13107(values,tone){
 if(!values||values.length<2)return '';
 const w=260,hgt=54,min=Math.min(...values),max=Math.max(...values),span=(max-min)||1;
 const pts=values.map((v,i)=>`${(i/(values.length-1)*w).toFixed(1)},${(hgt-3-((v-min)/span)*(hgt-6)).toFixed(1)}`).join(' ');
 return `<svg class="sig-spark13107" width="${w}" height="${hgt}" viewBox="0 0 ${w} ${hgt}" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${tone}" stroke-width="2"/></svg>`;
}
function sigVolumeTable13107(title,rows,extra){
 const body=rows&&rows.length?`<div class="table-wrap"><table class="pos-table13106"><thead><tr><th>Symbol</th><th class="num">Close</th><th class="num">Change %</th><th class="num">Volume</th><th class="num">Avg vol (20)</th><th class="num">Ratio</th>${extra?'<th class="num">Fall 10 sessions</th>':''}</tr></thead><tbody>${rows.map(r=>`<tr><td><b>${h(r.symbol)}</b></td><td class="num">${fmtNum(r.close)}</td><td class="num ${pnlClass(r.change_pct)}">${sigSigned13107(r.change_pct)}%</td><td class="num">${fmtInt(r.volume)}</td><td class="num">${fmtInt(r.avg_volume_20)}</td><td class="num"><b>${fmtNum(r.ratio,2)}×</b></td>${extra?`<td class="num neg">${sigSigned13107(r.fall_10_pct)}%</td>`:''}</tr>`).join('')}</tbody></table></div>`
 :'<p class="muted">None today.</p>';
 return `<div><h4>${h(title)}</h4>${body}</div>`;
}
async function renderSignals13107(container,ticket){
 ticket=ticket||beginViewRender(container);
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='signals';
 let html=marketTabs1321('signals');
 try{
  const r=await panelGet1322('/api/v139/market/signals');
  if(!current())return;
  if(!r||r.status!=='OK'){
   html+=`<section class="card"><div class="card-header"><h3>Market Signals</h3></div><p>No imported market data is available.</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  const b=r.breadth||{},latest=b.latest||{},vs=r.volume_signals||{};
  const adValues=(b.series||[]).map(s=>s.ad_line);
  const adTone=adValues.length&&adValues[adValues.length-1]>=(adValues[0]||0)?'var(--pos-green)':'var(--neg-red)';
  html+=`<section class="card"><div class="card-header"><h3>Market Breadth</h3><span>${h(fmtDate(r.as_of))}</span></div>
<div class="sig-grid13107">
<div class="sig-tile13107"><span>Advancers</span><strong class="pos">${fmtInt(latest.advancers)}</strong><small>Decliners <span class="neg">${fmtInt(latest.decliners)}</span> · Flat ${fmtInt(latest.flat)}</small></div>
<div class="sig-tile13107"><span>Net (adv − dec)</span><strong class="${pnlClass(latest.net)}">${sigSigned13107(latest.net,0)}</strong><small>10-session thrust <span class="${pnlClass(b.thrust_10)}">${sigSigned13107(b.thrust_10,0)}</span></small></div>
<div class="sig-tile13107"><span>Above 50-session average</span><strong>${b.pct_above_50dma==null?'Not available':fmtNum(b.pct_above_50dma,1)+'%'}</strong><small>${fmtInt(b.above_50dma_count)} of ${fmtInt(b.above_50dma_total)} traded stocks</small></div>
<div class="sig-tile13107"><span>Advance/decline line (30 sessions)</span>${sigSpark13107(adValues,adTone)}<small>Cumulative advancers minus decliners</small></div>
</div>
<p class="panels-note1321">Breadth tells you whether a move is broad or narrow. A rising index with a falling advance/decline line, a negative 10-session thrust, or few stocks above their 50-session average is a fragile rally; the reverse after a fall is how bottoms usually start.</p>
</section>
<section class="card"><div class="card-header"><h3>Volume Climax &amp; Dry-Up</h3><span>${h(fmtDate(r.as_of))} vs previous 20 sessions</span></div>
<div class="sig-vol13107">
${sigVolumeTable13107('Climax up — accumulation (volume ≥ 3×, price up)',vs.climax_up,false)}
${sigVolumeTable13107('Climax down — distribution (volume ≥ 3×, price down)',vs.climax_down,false)}
${sigVolumeTable13107('Dry-up after a fall — seller exhaustion (volume ≤ 0.2×)',vs.dry_up,true)}
</div></section>
<section class="card"><div class="card-header"><h3>Lock-Streak Follow-Through</h3><span>Since 1 Oct 2023 · estimated locks</span></div>
<div class="table-wrap"><table class="pos-table13106"><thead><tr><th>Streak</th><th class="num">Cases (5 sessions)</th><th class="num">Up after 5</th><th class="num">Average after 5</th><th class="num">Cases (10 sessions)</th><th class="num">Up after 10</th><th class="num">Average after 10</th></tr></thead>
<tbody>${(r.lock_follow_through||[]).map(row=>`<tr><td><b class="${row.side==='upper'?'pos':'neg'}">${row.streak} ${row.side} locks</b></td><td class="num">${fmtInt(row.n_5)}</td><td class="num">${row.pct_up_5==null?'Not available':fmtNum(row.pct_up_5,1)+'%'}</td><td class="num ${pnlClass(row.avg_pct_5)}">${row.avg_pct_5==null?'Not available':sigSigned13107(row.avg_pct_5)+'%'}</td><td class="num">${fmtInt(row.n_10)}</td><td class="num">${row.pct_up_10==null?'Not available':fmtNum(row.pct_up_10,1)+'%'}</td><td class="num ${pnlClass(row.avg_pct_10)}">${row.avg_pct_10==null?'Not available':sigSigned13107(row.avg_pct_10)+'%'}</td></tr>`).join('')}</tbody></table></div>
<p class="panels-note1321">What happened after a run of consecutive estimated upper or lower locks ended: how often the close was higher 5 and 10 sessions later, and the average move. Locks are estimated with the Price Limit Checker formula (greater of 10% or PKR 1), not official PSX lock records. Past streaks do not guarantee future moves.</p>
</section>`;
  if(current()){container.innerHTML=html;enhanceWorkspace();}
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Market Signals</h3></div><p>${h(error.message||'Could not load market signals.')}</p></section>`;enhanceWorkspace();}
 }
}
