const records1339={tab:'highs',date:'',sort:'symbol',direction:'asc',pages:{}};
/* v1.3.177 speed: big Records data files (~2.4MB) load only when a tab
   needing them opens, not at dashboard startup (mobile LCP/TBT). */
const recordsDataFiles13177={financials:'/dividendsData1339.js?v=1.3.177',upcoming:'/dividendsData1339.js?v=1.3.177',finresults:'/finResultsData1339.js?v=1.3.177',announcementxd:'/announcementXdData13161.js?v=1.3.177'};
const recordsDataLoaded13177={};
function recordsLoadData13177(tab){const src=recordsDataFiles13177[tab];if(!src)return Promise.resolve();if(!recordsDataLoaded13177[src])recordsDataLoaded13177[src]=new Promise((resolve,reject)=>{const el=document.createElement('script');el.src=src;el.onload=resolve;el.onerror=()=>{delete recordsDataLoaded13177[src];reject(new Error('Records data failed to load'));};document.head.appendChild(el);});return recordsDataLoaded13177[src];}

/* v1.3.202 announcement check freshness stamp. One fetch per page load
   when Records first opens, no polling. Re-run link opens GitHub Actions
   workflow page; Muhammad runs it from his own signed-in session. */
const announcementCheck13202={loaded:false,data:null};
function announcementCheckLine13202(){
 const d=announcementCheck13202.data;
 const url=(d&&d.workflow_url)||'https://github.com/mapkse-glitch/psx-trading-intelligence/actions/workflows/daily-announcement-check.yml';
 let colour='#f5a623',label='Announcement check: last succeeded N/A';
 if(d){
  const when=d.last_success_pkt||'N/A';
  const added=(d.added_total===0)?'nothing new':(d.added_total!=null?d.added_total+' new rows':'');
  if(d.state==='fresh'){colour='#03D815';label='Announcement check: last succeeded '+when+(added?' · '+added:'');}
  else if(d.state==='stale'){colour='#F63131';label='Announcement check STALE: expected weekday run missing · last succeeded '+when;}
  else if(d.state==='failed'){colour='#F63131';label='Announcement check FAILED: last run failed · last succeeded '+when;}
  else if(d.state==='awaiting'){colour='#f5a623';label='Announcement check: awaiting today\u2019s run (can fire late) · last succeeded '+when;}
 }
 return `<div id="announcementCheck13202" role="status" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:6px 2px 10px;font-size:.82rem"><span style="width:9px;height:9px;border-radius:50%;background:${colour};flex:none"></span><span>${h(label)}</span><span class="muted">Mon–Fri 5:15 + 6:35 PM PKT</span><a href="${h(url)}" target="_blank" rel="noopener noreferrer">Re-run check</a></div>`;
}
function announcementCheckLoad13202(){
 if(announcementCheck13202.loaded)return;announcementCheck13202.loaded=true;
 fetch('/api/v139/records/announcement-check-status').then(r=>r.json()).then(d=>{
  announcementCheck13202.data=d;
  const el=document.getElementById('announcementCheck13202');
  if(el)el.outerHTML=announcementCheckLine13202();
 }).catch(()=>{});
}

function recordsTabs1339(){announcementCheckLoad13202();return announcementCheckLine13202()+`<div class="subtabs" role="group" aria-label="Records pages">${[['highs','List of New High'],['caps','Upper Cap & Lower Cap'],['topvolumes','Top Symbol Volumes'],['companyrecords','Alphabetical Company Records'],['symbolchanges','Company Name & Symbol Changes'],['sharesplits','Split Shares'],['financials','Financials'],['rightsbonus','Rights & Bonus Issues'],['upcoming','Upcoming Schedule'],['finresults','3-Year Financial Announcements'],['announcementxd','Announcement & XD Dates'],['ipos','PSX IPOs'],['broker2027','2027 Broker Strategies']].map(([id,name])=>`<button class="subtab-btn ${records1339.tab===id?'active':''}" aria-pressed="${records1339.tab===id}" onclick="recordsSet1339('tab','${id}')">${h(name)}</button>`).join('')}</div>`;}
function recordsSet1339(k,v){records1339[k]=v;if(k!=='pages')records1339.pages={};return renderRecords1339(document.getElementById('viewContainer'));}
function recordsSort1339(k){const s=records1339;if(s.sort===k)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=k;s.direction='asc';}s.pages={};return renderRecords1339(document.getElementById('viewContainer'));}
function recordsPage1339(type,page){records1339.pages[type]=page;return renderRecords1339(document.getElementById('viewContainer'));}
function recordsHighTable1339(type,data){const s=records1339,fields=[['symbol','Symbol'],['price','Current / Record High Price'],['previous','Previous High Price'],['record_type','Record Type'],['date','Date']];
 const heads=fields.map(([k,n])=>`<th${k==='price'||k==='previous'?' class="num"':''} aria-sort="${s.sort===k?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="recordsSort1339('${k}')">${h(n)}${s.sort===k?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`).join('');
 const all=(data?.rows||[]).filter(x=>x.record_type===type).sort((a,b)=>{let x=a[s.sort],y=b[s.sort];return (x==null?1:y==null?-1:typeof x==='number'?x-y:String(x).localeCompare(String(y)))*(s.direction==='asc'?1:-1)||a.symbol.localeCompare(b.symbol)}),pages=Math.max(1,Math.ceil(all.length/50)),page=Math.min(s.pages[type]||1,pages);s.pages[type]=page;
 const rows=all.slice((page-1)*50,page*50).map(x=>`<tr><td>${h(x.symbol)}</td><td class="num">${fmtNum(x.price)}</td><td class="num">${fmtNum(x.previous)}</td><td>${h(x.record_type)}</td><td>${h(fmtDate(x.date))}</td></tr>`).join('');
 return `<section class="card"><div class="card-header"><h3>${h(type)}</h3><span>${fmtInt(all.length)} ${plural1339(all.length,'record')}</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="${h(type)}"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${rows||'<tr><td colspan="5">No new records available for this date.</td></tr>'}</tbody></table></div>${pages<=1?'':`<div class="daily-pages1331"><button class="btn btn-secondary" onclick="recordsPage1339('${type}',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages}</span><button class="btn btn-secondary" onclick="recordsPage1339('${type}',${page+1})" ${page>=pages?'disabled':''}>Next</button></div>`}</section>`;
}
function recordsCapTable1339(title,rows,coverage,status){const known=Number(coverage?.checked||0),total=Number(coverage?.total||0); const count=status==='OK'&&known?`${fmtInt(rows.length)} ${plural1339(rows.length,'record')}`:'N/A'; const empty=status!=='OK'?'No imported trading data for this date.':!known?'Cannot calculate limits for this date.':'No eligible touches available for this date.';return `<section class="card"><div class="card-header"><h3>${h(title)}</h3><span>${count}</span></div><p class="muted">Estimated limits · ${fmtInt(known)} of ${fmtInt(total)} symbols checked</p><div class="table-wrap" tabindex="0" role="region" aria-label="${h(title)}"><table class="data-table"><thead><tr><th>Symbol</th><th>Company Name</th><th class="num">Estimated cap rate</th></tr></thead><tbody>${rows.map(x=>`<tr><td>${h(x.symbol)}</td><td>${h(x.company||'N/A')}</td><td class="num">${fmtNum(x.rate)}</td></tr>`).join('')||`<tr><td colspan="3">${h(empty)}</td></tr>`}</tbody></table></div></section>`;}
async function renderRecords1339(container){
 const s=records1339;if(s.tab==='topvolumes'||s.tab==='companyrecords'||s.tab==='symbolchanges'||s.tab==='sharesplits'||s.tab==='financials'||s.tab==='rightsbonus'||s.tab==='upcoming'||s.tab==='finresults'||s.tab==='announcementxd'||s.tab==='ipos'||s.tab==='broker2027'){container.innerHTML=recordsTabs1339()+(typeof skeleton139==='function'?skeleton139('Loading records…'):'<section class="card" role="status">Loading records…</section>');await recordsLoadData13177(s.tab);return s.tab==='broker2027'?renderBroker2027_13185(container):s.tab==='ipos'?renderIpos13180(container):s.tab==='topvolumes'?renderTopVolume1339(container):s.tab==='companyrecords'?renderCompanyRecords1339(container):s.tab==='sharesplits'?renderShareSplits1339(container):s.tab==='financials'?renderDividends1339(container):s.tab==='rightsbonus'?renderRightsBonus13141(container):s.tab==='upcoming'?renderUpcomingSchedule13142(container):s.tab==='finresults'?renderFinResults1339(container):s.tab==='announcementxd'?renderAnnouncementXd13161(container):renderSymbolChanges1339(container);}
 const ticket=beginViewRender(container),tab=s.tab;container.setAttribute('aria-busy','true');
 container.innerHTML=recordsTabs1339()+(typeof skeleton139==='function'?skeleton139('Loading records…'):'<section class="card" role="status">Loading records…</section>');
 try{const meta=await panelGet1322('/api/v139/market/meta');if(!currentViewRender(container,ticket)||state.currentView!=='records'||s.tab!==tab)return;if(!s.date)s.date=meta.dates[0]||'';
 const date=s.date,endpoint=tab==='highs'?'new-highs':'estimated-caps';const data=date?await panelGet1322('/api/v139/records/'+endpoint+'?'+new URLSearchParams({date})):null;
 if(!currentViewRender(container,ticket)||state.currentView!=='records'||s.tab!==tab||s.date!==date)return;
 const filter=`<section class="card filter-bar"><label>Date <input type="date" value="${h(date)}" onchange="recordsSet1339('date',this.value)"></label></section>`;
 let body=tab==='highs'?recordsHighTable1339('New All-Time High',data)+recordsHighTable1339('New Closing High',data):`<div class="grid-2">${recordsCapTable1339('Upper lock reached',data?.upper||[],data?.coverage?.upper,data?.status)}${recordsCapTable1339('Lower lock reached',data?.lower||[],data?.coverage?.lower,data?.status)}</div>`;
 container.innerHTML=recordsTabs1339()+filter+body;enhanceWorkspace();
 }catch(e){if(currentViewRender(container,ticket))container.innerHTML=recordsTabs1339()+`<section class="card" role="alert"><h3>Records unavailable</h3><p>${h(e.message)}</p><button class="btn btn-secondary" onclick="renderRecords1339(document.getElementById('viewContainer'))">Retry</button></section>`;}
 finally{if(currentViewRender(container,ticket))container.removeAttribute('aria-busy');}
}
