/* From 52 Week High (v1.3.132, two tables v1.3.134). Muhammad,
   16 Dec 2026: top 25 decliners from their 52-week high — one
   table all companies, beside it one table KSE-100 items only —
   rank, symbol, current rate, 52-week high, the date that high
   was made, rupees declined, percentage declined. Headings
   aligned, professional table. */
function from52Table13134(title,subtitle,rows){
 const body=(rows||[]).map(x=>`<tr><td class="num">${x.rank}</td><td><strong>${h(x.symbol)}</strong></td><td class="num">${fmtNum(x.current)}</td><td class="num">${fmtNum(x.high_52w)}</td><td class="num">${x.high_date?fmtDate(x.high_date):'Not available'}</td><td class="num neg">-${fmtNum(x.decline_rs)}</td><td class="num neg">-${fmtNum(x.decline_pct)}%</td></tr>`).join('');
 return `<section class="card from52-card13134"><div class="card-header"><h3>${title}</h3><span>${subtitle}</span></div>`
  +'<div class="table-wrap"><table class="from52-table13134"><thead><tr><th class="num">Rank</th><th>Symbol</th><th class="num">Current Rate</th><th class="num">52 Week High</th><th class="num">High Date</th><th class="num">Decline (Rs)</th><th class="num">Decline (%)</th></tr></thead>'
  +`<tbody>${body||'<tr><td colspan="7">Not available</td></tr>'}</tbody></table></div></section>`;
}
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
 container.innerHTML=marketTabs1321('from52High')
  +'<div class="from52-grid13134">'
  +from52Table13134('From 52 Week High — Top 25 Decliners',`All companies · as of ${fmtDate(r.as_of)}`,r.rows)
  +from52Table13134('From 52 Week High — KSE-100 Top 25 Decliners',`KSE-100 only · as of ${fmtDate(r.as_of)}`,r.rows_kse100)
  +'</div>';
}
