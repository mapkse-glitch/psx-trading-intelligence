/* v1.3.9: accountable analysis and native market explorer. No external chart/CDN/API. */
state.technical.subtab='ideas';
state.market={tab:'volume',date:null,n:10,symbol:'PRL',days:14};
// Shared Explorer symbol: one selection follows the user across Market Explorer sub-pages (Quick View, Symbol vs Index, Symbol Chart, High-Low). The typeof guards cover callers that run before analytics1335.js/quickView1343.js load.
function setExplorerSymbol(sym){if(!sym)return;if(typeof resolveCurrentSymbol==='function')sym=resolveCurrentSymbol(sym);state.market.symbol=sym;if(typeof quickView1343!=='undefined')quickView1343.symbol=sym;if(typeof analytics1335!=='undefined'){analytics1335.symbol=sym;analytics1335.highSymbol=sym;}}
VIEW_TITLES.market='08 • Market Explorer — Volume & Symbol vs Index';
let analystTimer, analystGeneration=0, ideasGeneration=0, ideasTimer139=null;
const h=escapeHtml;
async function post139(path,data) {
 const res=await fetch('/api/v139/'+path,{method:'POST',headers:data instanceof FormData?{}:{'Content-Type':'application/json'},body:data instanceof FormData?data:JSON.stringify(data||{})});
 const out=await res.json();if(!res.ok)throw new Error(out.detail||'Request not confirmed');return out;
}
function smallTable(headers,rows,rowFlags=[]){
 const numeric=headers.map(v=>/^(Rule score|Volume|Share|Cash sessions|Engine sessions|Symbol rows|Added\/changed|High|Low|Average|Close|Change|Net return|Price records|Records analysed|Indicator votes|Market volume|Test samples|Model accuracy|Baseline accuracy|Model Brier|Baseline Brier)/.test(v));
 const wrap=headers.map(v=>/Reason|Evidence|Decision|Accounts|Reference lists|Sector|Why|Explanation|What to do now|Net return|Simulated trade result|Was the next-day/.test(v));
 const cls=i=>[numeric[i]?'num':'',wrap[i]?'cell-wrap':''].filter(Boolean).join(' ');
 return `<div class="table-wrap"><table class="data-table"><thead><tr>${headers.map((v,i)=>`<th class="${cls(i)}">${h(v)}</th>`).join('')}</tr></thead><tbody>${rows.length?rows.map((row,rowIndex)=>{
   const flags=rowFlags[rowIndex]||{},marked=flags.maxHigh||flags.minLow;
   const rowClass=marked?`extrema-row1318${flags.maxHigh?' row-max-high1318':''}${flags.minLow?' row-min-low1318':''}`:'';
   return `<tr${rowClass?` class="${rowClass}"`:''}>${row.map((v,i)=>{
     const extra=flags.maxHigh&&headers[i]==='High'?' extreme-high-cell1318':flags.minLow&&headers[i]==='Low'?' extreme-low-cell1318':'';
     return `<td class="${cls(i)}${extra}">${v}</td>`;
   }).join('')}</tr>`;
 }).join(''):`<tr><td colspan="${headers.length}">No matching data.</td></tr>`}</tbody></table></div>`;
}
function tableRowFlags1318(records){
 let high=-Infinity,low=Infinity;
 for(const row of records){if(typeof row.high==='number'&&Number.isFinite(row.high))high=Math.max(high,row.high);if(typeof row.low==='number'&&Number.isFinite(row.low))low=Math.min(low,row.low);}
 return records.map(row=>({maxHigh:typeof row.high==='number'&&Number.isFinite(row.high)&&row.high===high,minLow:typeof row.low==='number'&&Number.isFinite(row.low)&&row.low===low}));
}
function marketRecordsTable1318(headers,rows,records){return smallTable(headers,rows,tableRowFlags1318(records));}
function techNav139(tab){return `<div class="subtabs">${[['ideas','1. Trading Ideas Generator'],['analyst','2. Automated Technical Analyst'],['forecasts','Saved predictions & results'],['core36','Stock screener'],['museForecast','Muse Forecast'],['deep_dive','Charts & past rule tests']].map(([id,label])=>`<button class="subtab-btn ${(tab===id||(tab==='all531'&&id==='core36'))?'active':''}" onclick="state.technical.subtab='${id}';renderTechnicalView(document.getElementById('viewContainer')).catch(e=>showToast(e.message,true))">${label}</button>`).join('')}</div>`;}
function skeleton139(label='Loading data…'){return '<div class="skeleton13178" role="status" aria-label="'+label+'"><div class="sk-kpis13178"><i></i><i></i><i></i><i></i></div><div class="card loading139"><span></span><span></span><span></span><span></span><span></span><p>'+label+'</p></div><div class="card loading139"><span></span><span></span><span></span></div></div>';}
function skeletonRows13178(n=6){return '<div class="card loading139" role="status" aria-label="Loading table">'+'<span></span>'.repeat(n)+'</div>';}
function contractCard139(result){
 const p=result.contract,valid=p.status==='CONDITIONAL';
 return `<section class="card"><h3>Timing, costs & important limits</h3><p>${valid?'A conditional plan is for the next trading day’s open only. It expires if that opening entry is missed.':'No new-trade prices are active. Reference entry prices are not instructions to buy or short.'}</p><p>Any displayed gain-versus-loss comparison is before verified broker charges. The saved simulation assumes a 0.10% fee and 0.10% price slippage on each side; actual costs can differ.</p>${valid?`<p>Potential gain per 1 PKR at risk: ${fmtNum(p.gross_rr)} before costs; ${fmtNum(p.net_rr)} after illustrative costs.</p>`:''}<p>Fundamental evidence is unavailable: no verified financial statements or current news source has been supplied. These are price-based rules, not a perfect prediction or a verified win probability.</p><details><summary>Extra entry safety checks</summary><ul>${p.avoid.map(x=>`<li>${h(x)}</li>`).join('')}</ul></details><p>No order is placed. Shorting needs separate broker approval and an executable instrument.</p><p id="forecastSave139" role="status">Saving this analysis for a later, honest comparison…</p></section>${levelsChart139(result)}`;
}
function levelsChart139(res){
 const bars=res.series||[];if(bars.length<2)return '';
 const p=res.contract, vals=bars.map(r=>Number(r.close)).filter(Number.isFinite),levels=(p.status==='CONDITIONAL'?[['Entry',p.reference_entry,'#38bdf8'],['Loss limit',p.stop,'#F63131'],['Take profit',p.target_1,'#03D815']]:[]).filter(r=>Number.isFinite(r[1]));
 let lo=Math.min(...vals,...levels.map(r=>r[1])),hi=Math.max(...vals,...levels.map(r=>r[1]));const pad=(hi-lo)*.08||1;lo-=pad;hi+=pad;
 const y=v=>250-(v-lo)/(hi-lo)*220,x=i=>65+i/(bars.length-1)*710;
 const path=bars.map((b,i)=>`${i?'L':'M'}${x(i).toFixed(1)},${y(b.close).toFixed(1)}`).join(' ');
 return `<section class="card"><h3>Price history & active plan levels</h3><details class="secondary-note1312"><summary>Chart notes</summary><p>Last ${bars.length} ${plural1339(bars.length,'session')}. Lines appear only for an active plan and represent latest-date levels, not historical signals.</p></details><svg class="market-svg" viewBox="0 0 980 290" role="img" aria-label="Close price with entry, stop and targets"><rect width="980" height="290" fill="#080e1b"/>${[0,.25,.5,.75,1].map(v=>`<text x="4" y="${y(lo+(hi-lo)*v)}" fill="#cbd5e1" font-size="12">${fmtNum(lo+(hi-lo)*v)}</text>`).join('')}<path d="${path}" fill="none" stroke="#38bdf8" stroke-width="2"/>${levels.map(([label,v,color],i)=>`<line x1="65" x2="785" y1="${y(v)}" y2="${y(v)}" stroke="${color}" stroke-dasharray="5 4"/><text x="795" y="${28+i*24}" fill="${color}" font-size="14">${label}: ${fmtNum(v)}</text>`).join('')}<text x="65" y="280" fill="#cbd5e1" font-size="12">${fmtDate(bars[0].trade_date)}</text><text x="680" y="280" fill="#cbd5e1" font-size="12">${fmtDate(bars.at(-1).trade_date)}</text>${bars.map((b,i)=>{if(typeof b.close!=='number'||!Number.isFinite(b.close))return '';const tip=fmtDate(b.trade_date)+' · Close '+fmtNum(b.close)+' PKR';return `<circle data-chart-tip1329="${h(tip)}" role="img" aria-label="${h(tip)}" tabindex="${i%10===0||i===bars.length-1?'0':'-1'}" cx="${x(i)}" cy="${y(b.close)}" r="7" fill="transparent"/>`;}).join('')}</svg></section>`;
}
async function saveForecast139(symbol){
 try {const r=await post139('forecasts/record',{symbol});const el=document.getElementById('forecastSave139');if(el&&state.analyst.symbol===symbol)el.textContent=`Forecast saved for data as of ${fmtDate(r.as_of)} — checks after the next trading record and over up to 10 trading records. Original predictions are not overwritten.`;}
 catch(e){const el=document.getElementById('forecastSave139');if(el)el.textContent='Forecast NOT confirmed saved: '+e.message;}
}
async function renderTechnicalView(container){
 const tab=state.technical.subtab;
 if(!['ideas','analyst','forecasts','coverage','ideas_and_analyst'].includes(tab)){await renderTechnicalLegacy(container);if(container.isConnected){const nav=container.querySelector('.subtabs');if(nav)nav.outerHTML=techNav139(tab);}return;}
 const ticket=beginViewRender(container);container.setAttribute('aria-busy','true');
 if(!container.querySelector('.card'))container.innerHTML=techNav139(tab)+skeleton139();
 else container.classList.add('refreshing139');
 try {
 let body='';
 if(tab==='ideas'||tab==='ideas_and_analyst'){
   const gen=++ideasGeneration;const qs=new URLSearchParams({scope_or_sector:state.ideas.scope_or_sector,direction:state.ideas.direction,query:state.ideas.query,limit:5});
   const [r,meta]=await Promise.all([apiGet('/api/intelligence/trading-ideas?'+qs,false),apiGet('/api/intelligence/filters',false)]);
   if(gen!==ideasGeneration)return;
   body=buildTradingIdeasCardHtml(r,meta)+scanDiagnostics140(r);
   if(r.setups?.length){body+=`<section class="card"><h3>Entry timing & saved forecasts</h3><p>Conditional next-session OPEN within ±0.25% of the reference entry, subject to actual-fill gross R/R ≥ 1.5 and positive net reward. Entry expires after that session; swing horizon is at most 10 sessions. Short eligibility is unverified. Fundamentals unavailable.</p><p id="ideaSave139">Saving forecasts for the displayed candidates…</p></section>`;}
   if(!currentViewRender(container,ticket))return;
   container.innerHTML=techNav139('ideas')+body;
   // Candidate snapshots are saved only after the displayed scan is accepted as current.
   if(r.setups?.length)Promise.allSettled(r.setups.map(x=>post139('forecasts/record',{symbol:x.symbol}))).then(results=>{const el=document.getElementById('ideaSave139');if(el)el.textContent=`Forecast saves confirmed: ${results.filter(x=>x.status==='fulfilled').length}/${results.length}. ${results.some(x=>x.status==='rejected')?'Open Forecasts & Results to verify; failed saves are not claimed successful.':''}`;});
 } else if(tab==='coverage'){
   const r=await apiGet('/api/v139/coverage',false);
   if(!currentViewRender(container,ticket))return;
   coverage140=r;
   container.innerHTML=techNav139(tab)+`<section class="card"><h3>Data diagnostics</h3><p>Checks which stocks have enough imported history and where records are missing or stale. This is a diagnostic, not a trading signal.</p><button class="btn btn-secondary" onclick="state.technical.subtab='ideas';renderTechnicalView(document.getElementById('viewContainer'))">Back to trading ideas</button></section>`+coveragePanel140(r);
   filterCoverage140();
 } else if(tab==='analyst'){
   const sym=state.analyst.symbol;const gen=++analystGeneration;
   const [an,contract]=await Promise.all([apiGet('/api/intelligence/automated-analyst/'+encodeURIComponent(sym)+'?action='+encodeURIComponent(state.analyst.action),false),apiGet('/api/v139/contract/'+encodeURIComponent(sym),false)]);
   if(gen!==analystGeneration||!currentViewRender(container,ticket))return;
   if(['INSUFFICIENT_DATA','BLOCKED','NO_DATA'].includes(an.status)) {
     body=`<section class="card"><h3>${an.status==='INSUFFICIENT_DATA'?'Price history is too short for a safe signal':'Analysis is unavailable — review the data warning'}</h3><p>${h(an.message)}</p><p>No opening trade or automatic forecast is produced from incomplete indicators.</p><label>Ticker <input id="analystTickerInput" value="${h(sym)}" oninput="scheduleAnalyst139()" onkeydown="if(event.key==='Enter')runAutomatedAnalyst()" /></label><button class="btn btn-primary" onclick="runAutomatedAnalyst()">Analyze selected ticker</button>${typeof previousSymbolLine1339==='function'?previousSymbolLine1339(sym):''}</section>`;
     container.innerHTML=techNav139(tab)+body;
   } else {
     body=buildAutomatedAnalystCardHtml(an)+contractCard139(contract)+weeklyChart139(an.weekly_summary)+`<details class="card" data-learning-symbol="${h(sym)}" ontoggle="loadLearningOnDemand(this)"><summary>Optional learning research — not the trading rules</summary><div class="learning-content" role="status">Open to load research.</div></details>`;
     container.innerHTML=techNav139(tab)+body;saveForecast139(sym);
   }
 } else {
   const r=await apiGet('/api/v139/forecasts',false);if(!currentViewRender(container,ticket))return;
   body=`<section class="card"><h3>Saved predictions & results — what happened afterwards</h3><button class="btn btn-primary" onclick="evaluateForecasts139()">Evaluate saved forecasts</button><button class="btn btn-secondary" onclick="downloadForecasts139()">Download JSON</button><p><b>Check after (previously “Horizon”):</b> the time allowed to review a prediction. One means the next imported trading record, not the next calendar day; ten means up to ten trading records. The price-direction check uses the next record for both rows. The simulated trade can last one or up to ten records, depending on the row.</p><details><summary>How results are kept honest</summary><p>${h(r.note)}</p><p>Next-session direction and simulated trade outcome are different measures. No-trade is not a win. Daily-bar ambiguous cases receive no profit credit. Fees/slippage are assumptions, not verified broker charges.</p></details>${smallTable(['Based on prices through','Stock','Check after','Saved at','Expected price move','Was the next-day direction right?','Simulated trade result','Net return','Explanation'],r.items.map(x=>[fmtDate(x.as_of),h(x.symbol),x.horizon===1?'1 trading record':'Up to 10 trading records',fmtDate(x.recorded_at),x.score>0?'Rise':x.score<0?'Fall':'No clear direction',h(({CORRECT:'Yes',WRONG:'No',FLAT:'Price unchanged',UNSCORED_NEUTRAL:'No direction predicted',INSUFFICIENT_DATA:'Required price missing'})[x.outcome.directional_result]||'Waiting for the next price record'),h(x.display?.status_label||x.outcome.status),x.display?.return_value!=null?`<span class="${pnlClass(x.display.return_value)}">${fmtPct(x.display.return_value,false)}</span>`:h(x.display?.return_note||'Not calculated — see explanation'),h(x.outcome.explanation||'Waiting for later price records. No success or profit is claimed yet.')]))}</section>`;
   container.innerHTML=techNav139(tab)+body;
 }
 enhanceWorkspace();
 } catch(e){if(currentViewRender(container,ticket))container.innerHTML=techNav139(tab)+`<section class="card"><h3>Could not complete analysis</h3><p>${h(e.message)}</p><label>Ticker <input id="analystTickerInput" value="${h(state.analyst.symbol)}" oninput="scheduleAnalyst139()" onkeydown="if(event.key==='Enter')runAutomatedAnalyst()"/></label><button class="btn btn-primary" onclick="renderTechnicalView(document.getElementById('viewContainer'))">Retry</button></section>`;}
 finally{if(currentViewRender(container,ticket)){container.classList.remove('refreshing139');container.removeAttribute('aria-busy');}}
}
async function loadLearningOnDemand(details){
 if(!details.open||details.dataset.loading||details.dataset.loaded)return;
 details.dataset.loading='true';const target=details.querySelector('.learning-content');target.textContent='Loading optional research…';
 try{const result=await apiGet('/api/v139/learning/'+encodeURIComponent(details.dataset.learningSymbol),false);if(!details.isConnected)return;target.innerHTML=learningCard139(result);details.dataset.loaded='true';}
 catch(e){if(details.isConnected)target.textContent='Research could not load: '+e.message+'. Close and reopen to retry.';}
 finally{delete details.dataset.loading;}
}
function learningCard139(r){return `<section class="card"><h3>Learning research — separate from production rules</h3><p>${h(r.status)} ${r.stale?'— stale: new prices require a research refresh':''}</p>${r.test?smallTable(['Test samples','Model accuracy','Baseline accuracy','Model Brier','Baseline Brier'],[[fmtInt(r.test.n),fmtPct(r.test.accuracy),fmtPct(r.baseline.accuracy),fmtNum(r.test.brier,4),fmtNum(r.baseline.brier,4)]]):''}<p>${h(r.note||'')}</p><details class="secondary-note1312"><summary>Research process</summary><p>Research runs separately from page requests. Unvalidated research does not replace trading rules. See the Learning research section of README.md for refresh instructions.</p></details></section>`;}
async function runAutomatedAnalyst(explicitSymbol=null){
 const symEl=document.getElementById('analystTickerInput'),actEl=document.getElementById('analystActionSelect');
 state.analyst.symbol=(explicitSymbol||symEl?.value||state.analyst.symbol).trim().toUpperCase();
 if(typeof resolveCurrentSymbol==='function')state.analyst.symbol=resolveCurrentSymbol(state.analyst.symbol);
 if(!state.analyst.symbol)return;if(actEl)state.analyst.action=actEl.value;
 recordSymbolSearch(state.analyst.symbol);state.technical.selectedSymbol=state.analyst.symbol;state.technical.subtab='analyst';await renderTechnicalView(document.getElementById('viewContainer'));
}
function scheduleAnalyst139(){clearTimeout(analystTimer);const input=document.getElementById('analystTickerInput');const requested0=(input?.value||'').trim().toUpperCase();const requested=typeof resolveCurrentSymbol==='function'?resolveCurrentSymbol(requested0):requested0;analystTimer=setTimeout(async()=>{try{const meta=await apiGet('/api/v139/market/meta');if(input?.isConnected&&input.value.trim().toUpperCase()===requested0&&meta.symbols.includes(requested))await runAutomatedAnalyst(requested);}catch(e){showToast(e.message,true);}},650);}
async function triggerAnalystForTicker(sym){return runAutomatedAnalyst(sym);}
async function runTradingIdeasGenerator(){
 const a=document.getElementById('ideasScopeSelect'),b=document.getElementById('ideasQueryInput'),c=document.getElementById('ideasDirSelect');
 if(a)state.ideas.scope_or_sector=a.value;if(b)state.ideas.query=b.value;if(c)state.ideas.direction=c.value;
 state.technical.subtab='ideas';await renderTechnicalView(document.getElementById('viewContainer'));
}
/* Live search: scan as the user types (debounced, like the analyst ticker),
   instead of waiting for Enter. Enter still runs it immediately. */
function scheduleIdeas139(){
 clearTimeout(ideasTimer139);
 const input=document.getElementById('ideasQueryInput');
 if(!input)return;
 const typed=input.value;
 ideasTimer139=setTimeout(async()=>{
  if(!input.isConnected)return;
  await runTradingIdeasGenerator();
  /* The re-render rebuilds the filter bar; put the caret back where it was. */
  const el=document.getElementById('ideasQueryInput');
  if(el&&el.value===typed){el.focus();try{el.setSelectionRange(el.value.length,el.value.length);}catch(e){}}
 },650);
}
async function evaluateForecasts139(){try{const r=await post139('forecasts/evaluate');showToast(`Evaluated ${r.evaluated} snapshots (up to ${r.limit} per request).`);await renderTechnicalView(document.getElementById('viewContainer'));}catch(e){showToast(e.message,true);}}
async function downloadForecasts139(){const r=await apiGet('/api/v139/forecasts',false);downloadJson139(r,'forecast-ledger.json');}
function downloadJson139(r,name){const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}

// Dedicated reference import has explicit preview/commit, never writes OHLC tables.
function referencePanel139(){return `<section class="card"><h3>Company, sector & constituent-list reference import</h3><p>Your supplied SECTOR_WISE lists are bundled as reference defaults. To replace them, upload a workbook with SYMBOL, COMPANY NAME and SECTOR headers. Extra unlabelled fields are ignored; aliases and historical prices are never rewritten.</p><input type="file" accept=".xlsx" aria-label="Sector reference workbook" onchange="previewReference139(this.files[0])"/><div id="referencePreview139"></div><details><summary>Custom file format</summary><p>Unknown formats are not guessed. Rename/map your reference columns to SYMBOL, COMPANY NAME, SECTOR; use COMP_LIST as the company directory sheet. The main staging centre also accepts reference workbooks by these headers (merge-only); this dedicated preview replaces the lists present in the workbook.</p></details></section>`;}
let referenceToken139=null;
async function previewReference139(file){if(!file)return;const el=document.getElementById('referencePreview139');el.innerHTML='<p role="status">Validating reference workbook…</p>';try{const fd=new FormData();fd.append('file',file);const r=await post139('reference/preview',fd);referenceToken139=r.token;el.innerHTML=`<h4>Preview — no company data changed yet</h4>${smallTable(['List','Symbol rows','Added/changed'],Object.entries(r.counts).map(([k,v])=>[h(k),fmtInt(v),fmtInt(r.changes[k])]))}<ul>${r.warnings.map(x=>`<li>${h(x)}</li>`).join('')}</ul><details><summary>Symbols without stored cash prices (${r.unmatched_symbols.length})</summary><p>${h(r.unmatched_symbols.join(', '))}</p></details><button class="btn btn-primary" onclick="commitReference139(this)">Confirm reference import</button>`;}catch(e){el.textContent=e.message;}}
async function commitReference139(button){if(!referenceToken139)return;button.disabled=true;try{const r=await post139('reference/commit',{token:referenceToken139});referenceToken139=null;clearClientCache();document.getElementById('referencePreview139').textContent='Reference import committed. '+r.warnings.join(' ');}catch(e){showToast(e.message,true);button.disabled=false;}}

function volumePct1317(row){return row.volume_pct==null?'N/A':`<span class="${pnlClass(row.volume_pct)}">${fmtPct(row.volume_pct,false)}</span>`;}
function latestMarketCard1317(label,row,identity){
 const index=label==='Latest Index Close',unit=index?'Index points':'PKR per share';
 return `<section class="card latest-close-card1317"><div class="card-header"><h3>${h(label)}</h3><span>${h(identity)}${row?' · '+fmtDate(row.trade_date):''}</span></div><div class="latest-quote1323"><span class="latest-unit1323">${unit}</span><div class="latest-close1317 ${pnlClass(row?.change)}">${row?.close==null?'N/A':fmtNum(row.close)}${!index&&row?.new_closing_high?newClosing1338(false,!!row.closing_ath):''}</div></div><div class="latest-dod1317"><div><span>DoD Change (${index?'points':'PKR'})</span><strong class="${pnlClass(row?.change)}">${row?.change==null?'N/A':fmtNum(row.change)}</strong></div><div><span>DoD Change (%)</span><strong class="${pnlClass(row?.pct)}">${row?.pct==null?'N/A':fmtPct(row.pct,false)}</strong></div></div>${!row?'<p>No imported index close on or before the selected symbol date.</p>':''}</section>`;
}
// Requested, close-based price thresholds only; no claim of an exchange-confirmed halt.
function priceLimit1318(row){
 const close=row?.close,previous=row?.pr_close;
 if(typeof close!=='number'||!Number.isFinite(close)||close<0||typeof previous!=='number'||!Number.isFinite(previous)||previous<=0)return {status:'UNAVAILABLE',close,previous,upper:null,lower:null};
 // Ready-market estimate: circuit limits are rounded to the nearest paisa
 // before comparing. Keep the source close intact; do not round a genuinely
 // off-tick close into a lock. Floating-point noise alone is absorbed.
 const tickRound=v=>Math.round(v*100+Number.EPSILON*Math.max(1,Math.abs(v*100))*8)/100;
 const upper=tickRound(Math.max(previous*1.10,previous+1)),lower=tickRound(Math.min(previous*.90,previous-1));
 const epsilon=Number.EPSILON*Math.max(1,Math.abs(close),Math.abs(upper),Math.abs(lower))*8;
 return {status:close>=upper-epsilon?'UPPER':close<=lower+epsilon?'LOWER':'WITHIN',close,previous,upper,lower};
}
function priceLockIcon1318(locked){return `<svg class="price-lock-icon1318" viewBox="0 0 32 32" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">${locked?'<path d="M9 14V9a7 7 0 0 1 14 0v5"/>':'<path d="M9 14V9a7 7 0 0 1 13-3"/>'}<rect x="5" y="14" width="22" height="16" rx="3"/><path d="M16 20v4"/></svg>`;}
// Reuse the exact same tick-rounded close-based rule for every historical row.
function priceLockCell1328(row){
 const status=priceLimit1318(row).status, label={UPPER:'Upper lock reached',LOWER:'Lower lock reached',WITHIN:'Within range',UNAVAILABLE:'Lock check unavailable'}[status];
 return `<span class="history-lock1328 history-lock-${status.toLowerCase()}1328" role="img" aria-label="${label}" title="${label} · closing-price estimate">${priceLockIcon1318(status==='UPPER'||status==='LOWER')}${status==='UNAVAILABLE'?'<span>—</span>':''}</span>`;
}
// Descending scale: upper lock is left, lower lock is right. Data stays unchanged.
function priceRange1319(row){
 const limit=priceLimit1318(row);
 if(limit.status==='UNAVAILABLE')return {...limit,position:null,upperProximity:0,lowerProximity:0};
 const clamp=x=>Math.min(1,Math.max(0,x));
 return {...limit,position:100*clamp((limit.upper-limit.close)/(limit.upper-limit.lower)),
  upperProximity:clamp((limit.close-limit.previous)/(limit.upper-limit.previous)),
  lowerProximity:clamp((limit.previous-limit.close)/(limit.previous-limit.lower))};
}
function priceLimitCard1318(row,symbol){
 const range=priceRange1319(row),available=range.position!==null;
 const statusText={UPPER:'Upper lock reached',LOWER:'Lower lock reached',WITHIN:'Within range',UNAVAILABLE:'Check unavailable'}[range.status];
 const tone=range.status==='UPPER'?'limit-upper1318':range.status==='LOWER'?'limit-lower1318':'limit-neutral1318';
 const price=x=>x==null?'N/A':'PKR '+fmtNum(x);
 const closing=typeof range.close==='number'&&Number.isFinite(range.close)&&range.close>=0?price(range.close):'N/A';
 const direction=available?pnlClass(range.close-range.previous):'';
 const locked=range.status==='UPPER'||range.status==='LOWER';
 const marker=available?`<span class="price-range-marker1319" style="left:${range.position.toFixed(6)}%"><span></span></span>`:'';
 const description=available?`Upper lock ${price(range.upper)} at left; lower lock ${price(range.lower)} at right; closing rate ${closing}${range.status==='UPPER'||range.status==='LOWER'?'; '+statusText:''}.`:'Price range unavailable: valid closing and positive previous closing prices are required.';
 return `<section class="card latest-close-card1317 price-limit-card1318 price-range-card1319 ${tone}" aria-label="Closing price range"><div class="card-header"><h3>Price Limit Checker</h3><span>${h(symbol)}${row?.trade_date?' · '+fmtDate(row.trade_date):''}</span></div><div class="price-lock-status1320">${priceLockIcon1318(locked)}<strong>${statusText}</strong></div><div class="price-range-labels1319"><div><span>${priceLockIcon1318(true)}Upper Lock</span><strong>${price(range.upper)}</strong></div><div><span>Lower Lock${priceLockIcon1318(true)}</span><strong>${price(range.lower)}</strong></div></div><div class="price-range-track1319 ${available?'':'range-unavailable1319'}" tabindex="0" role="img" aria-label="${h(description)}" style="--upper-strength1319:${(18+82*range.upperProximity).toFixed(3)}%;--lower-strength1319:${(18+82*range.lowerProximity).toFixed(3)}%"><div class="price-range-fill1319"></div>${marker}<span class="price-range-mid1319" aria-hidden="true"></span></div><div class="price-range-close-lane1320"><div class="moving-close1320 ${direction}" style="--close-position1320:${available?range.position.toFixed(6):'50'}%"><span>Closing rate</span><strong>${closing}</strong></div></div><p class="price-range-note1327">Closing-price estimate: 10% or PKR 1, whichever is greater; limits rounded to the nearest PKR 0.01. Special instruments or exchange exceptions may differ.</p>${!available?'<p class="price-range-unavailable1319">A valid close and positive previous close are required.</p>':''}</section>`;
}
async function renderMarketView(container){
 const ticket=beginViewRender(container);const m=state.market;container.setAttribute('aria-busy','true');
 if(container.dataset.marketTab!==m.tab){container.dataset.marketTab=m.tab;container.innerHTML=marketTabs1321(m.tab)+skeleton139();}
 if(!container.querySelector('.card'))container.innerHTML=skeleton139();else container.classList.add('refreshing139');
 try{
 if(m.tab==='quickView'){await renderQuickView1343(container,ticket);return;}
 if(m.tab==='heatMap'){await renderHeatMap1350(container,ticket);return;}
 if(m.tab==='abnormal'){await renderAbnormal1377(container,ticket);return;}
 if(m.tab==='kse100contrib'){await renderKse100Contrib1380(container,ticket);return;}
 if(m.tab==='marketWrap'){await renderMarketWrap1399(container,ticket);return;}
 if(m.tab==='positioning'){await renderPositioning13106(container,ticket);return;}
 if(m.tab==='signals'){await renderSignals13107(container,ticket);return;}
 if(m.tab==='tradePlan'){await renderTradePlan13108(container,ticket);return;}
 if(m.tab==='sectorCards'){await renderSectorCards13109(container,ticket);return;}
 if(m.tab==='raceChart'){await renderRaceChart13119(container,ticket);return;}
 if(m.tab==='raceYears'){await renderRaceYears13125(container,ticket);return;}
 if(m.tab==='from52High'){await renderFrom52WeekHigh13132(container,ticket);return;}
 if(m.tab==='top30Gainers'){await renderTop30Bars13186(container,ticket);return;}
 if(m.tab==='dailyVolumeIndex'){await renderDailyVolumeIndex1339(container,ticket);return;}
 if(m.tab==='sectorIntelligence'){await renderSectorIntelligence1336(container,ticket);return;}
 if(m.tab==='highLow'){await renderAnalytics1335(container,'high',ticket);return;}
 if(m.tab==='monthlyPerformance'){await renderAnalytics1335(container,analytics1335.monthlyView,ticket);return;}
 if(m.tab==='symbolChart'){await renderAnalytics1335(container,'chart',ticket);return;}
 if(m.tab==='comparison'){await renderComparison1333(container,ticket);return;}
 if(m.tab==='dailySummary'){await renderDailySummary1331(container,ticket);return;}
 if(m.tab==='insights'){await renderSymbolInsights1328(container,ticket);return;}
 if(m.tab==='matching1'){await renderMatchingOne1327(container,ticket);return;}
 if(m.tab==='matching'||m.tab==='smallcards'){await renderMarketExtra1321(container,ticket);return;}
 // Share metadata and short-lived reports with sibling market tabs.
 const meta=await panelGet1322('/api/v139/market/meta');if(!currentViewRender(container,ticket))return;
 if(!meta.dates.includes(m.date))m.date=meta.dates[0]||null;
 if(!meta.symbols.includes(m.symbol))m.symbol=meta.symbols[0]||'PRL';
 let html=marketTabs1321(m.tab);
 if(!m.date){container.innerHTML=html+'<section class="card">No imported cash prices available.</section>';return;}
 if(m.tab==='volume'){
 const r=await panelGet1322('/api/v139/market/volume?'+new URLSearchParams({date:m.date,n:m.n}));if(!currentViewRender(container,ticket))return;
 const full=fmtDate(m.date);
 html+=`<div class="explorer-layout volume-layout13184"><aside class="card date-hierarchy calendar-only1312 volume-date13184"><h3>Trading date</h3><label>Select date <input type="date" min="${meta.dates.at(-1)}" max="${meta.dates[0]}" value="${m.date}" onchange="marketCalendar1311(this.value)"/></label></aside><div class="volume-main13184"><section class="card volume-count13184"><h3>${h(full)}</h3><div class="top-n139" role="group" aria-label="Top volume count">${Array.from({length:10},(_,i)=>`<button class="subtab-btn ${m.n===i+1?'active':''}" aria-pressed="${m.n===i+1}" onclick="state.market.n=${i+1};marketRefresh139()">${i+1}</button>`).join('')}</div><details class="secondary-note1312"><summary>Data notes</summary><p>${h(r.universe)}</p></details></section><div class="grid-2 volume-charts139 volume-charts13184"><section class="card"><h3>Top ${r.top_n} ${plural1339(r.top_n,'stock')} hold ${r.top_pct.toFixed(2)}% of volume across ${fmtInt(r.traded_stocks)} traded ${plural1339(r.traded_stocks,'stock')}</h3>${donut139(r)}</section><section class="card"><h3>Top ${r.top_n} ${plural1339(r.top_n,'stock')} hold ${r.top_pct.toFixed(2)}% of volume across ${fmtInt(r.traded_stocks)} traded ${plural1339(r.traded_stocks,'stock')}</h3>${columns139(r)}</section></div><section class="card volume-table13184">${smallTable(['Symbol','Volume (M)','Share'],r.parts.map(p=>[h(p.symbol),fmtNum(p.volume/1e6,3)+'M',fmtNum(p.pct,2)+'%']))}<button class="btn btn-secondary" onclick="downloadMarket139()">Download view data</button></section></div></div>`;
 }else{
 const r=await panelGet1322('/api/v139/market/symbol/'+encodeURIComponent(m.symbol)+'?'+new URLSearchParams({n:m.days}));if(!currentViewRender(container,ticket))return;
 html+=`<div class="symbol-filter-row1317"><section class="card filter-bar"><label>Records <input type="number" min="1" max="6000" value="${m.days}" onchange="state.market.days=Math.min(6000,Math.max(1,Math.floor(Number(this.value)||14)));marketRefresh139()"/></label><label>Symbol <select onchange="setExplorerSymbol(this.value);marketRefresh139()">${meta.symbols.map(s=>`<option ${s===m.symbol?'selected':''}>${h(s)}</option>`).join('')}</select></label></section><section class="card company-card1317" aria-label="Full symbol name"><span class="eyebrow">${h(m.symbol)} · Full company name</span><h2>${h(r.company?.name||'Full company name unavailable')}</h2>${r.company?.sector?`<p>${h(r.company.sector)}</p>`:''}${(typeof aliasBanner1339==='function'&&r.alias_info)?aliasBanner1339(r.alias_info):(typeof previousSymbolLine1339==='function'?previousSymbolLine1339(m.symbol):'')}${typeof splitInfoHtml1339==='function'?splitInfoHtml1339(m.symbol):''}</section></div>`;
 if(r.status!=='OK'){container.innerHTML=html+'<section class="card">No symbol records on or before this date.</section>';if(typeof shareSplitsRefreshCloses1339==='function')shareSplitsRefreshCloses1339();return;}
 html+=`<div class="grid-2 latest-market1317 latest-market1318">${latestMarketCard1317('Latest Close',r.latest_symbol,m.symbol)}${latestMarketCard1317('Latest Index Close',r.latest_index,'Imported index')}${priceLimitCard1318(r.latest_symbol,m.symbol)}</div><section class="card price-ranges1317" aria-label="Symbol high and low ranges">${r.ranges.map(x=>`<div class="price-range1317"><h3>${h(x.label)}</h3>${rangeBar1321(x)}<small>${fmtDate(x.start)} – ${fmtDate(x.end)}<br>${fmtInt(x.records)} stored sessions</small></div>`).join('')}</section>`;
 const card=(label,v)=>`<div class="kpi-box"><div class="kpi-label">${h(label)}</div><div class="kpi-value ${pnlClass(v?.change)}">${v?.change==null?'Comparison unavailable':fmtNum(v.change)}</div><p class="${pnlClass(v?.pct)}">${v?.pct==null?'Cannot compare: the matching previous price is missing.':fmtPct(v.pct,false)}</p></div>`;
 html+=`<section class="card"><h3>${h(m.symbol)} — last ${r.count} ${plural1339(r.count,'record')} ${r.count<r.requested?'(less than requested available)':''}</h3><div class="grid-4">${card('Symbol period change',r.symbol_change)}${card('Index period change',r.index_change)}${card('Current-week symbol change',r.week_symbol)}${card('Current-week index change',r.week_index)}</div><div class="date-range1312" aria-label="Displayed price record date range"><div class="date-range-item1312"><span>Minimum date</span><strong>${fmtDate(r.first)}</strong></div><div class="date-range-item1312"><span>Maximum date</span><strong>${fmtDate(r.last)}</strong></div></div>${r.missing_index_dates.length?`<p class="neg">Missing benchmark dates: ${r.missing_index_dates.map(fmtDate).join(', ')}.</p>`:''}</section><section class="card extrema139">${r.extrema.map(x=>`<div><b>${h(x.label.replace('source average','average'))}</b><h3 class="extrema-value1312 ${x.value==null?'':x.label.startsWith('Min')?'neg':'pos'}">${fmtNum(x.value,x.label==='Max volume'?0:2)}</h3><p class="extrema-date1312">${x.dates.map(fmtDate).join(', ')||'Date unavailable'}</p></div>`).join('')}</section><div class="grid-2"><section class="card"><h3>${h(m.symbol)} records</h3>${marketRecordsTable1318(['Date','High','Low','Average','Close','Change','Change %','Lock','Volume','Volume (% Change)'],r.rows.map(x=>[fmtDate(x.trade_date),fmtNum(x.high),fmtNum(x.low),fmtNum(x.avg_price),fmtNum(x.close)+(x.closing_ath?newClosing1338(true):''),`<span class="${pnlClass(x.change)}">${fmtNum(x.change)}</span>`,fmtPct(x.pct,false),priceLockCell1328(x),fmtInt(x.volume),volumePct1317(x)]),r.rows)}</section><section class="card"><h3>Index record</h3>${marketRecordsTable1318(['Date','Close','High','Low','Change','Change %','Volume','Volume (% Change)'],r.index_rows.map(x=>[fmtDate(x.trade_date),fmtNum(x.close),fmtNum(x.high),fmtNum(x.low),fmtNum(x.change),fmtPct(x.pct,false),x.volume==null?'No matching cash volume records':fmtInt(x.volume),volumePct1317(x)]),r.index_rows)}</section></div><button class="btn btn-secondary" onclick="downloadMarket139()">Download view data</button>`;
 }
 if(currentViewRender(container,ticket)){container.innerHTML=html;enhanceWorkspace();if(m.tab==='symbol'&&typeof shareSplitsRefreshCloses1339==='function')shareSplitsRefreshCloses1339();}
 }catch(e){if(currentViewRender(container,ticket))container.innerHTML=`<section class="card"><h3>Market view unavailable</h3><p>${h(e.message)}</p><button onclick="marketRefresh139()">Retry</button></section>`;}
 finally{if(currentViewRender(container,ticket)){container.removeAttribute('aria-busy');container.classList.remove('refreshing139');}}
}
// One ordered blue palette for both charts; the remaining market is neutral slate.
const colors139=['#1E3A8A','#1E40AF','#1D4ED8','#2563EB','#3B82F6','#0C6CA8','#0284C7','#0EA5E9','#38BDF8','#7DD3FC'];
function volumeColor139(part,index){return part.symbol==='Others'?'#8492A6':colors139[index%colors139.length];}
function volumeLabels139(parts){
 const cx=320,cy=240,radius=122;let start=-Math.PI/2;
 const labels=parts.map((p,i)=>{const angle=Math.max(0,Number(p.pct)||0)/100*Math.PI*2,mid=start+angle/2;start+=angle;return {part:p,index:i,side:Math.cos(mid)>=0?1:-1,ax:cx+Math.cos(mid)*(radius+26),ay:cy+Math.sin(mid)*(radius+26),y:cy+Math.sin(mid)*177};});
 for(const side of [-1,1]){
  const group=labels.filter(p=>p.side===side).sort((a,b)=>a.y-b.y);
  group.forEach((p,i)=>{p.y=Math.max(35,p.y,i?group[i-1].y+34:35);});
  if(group.length&&group.at(-1).y>443){group.at(-1).y=443;for(let i=group.length-2;i>=0;i--)group[i].y=Math.min(group[i].y,group[i+1].y-34);}
 }
 return labels;
}
function donut139(r){
 if(!r.total)return '<p>No positive reported volume.</p>';
 let offset=0;const circumference=2*Math.PI*122;
 const rings=r.parts.map((p,i)=>{const length=p.pct/100*circumference;const out=`<circle tabindex="0" role="img" cx="320" cy="240" r="122" fill="none" stroke="${volumeColor139(p,i)}" stroke-width="48" stroke-dasharray="${length} ${circumference-length}" stroke-dashoffset="${-offset}" transform="rotate(-90 320 240)"><title>${h(p.symbol)} ${fmtNum(p.volume/1e6,2)}M (${p.pct.toFixed(2)}%)</title></circle>`;offset+=length;return out;}).join('');
 const labels=volumeLabels139(r.parts).map(p=>{const x=p.side===1?488:152,end=p.side===1?480:160,elbow=p.side===1?474:166;return `<g class="donut-label139" data-symbol="${h(p.part.symbol)}"><path d="M${p.ax.toFixed(2)},${p.ay.toFixed(2)} L${elbow},${p.y.toFixed(2)} L${end},${p.y.toFixed(2)}" fill="none" stroke="currentColor" opacity=".5" stroke-width="1"/><circle cx="${p.ax.toFixed(2)}" cy="${p.ay.toFixed(2)}" r="2" fill="currentColor"/><text x="${x}" y="${p.y-3}" text-anchor="${p.side===1?'start':'end'}" fill="currentColor" font-size="15" font-weight="650">${h(p.part.symbol)} · ${p.part.pct.toFixed(2)}%</text><text x="${x}" y="${p.y+13}" text-anchor="${p.side===1?'start':'end'}" fill="currentColor" font-size="13" opacity=".85">${fmtNum(p.part.volume/1e6,2)}M</text></g>`;}).join('');
 return `<div class="volume-chart139" tabindex="0" role="region" aria-label="Volume donut; scroll horizontally on small screens"><svg class="market-svg volume-donut139" viewBox="0 0 640 480" role="img" aria-label="Top volume donut with direct stock, percentage and volume labels"><circle cx="320" cy="240" r="122" fill="none" stroke="#8492A6" stroke-width="48"/>${rings}<text x="320" y="236" text-anchor="middle" fill="currentColor" font-size="33" font-weight="700">${fmtNum(r.total/1e6,2)}M</text><text x="320" y="260" text-anchor="middle" fill="currentColor" font-size="13" letter-spacing="1">TOTAL VOLUME</text>${labels}</svg></div>`;
}
function columns139(r){
 if(!r.total)return '<p>No volume data.</p>';
 const max=Math.max(...r.parts.map(x=>x.volume)),w=600/r.parts.length;
 return `<div class="volume-chart139" tabindex="0" role="region" aria-label="Volume bar chart; scroll horizontally on small screens"><svg class="market-svg volume-columns139" viewBox="0 0 700 480" role="img" aria-label="Top volume columns with stock, volume in millions and share labels">${[0,.25,.5,.75,1].map(f=>`<text x="0" y="${365-f*265}" fill="currentColor" font-size="12">${fmtNum(max*f/1e6,1)}M</text><line x1="65" x2="690" y1="${365-f*265}" y2="${365-f*265}" stroke="currentColor" opacity=".12"/>`).join('')}${r.parts.map((p,i)=>{const x=65+i*w,y=365-p.volume/max*265;return `<g tabindex="0" role="img"><title>${h(p.symbol)} ${fmtNum(p.volume/1e6,2)}M (${p.pct.toFixed(2)}%)</title><rect x="${x}" y="${y}" width="${w*.68}" height="${365-y}" rx="2" fill="${volumeColor139(p,i)}"/><text x="${x}" y="${y-23}" fill="currentColor" font-size="12" font-weight="600">${fmtNum(p.volume/1e6,1)}M</text><text x="${x}" y="${y-8}" fill="currentColor" font-size="11">${p.pct.toFixed(1)}%</text><text x="${x}" y="385" transform="rotate(45 ${x} 385)" fill="currentColor" font-size="12">${h(p.symbol)}</text></g>`;}).join('')}</svg></div>`;
}
function marketRefresh139(){return renderMarketView(document.getElementById('viewContainer'));}

async function downloadMarket139(){const m=state.market;const path=m.tab==='volume'?'/api/v139/market/volume?'+new URLSearchParams({date:m.date,n:m.n}):'/api/v139/market/symbol/'+encodeURIComponent(m.symbol)+'?'+new URLSearchParams({n:m.days});downloadJson139(await apiGet(path,false),'market-explorer.json');}

async function renderImportCenter(container){await renderImportLegacy(container);if(container.isConnected)container.insertAdjacentHTML('afterbegin',referencePanel139());}

function weeklyChart139(ws){
 const weeks=ws?.recent_weeks||[];if(weeks.length<2)return '';
 const values=weeks.map(w=>w.close);let lo=Math.min(...values),hi=Math.max(...values);if(hi===lo){lo-=1;hi+=1;}
 const x=i=>65+i/(weeks.length-1)*600,y=v=>210-(v-lo)/(hi-lo)*170;
 return `<section class="card"><h3>Completed weekly closes</h3><p>${h(ws.method)} Current incomplete week is excluded.</p><svg class="market-svg" viewBox="0 0 740 265" role="img" aria-label="Completed weekly close chart"><rect width="740" height="265" fill="#080e1b"/><text x="5" y="40" fill="#cbd5e1" font-size="12">${fmtNum(hi)}</text><text x="5" y="210" fill="#cbd5e1" font-size="12">${fmtNum(lo)}</text><path d="${weeks.map((w,i)=>`${i?'L':'M'}${x(i)},${y(w.close)}`).join(' ')}" fill="none" stroke="#a78bfa" stroke-width="3"/>${weeks.map((w,i)=>`<text x="${x(i)}" y="240" text-anchor="middle" fill="#cbd5e1" font-size="10">${fmtDate(w.end_date)}</text>`).join('')}${weeks.map((w,i)=>{const tip='Week ended '+fmtDate(w.end_date)+' · Close '+fmtNum(w.close)+' PKR';return `<circle data-chart-tip1329="${h(tip)}" role="img" aria-label="${h(tip)}" tabindex="0" cx="${x(i)}" cy="${y(w.close)}" r="7" fill="transparent"/>`;}).join('')}</svg></section>`;
}

// 1.3.10: distinguish data coverage, scope filters, signal readiness and valid trades.
let coverage140=null;
function scanDiagnostics140(r){
 const c=r.scan_counts||{};
 const counters=[['Stocks checked',c.analyzed],['Have current usable data',c.data_ready],['Match your buy/short filter',c.direction_eligible],['Pass price and risk checks',c.structurally_qualified],['Ideas shown',c.displayed]];
 return `<section class="card"><h3>What the scan checked — and why a stock was skipped</h3><div class="grid-4">${counters.map(([label,n])=>`<div class="kpi-box"><b>${h(label)}</b><p>${fmtInt(n||0)}</p></div>`).join('')}</div><details class="secondary-note1312"><summary>How the stock list was checked</summary><p>${h(r.message||'')}</p><p>${h(r.scope_note||'')}</p><p>Query interpretation: ${h(r.query_interpretation||'none')}. A stock being checked does not mean a trade qualified. Rule scores are not win probabilities.</p></details>${(r.outside_scope||[]).length?`<h4>Matching cash symbols outside scope</h4>${smallTable(['Stock','Price records','Reason'],r.outside_scope.map(x=>[h(x.symbol),fmtInt(x.bars_count),h(x.reason)]))}`:''}<h4>Every matched symbol: history, signal and decision</h4>${(r.diagnostics||[]).length?smallTable(['Stock','What to do now','Why'],r.diagnostics.map(x=>[h(x.symbol),h(scanAction1311(x)),h(scanReason1311(x))])) + `<details><summary>Price history and indicator votes — explained</summary><p>Price records (formerly Cash sessions) are the number of stored daily stock-price rows, not calendar days. History starts (First cash date) is the earliest stored row; Last price date (Latest cash date) is the newest. Indicator votes (Rule score) add bullish +1, bearish −1 and neutral 0 votes. They are not a win percentage. Why (Decision / reasons) explains the safety check or filter that allowed or blocked an idea.</p>${smallTable(['Stock','Price records','History starts','Last price date','Indicator votes'],r.diagnostics.map(x=>[h(x.symbol),fmtInt(x.bars_count),fmtDate(x.first_date),fmtDate(x.latest_date),h(x.score??'Not enough history')]))}</details>`:'<p>No cash history matched this stock list/search. This does not mean the stock has no data in other modules. Open Which stocks have data? to inspect its price, futures, volume and account records.</p>'}<button class="btn btn-secondary" onclick="state.technical.subtab='coverage';renderTechnicalView(document.getElementById('viewContainer'))">Check where this stock has data</button><button class="btn btn-secondary" onclick="downloadLastScan140()">Download scan diagnostics</button></section>`;
}
let lastScan140=null;
const originalScanDiagnostics140=scanDiagnostics140;
scanDiagnostics140=function(r){lastScan140=r;return originalScanDiagnostics140(r);};
function downloadLastScan140(){if(lastScan140)downloadJson139(lastScan140,'scan-diagnostics.json');}
function coveragePanel140(r){
 const s=r.summary;
 return `<section class="card"><h3>Where each stock has data</h3><p>${h(r.note)}</p><div class="grid-4">${[['Stocks with prices / analysis',s.cash_symbols+' / '+s.technical_symbols],['Current / older price dates',s.current_cash_symbols+' / '+s.stale_cash_symbols],['Stocks in futures / volume register',s.futures_base_symbols+' / '+s.top5_symbols],['Stocks with prices but no analysis',s.cash_missing_in_engine.length]].map(([label,value])=>`<div class="kpi-box"><b>${h(label)}</b><p>${h(value)}</p></div>`).join('')}</div><p>Latest stock prices: ${fmtDate(s.latest_cash_date)} · Latest imported index prices: ${fmtDate(s.index.latest)}. Different source dates are not silently filled.</p><p>Signals with insufficient history: ${fmtInt(s.insufficient_signal_symbols)} (including stale symbols). Missing cash: Core36 ${s.core_missing_cash.length}; futures bases ${s.futures_missing_cash.length}; Top5 ${s.top5_missing_cash.length}; account bases ${s.account_missing_cash.length}.</p><label>Filter symbol or sector <input id="coverageSearch140" placeholder="e.g. TRG, MLCF, CEMENT" oninput="filterCoverage140()" /></label><button class="btn btn-secondary" onclick="downloadJson139(coverage140,'cross-module-coverage.json')">Download complete coverage report</button><p id="coverageCount140"></p><div id="coverageRows140"></div></section>`;
}
function filterCoverage140(){
 if(!coverage140)return;
 const q=(document.getElementById('coverageSearch140')?.value||'').trim().toUpperCase();
 const rows=coverage140.items.filter(x=>x.symbol.includes(q)||x.sector.toUpperCase().includes(q));
 document.getElementById('coverageCount140').textContent=`${rows.length} matching instruments / reference members. Dates show source coverage; missing does not mean zero price.`;
 document.getElementById('coverageRows140').innerHTML=smallTable(['Stock','Sector','Price records','Records analysed','History starts','Last price date','Freshness / signal','Futures rows / latest','Top5 rows / latest','Accounts / instruments','Reference lists','Decision evidence'],rows.map(x=>[h(x.symbol),h(x.sector),fmtInt(x.cash_rows),fmtInt(x.engine_bars),fmtDate(x.first_cash_date),fmtDate(x.latest_cash_date),h(x.freshness+' / '+x.signal),h(x.futures_rows+' / '+(x.latest_futures_date||'—')),h(x.top5_rows+' / '+(x.latest_top5_date||'—')),h(x.accounts.join(', ')+' / '+x.account_symbols.join(', ')),h(x.reference_lists.join(', ')),h(x.notes.join(' ')||'Structural plan passes; direction/scope/entry conditions still apply.')]));
 enhanceWorkspace();
}

// 1.3.11: direct, data-derived actions are primary; indicator jargon is optional.
function buildAutomatedAnalystCardHtml(an){
 const g=an.action_guide;
 if(!g)return `<section class="card"><h3>Analysis not ready</h3><p>Reload after deploying the matching server and interface. No action is invented when the explanation is unavailable.</p></section>`;
 const lat=an.latest||{}, ws=an.weekly_summary||{};
 const price=v=>v==null?'Not enough price history':fmtNum(v)+' PKR';
 const rows=[['Buy new shares',g.buy],['Sell shares you already own',g.sell_existing],['Open a short',g.short],['Take profit',g.take_profit],['Stop-loss / loss limit',g.stop_loss],['When NOT to buy',g.when_not_to_buy]];
 return `<section class="card" id="automatedAnalystCard"><h3>2. Stock analysis — what to do and when</h3><p>Based on imported prices through <b>${fmtDate(g.as_of)}</b>, not live quotes. Updates when new data are imported.</p><div class="filter-bar"><label>Stock <input type="text" id="analystTickerInput" value="${h(state.analyst.symbol)}" oninput="scheduleAnalyst139()" onkeydown="if(event.key==='Enter'){clearTimeout(analystTimer);runAutomatedAnalyst()}"/></label><div class="filter-group"><span>Quick select:</span>${buildQuickSelectBarHtml(state.analyst.symbol,'triggerAnalystForTicker')}</div><button class="btn btn-primary" onclick="runAutomatedAnalyst()">Refresh analysis</button><button class="btn btn-secondary" onclick="openTickerDeepDive('${h(an.symbol)}')">View price chart</button></div><p>Typing a recognised stock or choosing a quick-select button updates the analysis automatically. Refresh is only for retrying or rechecking the current selection.</p>${typeof previousSymbolLine1339==='function'?previousSymbolLine1339(an.symbol):''}<div class="grid-4"><div class="kpi-box"><b>${h(an.display_label||an.symbol)}</b><div class="kpi-value">${price(lat.close)}</div><p>Latest closing price</p></div><div class="kpi-box"><b>Latest-day change</b><div class="kpi-value ${pnlClass(lat.change_pct)}">${lat.change_pct==null?'Previous close missing':fmtPct(lat.change_pct,false)}</div></div><div class="kpi-box"><b>Last four completed weeks</b><div class="kpi-value ${pnlClass(ws.change_4w_pct)}">${ws.change_4w_pct==null?'Not enough completed weeks':fmtPct(ws.change_4w_pct,false)}</div><p>${ws.last_completed_week_end?'Through '+fmtDate(ws.last_completed_week_end):'No completed-week comparison'}</p></div><div class="kpi-box"><b>New trade now?</b><div class="kpi-value">${h(g.action)}</div><p>${h(g.reason)}</p></div></div><div class="action-list1311">${rows.map(([title,text])=>`<article><h4>${title}</h4><p>${h(text)}</p></article>`).join('')}</div><h3>Why the dashboard says this</h3><div class="grid-2">${g.steps.map(x=>`<article class="step-item"><h4>${h(x.title)}</h4><p>${h(x.detail)}</p></article>`).join('')}</div><details><summary>History, indicator votes and detailed calculations</summary><p><b>Daily price records:</b> ${fmtInt(g.history.records)} stored rows (not calendar days). <b>History starts:</b> ${fmtDate(g.history.starts)}. <b>Last price date:</b> ${fmtDate(g.history.ends)}.</p><p><b>Indicator votes:</b> ${h(g.score??'Not enough history')}. ${h(g.score_explanation)}</p><p>These describe the stored history, not a promise that every year has complete data. A vote can favour rising or falling prices while the entry is still rejected for risk.</p>${(an.step_by_step_analysis||[]).map(x=>`<article class="step-item"><h4>${h(x.step)}</h4><p>${h(x.detail)}</p></article>`).join('')}</details></section>`;
}
function scanAction1311(x){
 const codes=(x.reasons||[]).map(r=>r.code);
 if(codes.includes('STALE_DATA')||codes.includes('INSUFFICIENT_HISTORY')||codes.includes('ZERO_VOLUME'))return 'Wait for usable data';
 if(x.status!=='REJECTED' && !(x.reasons||[]).length)return 'Conditional '+(x.raw_signal==='SHORT SELL'?'short — broker approval required':'buy')+'; see price plan';
 return x.raw_signal==='SELL'||x.raw_signal==='SHORT SELL'?'No new trade; review existing holdings':'Wait — no new trade';
}
function scanReason1311(x){
 const reasons=(x.reasons||[]).map(r=>{
  if(r.code==='DIRECTION_FILTER')return 'Skipped by your selected buy/short filter, not because price data are missing.';
  if(r.code==='PLAN_DIRECTION')return 'The price plan points in the opposite direction to your selected filter.';
  if(r.code==='STALE_DATA')return 'This stock’s latest price is older than the latest imported market day.';
  if(r.code==='INSUFFICIENT_HISTORY')return 'Too few usable daily prices to support the required indicators.';
  if(r.code==='ZERO_VOLUME')return 'No positive trading volume was reported on its latest stored day.';
  if((r.reason||'').includes('Structural target offers'))return 'Potential gain is too small compared with possible loss. The rule needs at least 1.50 PKR potential gain for every 1 PKR at risk, before costs.';
  if((r.reason||'').includes('Invalid entry/stop'))return 'The entry price, loss limit and target do not form a usable trade. No substitute target was invented.';
  if((r.reason||'').includes('No opening-trade signal'))return 'There is no new buy or short entry. A sell warning concerns shares already owned.';
  return r.reason;
 }).filter(Boolean);
 return reasons.join(' ')||'Passed the selected filter and price/risk checks. Entry is conditional, not guaranteed.';
}
