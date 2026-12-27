/* Top 10 Gainers & Losers (v1.3.187, Muhammad 27 Dec 2026, LinkedIn
   reference): animated 3D bars, sequence-wise rank 1->10 staggered
   grow, % with sign on bar, symbol below dotted leader. Gainers
   colorful gradient, losers red/orange. Filters period + sector. */
const top30_13186={period:'dod',sector:'ALL',start:'',end:'',data:null,held:null};
function top30Color13186(i,n,loser){
 const stops=loser?[[127,29,29],[185,28,28],[220,38,38],[234,88,12],[249,115,22],[245,158,11]]
  :[[37,84,235],[14,165,233],[20,184,166],[34,197,94],[132,204,22],[245,158,11],[249,115,22],[236,72,153],[168,85,247],[124,58,237]];
 const t=n<=1?0:i/(n-1)*(stops.length-1),a=stops[Math.floor(t)],b=stops[Math.min(stops.length-1,Math.floor(t)+1)],f=t-Math.floor(t);
 const c=a.map((v,k)=>Math.round(v+(b[k]-v)*f));
 return {main:`rgb(${c.join(',')})`,light:`rgb(${c.map(v=>Math.min(255,v+60)).join(',')})`,dark:`rgb(${c.map(v=>Math.max(0,Math.round(v*0.58))).join(',')})`};
}
function top30Held13186(sym){
 return ((top30_13186.held&&top30_13186.held[sym])||[]).map(a=>
  ` <span class="badge up-held-badge13143">Held ${h(a.account)} · ${fmtInt(a.q)}</span>`).join('');
}
function top30Set13186(key,value){top30_13186[key]=value;
 return renderTop30Bars13186(document.getElementById('viewContainer'));}
function top10Panel13187(title,rows,loser,definition,asOf){
 const max=rows.length?Math.max(...rows.map(x=>Math.abs(x.pct))):1;
 const bars=rows.map((x,i)=>{const c=top30Color13186(i,rows.length,loser);
  const height=Math.max(9,Math.abs(x.pct)/max*100);
  const sign=x.pct>0?'+':'';
  return `<div class="top30-col13186 top10-col13187" style="--d:${(i*0.14).toFixed(2)}s" title="${h(x.symbol)} · ${h(x.company)} · ${h(x.sector)}&#10;${fmtDate(x.start_date)} Rs ${fmtNum(x.start_close)} → ${fmtDate(x.end_date)} Rs ${fmtNum(x.end_close)} (${sign}${fmtNum(x.pct)}%)">
   <div class="top30-barwrap13186"><div class="top30-bar13186 top10-bar3d13187" style="--h:${height}%;background:linear-gradient(90deg,${c.dark} 0%,${c.main} 34%,${c.light} 52%,${c.main} 76%,${c.dark} 100%)">
    <span class="top30-pct13186 top10-pct13187">${sign}${fmtNum(x.pct,1)}%</span></div></div>
   <div class="top30-leader13186"></div>
   <div class="top30-sym13186 top10-sym13187">${h(x.symbol)}</div></div>`;}).join('');
 const table=rows.map(x=>`<tr><td class="num">${x.rank}</td><td><strong>${h(x.symbol)}</strong>${top30Held13186(x.symbol)}</td>
  <td>${h(x.sector)}</td><td class="num">${fmtDate(x.start_date)}</td><td class="num">${fmtNum(x.start_close)}</td>
  <td class="num">${fmtDate(x.end_date)}</td><td class="num">${fmtNum(x.end_close)}</td>
  <td class="num"><strong style="color:${loser?'#F63131':'#03D815'}">${x.pct>0?'+':''}${fmtNum(x.pct)}%</strong></td></tr>`).join('');
 return `<section class="card top30-card13186 top10-panel13187"><div class="card-header"><h3>${title}</h3>
    <span>${h(definition||'')} Split-adjusted. As of ${fmtDate(asOf)}</span></div>
    ${rows.length?`<div class="top30-bars13186 top10-bars13187">${bars}</div>`:`<p>N/A — no ${loser?'losers':'gainers'} in this period/sector.</p>`}
    <div class="table-wrap"><table class="top30-table13186">
    <thead><tr><th class="num">Rank</th><th>Symbol</th><th>Sector</th><th class="num">Start Date</th><th class="num">Start Close</th><th class="num">End Date</th><th class="num">End Close</th><th class="num">% ${loser?'Fall':'Rise'}</th></tr></thead>
    <tbody>${table||'<tr><td colspan="8">N/A</td></tr>'}</tbody></table></div></section>`;
}
async function renderTop30Bars13186(container,ticket){
 const st=top30_13186;
 container.innerHTML=marketTabs1321('top30Gainers')
  +(typeof skeleton139==='function'?skeleton139('Loading Top 10 Gainers & Losers…'):'<section class="card"><p>Loading…</p></section>');
 const q=new URLSearchParams({period:st.period,sector:st.sector});
 if(st.period==='specific'&&st.start&&st.end){q.set('start',st.start);q.set('end',st.end);}
 let r=null;
 try{
  const [data,broker]=await Promise.all([
   panelGet1322('/api/v139/market/top30-bars?'+q),
   panelGet1322('/api/broker-statements').catch(()=>null)]);
  r=data;st.data=data;
  st.held=(typeof upcomingHeld13143==='function'&&broker)?upcomingHeld13143(broker):null;
 }catch(e){r=null;}
 if(ticket!==undefined&&!currentViewRender(container,ticket))return;
 const periods=[['dod','Day over Day (DoD)'],['wow','Week over Week (WoW)'],['mom','Month over Month (MoM)'],['qoq','Quarter over Quarter (QoQ)'],['yoy','Year over Year (YoY)'],['specific','Specific Period']];
 const sectors=['ALL',...((r&&r.sectors)||[])];
 if(!st.start&&r&&r.as_of){const d=new Date(r.as_of+'T00:00:00');d.setMonth(d.getMonth()-1);st.start=d.toISOString().slice(0,10);st.end=r.as_of;}
 const filters=`<section class="card filter-bar top30-filters13186">
  <label>Period <select onchange="top30Set13186('period',this.value)">${periods.map(([v,l])=>`<option value="${v}"${st.period===v?' selected':''}>${l}</option>`).join('')}</select></label>
  <label>Sector <select onchange="top30Set13186('sector',this.value)">${sectors.map(s=>`<option value="${h(s)}"${st.sector===s?' selected':''}>${s==='ALL'?'All Sectors':h(s)}</option>`).join('')}</select></label>
  ${st.period==='specific'?`<label>Start date <input type="date" value="${h(st.start)}" onchange="top30Set13186('start',this.value)"></label>
  <label>End date <input type="date" value="${h(st.end)}" onchange="top30Set13186('end',this.value)"></label>`:''}
 </section>`;
 if(!r||r.status!=='OK'){
  container.innerHTML=marketTabs1321('top30Gainers')+filters
   +'<section class="card"><div class="card-header"><h3>Top 10 Gainers &amp; Losers</h3></div><p>N/A</p></section>';
  return;
 }
 const gainers=r.gainers||r.rows||[],losers=r.losers||[];
 container.innerHTML=marketTabs1321('top30Gainers')+filters
  +`<div class="top10-grid13187">`
  +top10Panel13187('Top 10 Gainers — % Rise',gainers,false,r.definition,r.as_of)
  +top10Panel13187('Top 10 Losers — % Fall',losers,true,r.definition,r.as_of)
  +`</div><section class="card"><p class="muted">${h(r.note||'')}</p></section>`;
}
