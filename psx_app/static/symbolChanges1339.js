const symbolChanges1339={search:'',year:'',sort:'date',direction:'desc',page:1,chain:null};
/* Previous-symbol helpers: shared by the Explorer company cards, Quick View and Technical Analysis. */
function symbolChangesToday1339(override){
 if(override)return override;
 const d=new Date();
 return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
}
function symbolChangesData1339(){return (typeof SYMBOL_CHANGES_1339!=='undefined'&&Array.isArray(SYMBOL_CHANGES_1339))?SYMBOL_CHANGES_1339:[];}
/* Walk a change chain forward to the latest current symbol, following only changes already in effect on `today` (client date). Returns the input unchanged when there is no chain. */
function resolveCurrentSymbol(sym, today){
 const data=symbolChangesData1339();if(!sym)return sym||'';
 let cur=String(sym).trim().toUpperCase();if(!data.length)return cur;
 const now=symbolChangesToday1339(today);
 const byOld={};for(const r of data)byOld[String(r.old).toUpperCase()]=r;
 const seen=new Set();
 while(byOld[cur]&&!seen.has(cur)){const step=byOld[cur];if(step.date>now)break;seen.add(cur);cur=String(step.nw).toUpperCase();}
 return cur;
}
/* Immediate previous step (already in effect) or upcoming next step (effective in the future) for a symbol, or null. Upcoming wins when present, so LOTCHEM shows "Will become NOVENTRA" until 30 Nov 2026. */
function previousSymbolInfo(sym, today){
 const data=symbolChangesData1339();if(!sym||!data.length)return null;
 const cur=String(sym).trim().toUpperCase(), now=symbolChangesToday1339(today);
 const incoming=data.filter(r=>String(r.nw).toUpperCase()===cur&&r.date<=now).sort((a,b)=>b.date.localeCompare(a.date));
 const outgoing=data.filter(r=>String(r.old).toUpperCase()===cur&&r.date>now).sort((a,b)=>a.date.localeCompare(b.date));
 if(outgoing.length)return {kind:'upcoming',symbol:outgoing[0].nw,date:outgoing[0].date};
 if(incoming.length)return {kind:'previous',symbol:incoming[0].old,date:incoming[0].date};
 return null;
}
function previousSymbolLine1339(sym, today){
 const info=previousSymbolInfo(sym, today);if(!info)return '';
 const label=info.kind==='upcoming'
  ?`Will become ${info.symbol} on ${fmtDate(info.date)}`
  :`Previously traded as ${info.symbol} (until ${fmtDate(info.date)})`;
 return `<p class="muted previous-symbol1339"><button class="text-button" onclick="openSymbolChain1339('${h(sym)}')" title="See the full symbol change history in Records">${h(label)}</button></p>`;
}
/* Old company-name / old-symbol search: "Attock Cement" or "ACPL" -> FALCON. */
function aliasSearch1339(query){
 const q=String(query||'').toLowerCase().replace(/[^a-z0-9]/g,'');if(q.length<3)return [];
 const out=[],seen=new Set();
 for(const r of symbolChangesData1339()){
  const norm=s=>String(s||'').toLowerCase().replace(/[^a-z0-9]/g,'');
  if(norm(r.old)===q||(q.length>=6&&(norm(r.oldCompany).includes(q)||norm(r.newCompany).includes(q)))){
   const current=resolveCurrentSymbol(r.nw);
   if(!seen.has(current)){seen.add(current);out.push({old:r.old,current,oldCompany:r.oldCompany,newCompany:r.newCompany,date:r.date});}
  }
 }
 return out;
}
/* Banner from API alias_info: renamed mention + real previous-data range. */
function aliasBanner1339(info){
 if(!info||!info.eras||info.eras.length<2)return '';
 const fmt=d=>d?fmtDate(d):'N/A';
 const parts=info.eras.map(e=>`${e.company||e.symbol} (${e.symbol}): ${e.records?fmt(e.first_record)+' – '+fmt(e.last_record):'no stored records'}`);
 const step=info.steps&&info.steps[info.steps.length-1];
 const head=step?`Name changed: ${step.old_company||step.old} (${step.old}) → ${step.new_company||step.new} (${step.new}) effective ${fmt(step.date)}. `:'';
 return `<p class="muted previous-symbol1339"><button class="text-button" onclick="openSymbolChain1339('${h(info.current)}')" title="See the full symbol change history in Records">${h(head+'Data shown together — '+parts.join(' · '))}</button></p>`;
}
function openSymbolChain1339(sym){
 if(typeof records1339==='undefined'||typeof switchView!=='function')return;
 records1339.tab='symbolchanges';symbolChanges1339.chain=sym;symbolChanges1339.search='';symbolChanges1339.year='';symbolChanges1339.page=1;
 switchView('records');
}
function symbolSet1339(key,value){symbolChanges1339[key]=value;if(key!=='page')symbolChanges1339.page=1;return renderSymbolChanges1339(document.getElementById('viewContainer'));}
function symbolSearch1339(input){symbolChanges1339.search=input.value;symbolChanges1339.page=1;renderSymbolChanges1339(document.getElementById('viewContainer'));const next=document.getElementById('symbol-search1339');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function symbolSort1339(key){const s=symbolChanges1339;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=key==='date'?'desc':'asc';}s.page=1;return renderSymbolChanges1339(document.getElementById('viewContainer'));}
function symbolChain1339(sym){symbolChanges1339.chain=sym;return renderSymbolChanges1339(document.getElementById('viewContainer'));}
function symbolChainClose1339(){symbolChanges1339.chain=null;return renderSymbolChanges1339(document.getElementById('viewContainer'));}
function symbolChainSteps1339(sym){
 const byOld={},byNew={};for(const r of SYMBOL_CHANGES_1339){byOld[r.old]=r;byNew[r.nw]=r;}
 let start=byOld[sym]||byNew[sym];if(!start)return [];
 const steps=[start];let cur=start;
 while(byNew[cur.old]){cur=byNew[cur.old];if(steps.includes(cur))break;steps.unshift(cur);}
 cur=start;
 while(byOld[cur.nw]){cur=byOld[cur.nw];if(steps.includes(cur))break;steps.push(cur);}
 return steps.sort((a,b)=>a.date.localeCompare(b.date));
}
function symbolFiltered1339(){
 const s=symbolChanges1339,q=s.search.trim().toLowerCase();
 let rows=SYMBOL_CHANGES_1339.filter(r=>(!s.year||r.date.slice(0,4)===s.year)&&(!q||[r.old,r.nw,r.oldCompany,r.newCompany].some(v=>String(v).toLowerCase().includes(q))));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 rows=[...rows].sort((a,b)=>{let x=key==='date'?a.date:key==='old'?a.old:a.nw,y=key==='date'?b.date:key==='old'?b.old:b.nw;return String(x).localeCompare(String(y))*dir||b.date.localeCompare(a.date);});
 return rows;
}
function renderSymbolChanges1339(container){
 const s=symbolChanges1339,all=SYMBOL_CHANGES_1339;
 const today=symbolChangesToday1339();
 const official=all.filter(r=>r.status==='Official').length,archive=all.length-official;
 const rows=symbolFiltered1339(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
 const years=[...new Set(all.map(r=>r.date.slice(0,4)))].sort().reverse();
 const yearOptions=['<option value="">All years</option>'].concat(years.map(y=>`<option value="${y}"${s.year===y?' selected':''}>${y}</option>`)).join('');
 const heads=[['old','Old Symbol'],['nw','New Symbol'],['date','Effective Date']].map(([key,label])=>`<th aria-sort="${s.sort===key?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="symbolSort1339('${key}')">${h(label)}${s.sort===key?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`).join('');
 const chain=s.chain?symbolChainSteps1339(s.chain):[];
 const chainTitle=chain.length?chain.map(r=>r.old).concat(chain[chain.length-1].nw).join(' → '):s.chain;
 const chainHtml=!s.chain?'':`<section class="card"><div class="card-header"><h3>Symbol history: ${h(chainTitle)}</h3><button class="btn btn-secondary" onclick="symbolChainClose1339()">Close</button></div><div class="table-wrap" tabindex="0" role="region" aria-label="Symbol change history"><table class="data-table"><thead><tr><th>Effective Date</th><th>Old Symbol</th><th>New Symbol</th><th>Old Company Name</th><th>New Company Name</th><th>Verification Status</th></tr></thead><tbody>${chain.map(r=>`<tr><td>${h(fmtDate(r.date))}${r.date>today?' <span class="badge badge-amber">Upcoming</span>':''}</td><td><b>${h(r.old)}</b></td><td><b>${h(r.nw)}</b></td><td>${h(r.oldCompany)}</td><td>${h(r.newCompany)}</td><td>${h(r.status)}</td></tr>`).join('')||`<tr><td colspan="6">No symbol changes found for ${h(s.chain)}.</td></tr>`}</tbody></table></div></section>`;
 const body=rows.slice((page-1)*50,page*50).map(r=>`<tr><td><button class="text-button" onclick="symbolChain1339('${h(r.old)}')"><b>${h(r.old)}</b></button></td><td><button class="text-button" onclick="symbolChain1339('${h(r.nw)}')"><b>${h(r.nw)}</b></button></td><td>${h(fmtDate(r.date))}${r.date>today?' <span class="badge badge-amber">Upcoming</span>':''}</td><td><button class="text-button" onclick="symbolChain1339('${h(r.old)}')">${h(r.oldCompany)}</button></td><td><button class="text-button" onclick="symbolChain1339('${h(r.nw)}')">${h(r.newCompany)}</button></td><td>${h(r.source)}</td><td>${h(r.status)}</td></tr>`).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>Company Name &amp; Symbol Changes</h3><span>${fmtInt(all.length)} changes · ${fmtInt(official)} Official · ${fmtInt(archive)} Archive-only</span></div><p class="muted">Covers 2004–2026. Verification Status distinguishes official confirmation from archive-only information. No symbol changes found in the available historical records for 2001–2003.</p><div class="si-search1336"><label>Search symbol or company <input id="symbol-search1339" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="symbolSearch1339(this)"></label><label>Year <select aria-label="Filter by year" onchange="symbolSet1339('year',this.value)">${yearOptions}</select></label></div>${chainHtml}<div class="table-wrap" tabindex="0" role="region" aria-label="Company name and symbol changes"><table class="data-table"><thead><tr>${heads}<th>Old Company Name</th><th>New Company Name</th><th>Source</th><th>Verification Status</th></tr></thead><tbody>${body||'<tr><td colspan="7">No symbol changes match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'change','changes')}</span>`:`<button class="btn btn-secondary" onclick="symbolSet1339('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'change','changes')}</span><button class="btn btn-secondary" onclick="symbolSet1339('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div></section>`;enhanceWorkspace();
}
