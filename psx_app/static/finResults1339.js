/* 3-Year Financial Announcements (8th Records tab): ALL financial results
   announcements — quarterly, half-yearly, 9-month and annual — for the
   KSE-100 constituents (as of 1 Oct 2026, PSX Notice PSX/N-1128) plus 18
   blue-chip companies outside the index, announcement years 2024–2026.
   This REPLACES the 3-Year Dividend History tab (v1.3.74), which only showed
   dividend announcements. The Financials (dividends) tab is unchanged.
   Data: FINRESULTS_1339 in finResultsData1339.js (built-in, no API). */
const finResults1339={search:'',company:'',year:'',period:'',sort:'date',direction:'desc',page:1,detail:null};
function finResultsData1339(){return (typeof FINRESULTS_1339!=='undefined'&&Array.isArray(FINRESULTS_1339))?FINRESULTS_1339:[];}
function finResultsCompanies1339(){
 const seen=new Map();
 for(const r of finResultsData1339())if(!seen.has(r.symbol))seen.set(r.symbol,r.company);
 return [...seen.entries()].sort((a,b)=>a[0].localeCompare(b[0]));
}
function finResultsSet1339(key,value){finResults1339[key]=value;if(key!=='page')finResults1339.page=1;return renderFinResults1339(document.getElementById('viewContainer'));}
function finResultsSearch1339(input){finResults1339.search=input.value;finResults1339.page=1;renderFinResults1339(document.getElementById('viewContainer'));const next=document.getElementById('finresults-search1339');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function finResultsSort1339(key){const s=finResults1339;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=key==='date'?'desc':'asc';}s.page=1;return renderFinResults1339(document.getElementById('viewContainer'));}
function finResultsDetail1339(idx){finResults1339.detail=idx;return renderFinResults1339(document.getElementById('viewContainer'));}
function finResultsDetailClose1339(){finResults1339.detail=null;return renderFinResults1339(document.getElementById('viewContainer'));}
function finResultsNorm1339(v){return String(v||'').toLowerCase().replace(/\s+/g,'');}
function finResultsFiltered1339(){
 const s=finResults1339,q=finResultsNorm1339(s.search);
 let rows=finResultsData1339().filter(r=>(!s.company||r.symbol===s.company)&&(!s.year||r.announcement_date.slice(0,4)===s.year)&&(!s.period||(r.period_type||'')===s.period)&&(!q||finResultsNorm1339(r.symbol).includes(q)||finResultsNorm1339(r.company).includes(q)));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 const val=r=>key==='date'?r.announcement_date:key==='period'? (r.period_ended||''):key==='symbol'?r.symbol:key==='company'?r.company:key==='pbt'?r.pbt_mn:key==='pat'?r.pat_mn:key==='eps'?r.eps:key==='pe'?r.pe_ratio:r.announcement_date;
 rows=[...rows].sort((a,b)=>{const x=val(a),y=val(b);const c=(x==null?1:y==null?-1:typeof x==='number'?x-y:String(x).localeCompare(String(y)))*dir;return c||b.announcement_date.localeCompare(a.announcement_date)||a.symbol.localeCompare(b.symbol);});
 return rows;
}
function finResultsPctCell1339(v){
 if(v==null)return '—';
 return (Number.isInteger(v)?String(v):fmtNum(v))+'%';
}
function finResultsPeCell1339(r){
 if(r.pe_ratio==null)return 'Not available';
 return fmtNum(r.pe_ratio);
}
function finResultsPriceCell1339(r){
 if(r.pe_close==null)return 'Not available';
 return `${fmtNum(r.pe_close)}<br><small class="muted">${h(fmtDate(r.pe_close_date))}</small>`;
}
function finResultsBasisCell1339(r){
 return r.basis==null?'Not specified':h(r.basis);
}
function finResultsPeriodCell1339(r){
 return r.period_type==null?'Not available':h(r.period_type);
}
function finResultsEndedCell1339(r){
 return r.period_ended==null?'Not available':h(fmtDate(r.period_ended));
}
function finResultsHeadsHtml1339(s){
 const sortHead=(key,label)=>`<th aria-sort="${s.sort===key?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="finResultsSort1339('${key}')">${h(label)}${s.sort===key?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`;
 return sortHead('symbol','Symbol')+'<th>Company</th><th>Period</th>'+sortHead('period','Period Ended')+'<th>Basis</th>'+sortHead('pbt','PBT (Rs mn)')+sortHead('pat','PAT (Rs mn)')+sortHead('eps','EPS (Rs)')+sortHead('pe','P/E')+'<th class="num">Price</th><th class="num">Cash Div %</th><th class="num">Bonus %</th><th class="num">Right %</th><th class="num">Revenue (Rs mn)</th><th class="num">Gross Profit (Rs mn)</th><th class="num">Operating Profit (Rs mn)</th>'+sortHead('date','Announced');
}
function finResultsRowHtml1339(r,idx){
 return `<tr><td><button class="text-button" onclick="finResultsDetail1339(${idx})"><b>${h(r.symbol)}</b></button></td><td><button class="text-button" onclick="finResultsDetail1339(${idx})">${h(r.company)}</button></td><td>${finResultsPeriodCell1339(r)}</td><td>${finResultsEndedCell1339(r)}</td><td>${finResultsBasisCell1339(r)}</td><td class="num">${r.pbt_mn==null?'Not available':fmtNum(r.pbt_mn)}</td><td class="num">${r.pat_mn==null?'Not available':fmtNum(r.pat_mn)}</td><td class="num">${r.eps==null?'Not available':fmtNum(r.eps)}</td><td class="num">${finResultsPeCell1339(r)}</td><td class="num">${finResultsPriceCell1339(r)}</td><td class="num">${finResultsPctCell1339(r.cash_pct)}</td><td class="num">${finResultsPctCell1339(r.bonus_pct)}</td><td class="num">${finResultsPctCell1339(r.right_pct)}</td><td class="num">Not available</td><td class="num">Not available</td><td class="num">Not available</td><td>${h(fmtDate(r.announcement_date))}</td></tr>`;
}
function finResultsDetailHtml1339(d){
 const rows=[
  ['Symbol',`<b>${h(d.symbol)}</b>`],['Company',h(d.company)],
  ['Period',finResultsPeriodCell1339(d)],['Period Ended',finResultsEndedCell1339(d)],
  ['Basis',finResultsBasisCell1339(d)],
  ['Profit Before Tax',d.pbt_mn==null?'Not available':'Rs. '+fmtNum(d.pbt_mn)+' mn'],
  ['Profit After Tax',d.pat_mn==null?'Not available':'Rs. '+fmtNum(d.pat_mn)+' mn'],
  ['EPS',d.eps==null?'Not available':'Rs. '+fmtNum(d.eps)],
  ['P/E',d.pe_ratio==null?'Not available':fmtNum(d.pe_ratio)+' (price Rs. '+fmtNum(d.pe_close)+' on '+h(fmtDate(d.pe_close_date))+')'],
  ['Price (announcement close)',d.pe_close==null?'Not available':`Rs. ${fmtNum(d.pe_close)} (${h(fmtDate(d.pe_close_date))})`],
  ['Cash Dividend',d.cash_pct==null?'—':finResultsPctCell1339(d.cash_pct)+(d.div_type?' ('+h(d.div_type)+')':'')],
  ['Bonus',d.bonus_pct==null?'—':finResultsPctCell1339(d.bonus_pct)],
  ['Right',d.right_pct==null?'—':finResultsPctCell1339(d.right_pct)],
  ['Revenue','Not available'],['Gross Profit','Not available'],['Operating Profit','Not available'],
  ['Announced',h(fmtDate(d.announcement_date))],
  ['Source',h(d.source)],['Verification Status',h(d.status)],
  ['Note',h(d.note||'')],
 ].map(([k,v])=>`<tr><th>${h(k)}</th><td>${v}</td></tr>`).join('');
 return `<section class="card"><div class="card-header"><h3>Results detail: ${h(d.symbol)} — ${h(d.company)}</h3><button class="btn btn-secondary" onclick="finResultsDetailClose1339()">Close</button></div><div class="table-wrap" tabindex="0" role="region" aria-label="Results detail"><table class="data-table"><tbody>${rows}</tbody></table></div></section>`;
}
function renderFinResults1339(container){
 const s=finResults1339,all=finResultsData1339();
 const rows=finResultsFiltered1339(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
 const companies=finResultsCompanies1339();
 const byYear={};for(const r of all)byYear[r.announcement_date.slice(0,4)]=(byYear[r.announcement_date.slice(0,4)]||0)+1;
 const byPeriod={};for(const r of all)byPeriod[r.period_type||'Not available']=(byPeriod[r.period_type||'Not available']||0)+1;
 const withDiv=all.filter(r=>r.cash_pct!=null||r.bonus_pct!=null||r.right_pct!=null).length;
 const withPe=all.filter(r=>r.pe_ratio!=null).length;
 const companyOptions=['<option value="">All companies</option>'].concat(companies.map(([sym,name])=>`<option value="${h(sym)}"${s.company===sym?' selected':''}>${h(sym)} — ${h(name)}</option>`)).join('');
 const yearOptions=['<option value="">All years</option>'].concat(['2024','2025','2026'].map(y=>`<option value="${y}"${s.year===y?' selected':''}>${y}</option>`)).join('');
 const periodOptions=['<option value="">All periods</option>'].concat(['Q1','Q2','Q3','HY','9M','Annual'].map(p=>`<option value="${p}"${s.period===p?' selected':''}>${p}</option>`)).join('');
 const heads=finResultsHeadsHtml1339(s);
 const d=(s.detail!=null&&all[s.detail])?all[s.detail]:null;
 const detailHtml=!d?'':finResultsDetailHtml1339(d);
 const pageRows=rows.slice((page-1)*50,page*50);
 const body=pageRows.map(r=>finResultsRowHtml1339(r,all.indexOf(r))).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>3-Year Financial Announcements</h3><span>${fmtInt(all.length)} announcements · ${fmtInt(companies.length)} companies</span></div><p class="muted">Every financial results announcement — quarterly, half-yearly, 9-month and annual — for the KSE-100 constituents as of 1 Oct 2026 (PSX Notice PSX/N-1128, 15 Sep 2026) plus 18 blue-chip companies outside the index, announcement years 2024–2026: ${fmtInt(all.length)} announcements across ${fmtInt(companies.length)} companies — ${fmtInt(byYear['2024']||0)} in 2024, ${fmtInt(byYear['2025']||0)} in 2025, ${fmtInt(byYear['2026']||0)} in 2026. Periods: Annual ${fmtInt(byPeriod['Annual']||0)}, Half Year ${fmtInt(byPeriod['HY']||0)}, 9 Months ${fmtInt(byPeriod['9M']||0)}, Q1 ${fmtInt(byPeriod['Q1']||0)}. ${fmtInt(withDiv)} announcements carry a dividend, bonus or right; the other ${fmtInt(all.length-withDiv)} announce results with no payout. Year is the announcement year. PBT/PAT are Rs million and EPS is Rs per share, as printed on the PSX announcement sheet. P/E is the dashboard's own close on the last stored session on or before the announcement date (within 30 days) divided by EPS — shown for ${fmtInt(withPe)} announcements; it is not shown where EPS is zero or negative (a loss). Revenue, Gross Profit and Operating Profit are NOT on the announcement sheet — they are in each company's full quarterly/annual accounts filed with PSX and are not collected here, so they show as Not available. Basis is Consolidated/Unconsolidated as printed, or Not specified where the sheet leaves it blank. Results announced on 4 unread PSX announcement sheets (2024-12-09, 2024-12-17, 2026-12-01, 2026-12-02) are missing from this table. Pick a company below, or search, to see its announcements.</p><div class="si-search1336"><label>Company <select aria-label="Filter by company" onchange="finResultsSet1339('company',this.value)">${companyOptions}</select></label><label>Search symbol or company <input id="finresults-search1339" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="finResultsSearch1339(this)"></label><label>Year <select aria-label="Filter by year" onchange="finResultsSet1339('year',this.value)">${yearOptions}</select></label><label>Period <select aria-label="Filter by period" onchange="finResultsSet1339('period',this.value)">${periodOptions}</select></label></div>${detailHtml}<div class="table-wrap" tabindex="0" role="region" aria-label="3-year financial announcements"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="17">No announcements match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'announcement','announcements')}</span>`:`<button class="btn btn-secondary" onclick="finResultsSet1339('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'announcement','announcements')}</span><button class="btn btn-secondary" onclick="finResultsSet1339('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div></section>`;enhanceWorkspace();
}
