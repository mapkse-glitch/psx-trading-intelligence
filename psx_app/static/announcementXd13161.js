/* Announcement & XD Dates (v1.3.161, Muhammad 18 Dec 2026): last Records
   tab, after 3-Year Financial Announcements. Last 3 years of financial
   announcements with announcement date and XD (ex-date) where the
   announcement carried a cash dividend. Company + Period filters only
   (no year filter). Data baked in announcementXdData13161.js. */
const announcementXd13161={company:'',period:'ALL',page:1};
function announcementXdData13161(){return (window.__DB_AXD&&window.__DB_AXD.length)?window.__DB_AXD:((typeof ANNOUNCEMENT_XD_13161!=='undefined'&&Array.isArray(ANNOUNCEMENT_XD_13161))?ANNOUNCEMENT_XD_13161:[]);}
function announcementXdSet13161(key,value){announcementXd13161[key]=value;if(key!=='page')announcementXd13161.page=1;return renderAnnouncementXd13161(document.getElementById('viewContainer'));}
function announcementXdSearch13161(input){announcementXd13161.company=input.value;announcementXd13161.page=1;renderAnnouncementXd13161(document.getElementById('viewContainer'));const next=document.getElementById('announcementxd-company13161');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function renderAnnouncementXd13161(container){
 const s=announcementXd13161,all=announcementXdData13161();
 const q=s.company.trim().toLowerCase();
 const rows=all.filter(r=>(s.period==='ALL'||r.period===s.period)&&(!q||[r.symbol,r.company].some(v=>String(v||'').toLowerCase().includes(q))))
  .sort((a,b)=>String(b.announcement_date||'').localeCompare(String(a.announcement_date||''))||String(a.symbol).localeCompare(String(b.symbol)));
 const per=50,pages=Math.max(1,Math.ceil(rows.length/per)),page=Math.min(s.page,pages);s.page=page;
 const periods=['ALL','Annual','First Quarter','Half Year','Third Quarter'];
 const heads=['Symbol','Company','Period','Year Ended','Announcement Date','XD Date'].map(n=>`<th>${h(n)}</th>`).join('');
 const body=rows.slice((page-1)*per,page*per).map(r=>`<tr><td><b>${h(r.symbol)}</b></td><td>${h(r.company||'N/A')}</td><td>${h(r.period||'N/A')}</td><td>${r.year_ended?h(fmtDate(r.year_ended)):'N/A'}</td><td>${r.announcement_date?h(fmtDate(r.announcement_date)):'N/A'}</td><td>${r.xd_date?h(fmtDate(r.xd_date)):'N/A'}</td></tr>`).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>Announcement &amp; XD Dates</h3><span>${fmtInt(all.length)} announcements · last 3 years</span></div>
<div class="si-search1336 records-filters1379"><label>Company <input id="announcementxd-company13161" type="search" aria-label="Filter by company or symbol" placeholder="Search symbol or company" value="${h(s.company)}" oninput="announcementXdSearch13161(this)"></label><label>Period <select aria-label="Filter by period" onchange="announcementXdSet13161('period',this.value)">${periods.map(p=>`<option value="${p}" ${s.period===p?'selected':''}>${p==='ALL'?'All periods':p}</option>`).join('')}</select></label></div>
<div class="table-wrap" tabindex="0" role="region" aria-label="Announcement and XD dates"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="6">No announcements match these filters.</td></tr>'}</tbody></table></div>
<div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'announcement')}</span>`:`<button class="btn btn-secondary" onclick="announcementXdSet13161('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching announcements</span><button class="btn btn-secondary" onclick="announcementXdSet13161('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div>
<p class="panels-note1321">Financial announcements of the last 3 years (2024–2026), from PSX Announcement Sheets. XD date is shown where the announcement carried a cash dividend recorded in Financials; otherwise N/A.</p></section>`;
 enhanceWorkspace();
}

/* v1.3.198: announcements from database, baked files fallback. */
(function(){try{fetch('/api/v139/records/announcements-bundle').then(r=>r.json()).then(d=>{
 if(!d||d.source!=='database')return;
 if(Array.isArray(d.announcement_xd)&&d.announcement_xd.length)window.__DB_AXD=d.announcement_xd;
 if(Array.isArray(d.fin_results)&&d.fin_results.length)window.__DB_FIN=d.fin_results;
 if(Array.isArray(d.dividends_records)&&d.dividends_records.length)window.__DB_DIV=d.dividends_records;
 const c=document.getElementById('viewContainer');
 if(c&&/Announcement & XD|Financial Announcements|Financials/.test(c.textContent||''))c.dispatchEvent(new Event('psx-announcements-loaded'));
}).catch(()=>{});}catch(e){}})();
