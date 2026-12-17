/* Rights & Bonus Issues (v1.3.141, Muhammad 17 Dec 2026): rights and
   bonus share issues announced 2024-2026, researched from PSX
   Announcement Sheets/filings. GCIL's 20.40% rights issue showed
   neither Financials (cash dividends only) nor 3-Year Financial
   Announcements (results only) covers these. Data baked in
   rightsBonusData13141.js. */
const rightsBonus13141={search:'',type:'ALL',year:'',page:1};
function rightsBonusData13141(){return (typeof RIGHTS_BONUS_13141!=='undefined'&&Array.isArray(RIGHTS_BONUS_13141))?RIGHTS_BONUS_13141:[];}
function rightsBonusSet13141(key,value){rightsBonus13141[key]=value;if(key!=='page')rightsBonus13141.page=1;return renderRightsBonus13141(document.getElementById('viewContainer'));}
function rightsBonusSearch13141(input){rightsBonus13141.search=input.value;rightsBonus13141.page=1;renderRightsBonus13141(document.getElementById('viewContainer'));const next=document.getElementById('rightsbonus-search13141');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function renderRightsBonus13141(container){
 const s=rightsBonus13141,all=rightsBonusData13141();
 const today=dividendsToday1339();
 const years=[...new Set(all.map(r=>String(r.announced_date||'').slice(0,4)).filter(Boolean))].sort().reverse();
 const q=s.search.trim().toLowerCase();
 const rows=all.filter(r=>(s.type==='ALL'||r.type===s.type)&&(!s.year||String(r.announced_date||'').slice(0,4)===s.year)&&(!q||[r.symbol,r.company].some(v=>String(v||'').toLowerCase().includes(q))))
  .sort((a,b)=>String(b.announced_date||'').localeCompare(String(a.announced_date||''))||String(a.symbol).localeCompare(String(b.symbol)));
 const per=50,pages=Math.max(1,Math.ceil(rows.length/per)),page=Math.min(s.page,pages);s.page=page;
 const counts={Rights:all.filter(r=>r.type==='Rights').length,Bonus:all.filter(r=>r.type==='Bonus').length};
 const heads=['Symbol','Company','Type','Ratio / %','Issue Price (Rs)','Announced','Entitlement / Ex-Date','Book Closure','Purpose']
  .map((n,i)=>`<th${i===4?' class="num"':''}>${h(n)}</th>`).join('');
 const body=rows.slice((page-1)*per,page*per).map(r=>{
  const upcoming=r.entitlement_date&&String(r.entitlement_date)>today;
  const ratio=[r.ratio_pct,r.ratio_text].filter(Boolean).join(' · ')||'Not available';
  return `<tr><td><b>${h(r.symbol)}</b></td><td>${h(r.company||'Not available')}</td><td><span class="badge ${r.type==='Rights'?'badge-amber':'badge-green'}">${h(r.type)}</span></td><td>${h(ratio)}</td><td class="num">${r.issue_price_rs==null?'Not available':fmtNum(r.issue_price_rs)}</td><td>${r.announced_date?h(fmtDate(r.announced_date)):'Not available'}</td><td>${r.entitlement_date?h(fmtDate(r.entitlement_date))+(upcoming?' <span class="badge badge-amber">Upcoming</span>':''):'Not available'}</td><td>${h(r.book_closure||'Not available')}</td><td><small>${h(r.purpose||'Not available')}</small></td></tr>`;
 }).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>Rights &amp; Bonus Issues</h3><span>${fmtInt(all.length)} issues · ${fmtInt(counts.Rights)} Rights · ${fmtInt(counts.Bonus)} Bonus · announced 2024 – 17 Dec 2026</span></div>
<div class="si-search1336 records-filters1379"><label>Search symbol or company <input id="rightsbonus-search13141" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="rightsBonusSearch13141(this)"></label><label>Type <select aria-label="Filter by type" onchange="rightsBonusSet13141('type',this.value)">${['ALL','Rights','Bonus'].map(t=>`<option value="${t}" ${s.type===t?'selected':''}>${t==='ALL'?'All':t}</option>`).join('')}</select></label><label>Year <select aria-label="Filter by year" onchange="rightsBonusSet13141('year',this.value)"><option value="" ${!s.year?'selected':''}>All years</option>${years.map(y=>`<option value="${y}" ${s.year===y?'selected':''}>${y}</option>`).join('')}</select></label></div>
<div class="table-wrap" tabindex="0" role="region" aria-label="Rights and bonus issues"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="9">No rights or bonus issues match these filters.</td></tr>'}</tbody></table></div>
<div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'issue')}</span>`:`<button class="btn btn-secondary" onclick="rightsBonusSet13141('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching issues</span><button class="btn btn-secondary" onclick="rightsBonusSet13141('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div>
<p class="panels-note1321">Rights and bonus share issues announced from 2024 to 17 Dec 2026, from PSX Announcement Sheets and company filings. The 11 and 15 Dec 2026 Announcement Sheets were not published when checked, so an issue announced only on those sheets may be missing. Missing details show Not available.</p></section>`;
 enhanceWorkspace();
}
