/* PSX IPOs (v1.3.180, Muhammad 26 Dec 2026): year-wise cards in
   09 Records. Curated verified IPO list + imported price history from
   /api/v139/records/ipos. Held badges live at render, never baked. */
const ipos13180={year:'ALL',search:'',data:null,held:null};
function iposSet13180(k,v){ipos13180[k]=v;renderIpos13180(document.getElementById('viewContainer'));}
function iposPct13180(v){
 /* v1.3.183: % pill, minus red #F63131 else green #03D815 (0 neutral). */
 if(v==null||!isFinite(v))return '<span class="ipo-pct13183 ipo-flat13183 muted">N/A</span>';
 const cls=v>0?'pos ipo-up13183':v<0?'neg ipo-down13183':'muted ipo-flat13183';
 return `<span class="ipo-pct13183 ${cls}">${v>0?'+':''}${fmtNum(v)}%</span>`;
}
function iposSignCls13183(v){return v==null||!isFinite(v)||v===0?'ipo-flat13183':v>0?'ipo-up13183':'ipo-down13183';}
function iposCard13180(x,held){
 const badges=((held&&held[x.symbol])||[]).map(a=>
  `<span class="badge up-held-badge13143">Held in ${h(a.account)} — ${fmtInt(a.q)} shares</span>`).join('');
 const row=(label,value,cls)=>`<div class="ipo-row13180"><span>${label}</span><b${cls?` class="${cls}"`:''}>${value}</b></div>`;
 const sign=iposSignCls13183(x.pct_vs_opening);
 return `<article class="card ipo-card13180 ipo-card13183 ${sign}">
  <div class="card-header"><h3 class="ipo-sym13183">${h(x.symbol)}</h3><span class="ipo-chips13183"><span class="badge ipo-year13183">${h(x.year)}</span><span class="badge ipo-board13183">${h(x.board||'Main')}</span></span></div>
  <p class="muted ipo-company13180">${h(x.company||'N/A')}</p>${badges?`<div>${badges}</div>`:''}
  ${row('Listing date',x.listing_date?h(fmtDate(x.listing_date)):'N/A')}
  ${row('First trade',x.first_trade_date?h(fmtDate(x.first_trade_date)):'N/A')}
  ${row('Opening price',x.opening_price?fmtNum(x.opening_price):'N/A')}
  <p class="muted ipo-basis13180">${h(x.open_basis||'Opening price basis N/A')}</p>
  ${row('First close',x.first_close?fmtNum(x.first_close):'N/A')}
  ${row('All-time high',x.high?fmtNum(x.high):'N/A','ipo-high13183')}
  ${row('All-time low',x.low?fmtNum(x.low):'N/A','ipo-low13183')}
  ${row('Current',x.current?fmtNum(x.current):'N/A','ipo-current13183 '+sign)}
  ${row('Current date',x.current_date?h(fmtDate(x.current_date)):'N/A')}
  ${row('Vs opening',iposPct13180(x.pct_vs_opening))}
 </article>`;
}

function iposRankingTable13181(data){
 /* v1.3.181: all IPOs ranked best->worst by % vs opening, same payload,
    no extra server call. Missing % ranks last, shown N/A. */
 const ranked=[...(data.rows||[])].sort((a,b)=>{
  const av=a.pct_vs_opening,bv=b.pct_vs_opening;
  if(av==null&&bv==null)return 0;
  if(av==null)return 1; if(bv==null)return -1;
  return bv-av;});
 const num=v=>v?fmtNum(v):'N/A';
 const body=ranked.map((x,i)=>`<tr class="${iposSignCls13183(x.pct_vs_opening)}"><td><span class="ipo-rank13183${i<3?' ipo-top13183':i>=ranked.length-3?' ipo-bottom13183':''}">${i+1}</span></td>
  <td class="ipo-sym13181"><b>${h(x.symbol)}</b><span>${h(x.company||'N/A')}</span></td>
  <td>${h(x.year||'N/A')}</td>
  <td>${x.listing_date?h(fmtDate(x.listing_date)):'N/A'}</td>
  <td>${num(x.opening_price)}</td><td class="ipo-high13183">${num(x.high)}</td><td class="ipo-low13183">${num(x.low)}</td>
  <td class="ipo-current13183 ${iposSignCls13183(x.pct_vs_opening)}">${num(x.current)}</td><td>${iposPct13180(x.pct_vs_opening)}</td></tr>`).join('');
 return `<section class="card ipo-rank-card13181"><div class="card-header">
  <h3>All IPOs Ranked — Best to Worst</h3><span>${fmtInt(ranked.length)} IPOs</span></div>
  <p class="muted">Ranked by current price vs opening/offer price, rank 1 best. Price only — not adjusted for dividends, bonus or rights after listing. Table always shows all IPOs, year filter above applies to cards.</p>
  <table class="ipo-rank13181"><thead><tr><th>#</th><th>Symbol / Company</th><th>Year</th>
  <th>Listing date</th><th>Opening</th><th>High</th><th>Low</th><th>Current</th><th>% vs Opening</th></tr></thead>
  <tbody>${body}</tbody></table></section>`;
}
async function renderIpos13180(container){
 const ticket=beginViewRender(container);
 container.innerHTML=recordsTabs1339()+(typeof skeleton139==='function'
  ?skeleton139('Loading IPOs…')
  :'<section class="card" role="status">Loading IPOs…</section>');
 try{
  if(!ipos13180.data){
   const [data,heldData]=await Promise.all([
    panelGet1322('/api/v139/records/ipos'),
    panelGet1322('/api/broker-statements').catch(()=>null)]);
   if(!currentViewRender(container,ticket)||state.currentView!=='records'
      ||records1339.tab!=='ipos')return;
   ipos13180.data=data;
   ipos13180.held=(typeof upcomingHeld13143==='function'&&heldData)
    ?upcomingHeld13143(heldData):{};
  }
  const data=ipos13180.data,q=ipos13180.search.trim().toLowerCase();
  const rows=(data.rows||[]).filter(x=>
   (ipos13180.year==='ALL'||String(x.year)===ipos13180.year)
   &&(!q||x.symbol.toLowerCase().includes(q)
      ||String(x.company||'').toLowerCase().includes(q)));
  const years=['ALL',...(data.years||[])];
  const filter=`<section class="card filter-bar ipo-filter13180">
   <label>Year <select onchange="iposSet13180('year',this.value)">${years.map(y=>
    `<option value="${h(y)}" ${String(ipos13180.year)===String(y)?'selected':''}>${y==='ALL'?'All years':h(y)}</option>`).join('')}</select></label>
   <label>Search <input type="search" value="${h(ipos13180.search)}" placeholder="Symbol or company"
    oninput="ipos13180.search=this.value;clearTimeout(ipos13180._t);ipos13180._t=setTimeout(()=>renderIpos13180(document.getElementById('viewContainer')),250)"></label>
   <span>${fmtInt(rows.length)} of ${fmtInt(data.count||0)} IPOs</span></section>`;
  const head=`<section class="card"><div class="card-header"><h3>PSX IPOs — Year Wise</h3>
   <span>As of ${data.as_of?h(fmtDate(data.as_of)):'N/A'}</span></div>
   <p class="muted">${h(data.coverage||'')} Opening price is offer/strike where verified, otherwise first traded open — basis shown on every card. High/low/current from imported dashboard data.</p></section>`;
  container.innerHTML=recordsTabs1339()+head+filter
   +`<div class="ipo-grid13180" id="ipoGrid13180"></div>`
   +iposRankingTable13181(data)
   +(rows.length?'':'<section class="card">No IPOs match this filter.</section>');
  /* Top cards first, below progressively; data already local. */
  const grid=document.getElementById('ipoGrid13180');
  let i=0;const batch=()=>{
   if(!grid.isConnected)return;
   grid.insertAdjacentHTML('beforeend',
    rows.slice(i,i+24).map(x=>iposCard13180(x,ipos13180.held)).join(''));
   i+=24;if(i<rows.length)requestAnimationFrame(batch);
   else enhanceWorkspace();
  };batch();
 }catch(e){
  if(currentViewRender(container,ticket))container.innerHTML=recordsTabs1339()
   +`<section class="card" role="alert"><h3>IPOs unavailable</h3><p>${h(e.message)}</p>
     <button class="btn btn-secondary" onclick="ipos13180.data=null;renderIpos13180(document.getElementById('viewContainer'))">Retry</button></section>`;
 }
}
