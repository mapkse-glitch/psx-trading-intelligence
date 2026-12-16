/* From 52 Week High (v1.3.132). Muhammad, 16 Dec 2026: top 25
   companies declined most from their 52-week high, from ALL
   companies (never selected symbols): rank, symbol, current
   rate, 52-week high, rupees declined, percentage declined. */
async function renderFrom52WeekHigh13132(container,ticket){
 container.innerHTML=marketTabs1321('from52High')+'<section class="card"><div class="card-header"><h3>From 52 Week High</h3></div><p>Loading…</p></section>';
 let r;
 try{
  const res=await fetch('/api/v139/market/from-52-week-high');
  r=await res.json();
 }catch(e){ r=null; }
 if(ticket!==undefined&&!currentViewRender(container,ticket))return;
 if(!r||r.status!=='OK'||!r.rows||!r.rows.length){
  container.innerHTML=marketTabs1321('from52High')+'<section class="card"><div class="card-header"><h3>From 52 Week High</h3></div><p>Not available</p></section>';
  return;
 }
 const rows=r.rows.map(x=>`<tr><td>${x.rank}</td><td><strong>${h(x.symbol)}</strong></td><td class="num">${fmtNum(x.current)}</td><td class="num">${fmtNum(x.high_52w)}</td><td class="num neg">-${fmtNum(x.decline_rs)}</td><td class="num neg">-${fmtNum(x.decline_pct)}%</td></tr>`).join('');
 container.innerHTML=marketTabs1321('from52High')
  +`<section class="card"><div class="card-header"><h3>From 52 Week High — Top 25 Decliners</h3><span>All companies · as of ${fmtDate(r.as_of)}</span></div>`
  +'<div class="table-wrap"><table><thead><tr><th>Rank</th><th>Symbol</th><th class="num">Current Rate</th><th class="num">52 Week High</th><th class="num">Decline (Rs)</th><th class="num">Decline (%)</th></tr></thead>'
  +`<tbody>${rows}</tbody></table></div></section>`;
}
