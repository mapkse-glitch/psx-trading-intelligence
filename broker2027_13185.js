/* v1.3.185 Records > 2027 Broker Strategies: broker sub-tabs, index
   target vs current, top picks current/target/upside prominent, held
   badge live at render (never baked). */
const broker2027_13185={broker:'all',data:null,held:null};
function broker2027Set13185(id){broker2027_13185.broker=id;
 return renderBroker2027_13185(document.getElementById('viewContainer'));}
function broker2027Pct13185(v){if(v==null)return '<span class="muted">N/A</span>';
 const c=v>0?'#03D815':v<0?'#F63131':'inherit';
 return `<strong style="color:${c}">${v>0?'+':''}${fmtNum(v)}%</strong>`;}
function broker2027Held13185(sym){const held=broker2027_13185.held;
 return ((held&&held[sym])||[]).map(a=>
  ` <span class="badge up-held-badge13143">Held ${h(a.account)} · ${fmtInt(a.q)}</span>`).join('');}
function broker2027Card13185(b,ref){
 const head=`<div class="card-header"><h3>${h(b.name)}</h3><span>${
  b.status==='published'?h(fmtDate(b.date)):'Report awaited — checking'}</span></div>`;
 if(b.status!=='published')return `<section class="card">${head}
  ${(b.themes||[]).map(t=>`<p class="muted">${h(t)}</p>`).join('')}</section>`;
 const rows=(b.picks||[]).map(p=>`<tr><td><strong>${h(p.symbol)}</strong>${broker2027Held13185(p.symbol)}</td>
  <td class="num">${p.current!=null?fmtNum(p.current):'N/A'}</td>
  <td class="num">${p.target!=null?'<strong>'+fmtNum(p.target)+'</strong>':'N/A'}</td>
  <td class="num">${broker2027Pct13185(p.upside_pct)}</td>
  <td>${h(p.note||'')}</td></tr>`).join('');
 return `<section class="card">${head}
  <p><strong>${h(b.title||'')}</strong></p>
  <div class="broker2027-kpis13185">
   <div><span class="muted">KSE-100 target Dec-2027</span><strong class="broker2027-big13185">${
    b.index_target?fmtInt(b.index_target):'N/A'}</strong></div>
   <div><span class="muted">Current (${h(fmtDate(ref.date))})</span><strong class="broker2027-big13185">${fmtInt(ref.level)}</strong></div>
   <div><span class="muted">Index upside</span><span class="broker2027-big13185">${broker2027Pct13185(b.index_upside_pct)}</span></div>
   <div><span class="muted">Expected return</span><strong>${h(b.expected_return||'N/A')}</strong></div>
  </div>
  ${(b.themes||[]).map(t=>`<p class="muted">• ${h(t)}</p>`).join('')}
  <div class="table-wrap" tabindex="0" role="region" aria-label="${h(b.name)} top picks">
  <table class="data-table"><thead><tr><th>Top pick</th><th class="num">Current rate</th>
  <th class="num">Broker target</th><th class="num">Upside %</th><th>Note</th></tr></thead>
  <tbody>${rows||'<tr><td colspan="5">N/A</td></tr>'}</tbody></table></div>
  ${(b.alpha&&b.alpha.length)?`<p>Alpha picks: ${b.alpha.map(s=>`<strong>${h(s)}</strong>${broker2027Held13185(s)}`).join(' · ')}</p>`:''}
  ${b.source_url?`<p class="muted">Source: <a href="${h(b.source_url)}" target="_blank" rel="noopener">${h(b.source_label||'Report')}</a> · ${h(fmtDate(b.date))}</p>`:''}
 </section>`;}
async function renderBroker2027_13185(container){
 const ticket=beginViewRender(container);
 container.innerHTML=recordsTabs1339()+(typeof skeleton139==='function'
  ?skeleton139('Loading broker strategies…')
  :'<section class="card" role="status">Loading broker strategies…</section>');
 try{
  if(!broker2027_13185.data){
   const [data,heldData]=await Promise.all([
    panelGet1322('/api/v139/records/broker-strategies-2027'),
    panelGet1322('/api/broker-statements').catch(()=>null)]);
   if(!currentViewRender(container,ticket)||state.currentView!=='records'
      ||records1339.tab!=='broker2027')return;
   broker2027_13185.data=data;
   broker2027_13185.held=(typeof upcomingHeld13143==='function'&&heldData)
    ?upcomingHeld13143(heldData):{};
  }
  const data=broker2027_13185.data,brokers=data.brokers||[];
  const sel=broker2027_13185.broker;
  const tabs=`<div class="subtabs" role="group" aria-label="Brokers">${
   [['all','All Brokers'],...brokers.map(b=>[b.id,b.name])].map(([id,name])=>
   `<button class="subtab-btn ${sel===id?'active':''}" aria-pressed="${sel===id}"
     onclick="broker2027Set13185('${id}')">${h(name)}</button>`).join('')}</div>`;
  const shown=sel==='all'?brokers:brokers.filter(b=>b.id===sel);
  /* Comparison strip: every broker index target ranked high to low. */
  const ranked=brokers.filter(b=>b.index_target)
   .slice().sort((a,b)=>b.index_target-a.index_target);
  const strip=sel==='all'?`<section class="card"><div class="card-header">
   <h3>KSE-100 Dec-2027 Targets — All Brokers</h3>
   <span>Current ${fmtInt(data.kse100_ref.level)} (${h(fmtDate(data.kse100_ref.date))})</span></div>
   <div class="table-wrap" tabindex="0"><table class="data-table"><thead><tr>
   <th>Broker</th><th class="num">Index target</th><th class="num">Upside %</th>
   <th>Report date</th></tr></thead><tbody>${ranked.map(b=>`<tr>
   <td><button class="text-button" onclick="broker2027Set13185('${b.id}')">${h(b.name)}</button></td>
   <td class="num"><strong>${fmtInt(b.index_target)}</strong></td>
   <td class="num">${broker2027Pct13185(b.index_upside_pct)}</td>
   <td>${h(fmtDate(b.date))}</td></tr>`).join('')}</tbody></table></div></section>`:'';
  container.innerHTML=recordsTabs1339()
   +`<section class="card"><div class="card-header"><h3>2027 Broker Strategies</h3>
     <span>Current rates as of ${data.as_of?h(fmtDate(data.as_of)):'N/A'}</span></div>
     <p class="muted">${h(data.coverage||'')}</p></section>`
   +tabs+strip
   +shown.map(b=>broker2027Card13185(b,data.kse100_ref)).join('');
  enhanceWorkspace();
 }catch(e){
  if(currentViewRender(container,ticket))container.innerHTML=recordsTabs1339()
   +`<section class="card" role="alert"><h3>Broker strategies unavailable</h3>
     <p>${h(e.message)}</p><button class="btn btn-secondary"
     onclick="broker2027_13185.data=null;renderBroker2027_13185(document.getElementById('viewContainer'))">Retry</button></section>`;
 }
}
