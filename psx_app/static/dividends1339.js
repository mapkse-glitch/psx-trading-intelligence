const dividends1339={search:'',year:'',sort:'date',direction:'desc',page:1,detail:null};
/* Client date in YYYY-MM-DD (local). */
function dividendsToday1339(override){
 if(override)return override;
 const d=new Date();
 return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
}
function dividendsData1339(){return (typeof DIVIDENDS_1339!=='undefined'&&Array.isArray(DIVIDENDS_1339))?DIVIDENDS_1339:[];}
/* DATE-AWARE Upcoming rule (lesson from the NOVENTRA badge bug): a dividend is
   Upcoming only while its ex-date is after today. Never driven by a static note. */
function dividendsIsUpcoming1339(r, today){
 const now=dividendsToday1339(today);
 return String(r.ex_date)>now;
}
function dividendsUpcomingBadge1339(r, today){
 return dividendsIsUpcoming1339(r, today)?' <span class="badge badge-amber">Upcoming</span>':'';
}
function dividendsSet1339(key,value){dividends1339[key]=value;if(key!=='page')dividends1339.page=1;return renderDividends1339(document.getElementById('viewContainer'));}
function dividendsSearch1339(input){dividends1339.search=input.value;dividends1339.page=1;renderDividends1339(document.getElementById('viewContainer'));const next=document.getElementById('dividend-search1339');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function dividendsSort1339(key){const s=dividends1339;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=key==='date'?'desc':'asc';}s.page=1;return renderDividends1339(document.getElementById('viewContainer'));}
function dividendsDetail1339(sym, date){dividends1339.detail={symbol:sym,date:date};return renderDividends1339(document.getElementById('viewContainer'));}
function dividendsDetailClose1339(){dividends1339.detail=null;return renderDividends1339(document.getElementById('viewContainer'));}
function dividendsFiltered1339(){
 const s=dividends1339,q=s.search.trim().toLowerCase();
 let rows=dividendsData1339().filter(r=>(!s.year||r.ex_date.slice(0,4)===s.year)&&(!q||[r.symbol,r.company].some(v=>String(v).toLowerCase().includes(q))));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 rows=[...rows].sort((a,b)=>{let x=key==='date'?a.ex_date:key==='symbol'?a.symbol:a.company,y=key==='date'?b.ex_date:key==='symbol'?b.symbol:b.company;return String(x).localeCompare(String(y))*dir||b.ex_date.localeCompare(a.ex_date);});
 return rows;
}
function dividendsPriceCell1339(value, date){
 if(value==null)return 'Not available';
 return `${fmtNum(value)}<br><small class="muted">${h(fmtDate(date))}</small>`;
}
function dividendsCashPctCell1339(r){
 if(r.cash_pct==null)return '—';
 return (Number.isInteger(r.cash_pct)?String(r.cash_pct):fmtNum(r.cash_pct))+'%';
}
function dividendsYieldCell1339(r){
 if(r.yield_pct==null)return 'Not available';
 return fmtNum(r.yield_pct)+'%';
}
function dividendsFyCell1339(r){
 if(r.fy_ended==null)return 'Not available';
 return h(fmtDate(r.fy_ended));
}
function dividendsFaceCell1339(r){
 if(r.face_value==null)return 'Not available';
 return Number(r.face_value)===1?'Re.1':'Rs.'+String(r.face_value);
}
/* Dividend So Far (FY): accumulated DPS in the same financial year, with its
   yield on the price before this ex-date. Mirrors the price-cell pattern
   (value + small muted line). */
function dividendsSoFarCell1339(r){
 if(r.dps_so_far==null)return 'Not available';
 const y=r.yield_so_far_pct==null?'Not available':'Yield '+fmtNum(r.yield_so_far_pct)+'%';
 return `${fmtNum(r.dps_so_far)}<br><small class="muted">${y}</small>`;
}
function dividendsSoFarText1339(r){
 if(r.dps_so_far==null)return 'Not available';
 return `Rs. ${fmtNum(r.dps_so_far)}${r.yield_so_far_pct==null?' (Yield Not available)':` (Yield ${fmtNum(r.yield_so_far_pct)}%)`}`;
}
/* Totals for one symbol in one ex-date year, for the detail card. */
function dividendsYearTotal1339(sym, year){
 const rows=dividendsData1339().filter(r=>r.symbol===sym&&r.ex_date.slice(0,4)===year);
 const total=rows.reduce((sum,r)=>sum+(Number(r.dps)||0),0);
 return {count:rows.length,total};
}
/* Shared 13-column dividend table builders, used by Financials and by the
   3-Year Dividend History tab. sortFn/detailFn/closeFn are the names of the
   calling tab's own handlers, so each tab keeps its own state. */
function dividendsHeadsHtml1339(s, sortFn){
 const sortHead=(key,label)=>`<th aria-sort="${s.sort===key?(s.direction==='asc'?'ascending':'descending'):'none'}"><button class="text-button" onclick="${sortFn}('${key}')">${h(label)}${s.sort===key?(s.direction==='asc'?' ▲':' ▼'):''}</button></th>`;
 return sortHead('symbol','Symbol')+'<th>Company</th><th>Type</th><th>Financial Year Ended</th><th>Announced</th>'+sortHead('date','Ex-Date')+'<th class="num">DPS (Rs.)</th><th class="num">Cash %</th><th class="num">Face Value</th><th class="num">Price Before Ex</th><th class="num">Price After Ex</th><th class="num">Yield</th><th class="num">Dividend So Far (FY)</th>';
}
function dividendsRowHtml1339(r, detailFn){
 return `<tr><td><button class="text-button" onclick="${detailFn}('${h(r.symbol)}','${h(r.ex_date)}')"><b>${h(r.symbol)}</b></button></td><td><button class="text-button" onclick="${detailFn}('${h(r.symbol)}','${h(r.ex_date)}')">${h(r.company)}</button></td><td>${h(r.type)}</td><td>${dividendsFyCell1339(r)}</td><td>${h(fmtDate(r.announcement_date))}</td><td>${h(fmtDate(r.ex_date))}${dividendsUpcomingBadge1339(r)}</td><td class="num">${fmtNum(r.dps)}</td><td class="num">${dividendsCashPctCell1339(r)}</td><td class="num">${dividendsFaceCell1339(r)}</td><td class="num">${dividendsPriceCell1339(r.price_before_ex,r.price_before_ex_date)}</td><td class="num">${dividendsPriceCell1339(r.price_after_ex,r.price_after_ex_date)}</td><td class="num">${dividendsYieldCell1339(r)}</td><td class="num">${dividendsSoFarCell1339(r)}</td></tr>`;
}
function dividendsDetailHtml1339(d, closeFn){
 const yearTotal=dividendsYearTotal1339(d.symbol,d.ex_date.slice(0,4));
 return `<section class="card"><div class="card-header"><h3>Dividend detail: ${h(d.symbol)} — ${h(d.company)}</h3><button class="btn btn-secondary" onclick="${closeFn}()">Close</button></div><div class="table-wrap" tabindex="0" role="region" aria-label="Dividend detail"><table class="data-table"><tbody><tr><th>Type</th><td>${h(d.type)}</td></tr><tr><th>Financial Year Ended</th><td>${dividendsFyCell1339(d)}</td></tr><tr><th>Announced</th><td>${h(fmtDate(d.announcement_date))}</td></tr><tr><th>Ex-Date</th><td>${h(fmtDate(d.ex_date))}${dividendsUpcomingBadge1339(d)}</td></tr><tr><th>DPS</th><td>Rs. ${fmtNum(d.dps)}</td></tr><tr><th>Cash %</th><td>${dividendsCashPctCell1339(d)}</td></tr><tr><th>Face Value</th><td>${dividendsFaceCell1339(d)}</td></tr><tr><th>Price Before Ex</th><td>${d.price_before_ex==null?'Not available':`${fmtNum(d.price_before_ex)} (${h(fmtDate(d.price_before_ex_date))})`}</td></tr><tr><th>Price After Ex</th><td>${d.price_after_ex==null?'Not available':`${fmtNum(d.price_after_ex)} (${h(fmtDate(d.price_after_ex_date))})`}</td></tr><tr><th>Yield</th><td>${dividendsYieldCell1339(d)}</td></tr><tr><th>Dividend So Far in FY</th><td>${dividendsSoFarText1339(d)}</td></tr><tr><th>Announcement-Day Close</th><td>${d.announcement_close==null?'Not available':`${fmtNum(d.announcement_close)} (${h(fmtDate(d.announcement_close_date))})`}</td></tr><tr><th>In ${h(d.ex_date.slice(0,4))}</th><td>Total DPS Rs. ${fmtNum(yearTotal.total)} across ${fmtInt(yearTotal.count)} payout${yearTotal.count===1?'':'s'}</td></tr><tr><th>Source</th><td>${h(d.source)}</td></tr><tr><th>Verification Status</th><td>${h(d.status)}</td></tr><tr><th>Note</th><td>${h(d.note||'')}</td></tr></tbody></table></div></section>`;
}
function renderDividends1339(container){
 const s=dividends1339,all=dividendsData1339();
 const official=all.filter(r=>r.status==='Official').length;
 const rows=dividendsFiltered1339(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
 const years=[...new Set(all.map(r=>r.ex_date.slice(0,4)))].sort().reverse();
 const yearOptions=['<option value="">All years</option>'].concat(years.map(y=>`<option value="${y}"${s.year===y?' selected':''}>${y}</option>`)).join('');
 const heads=dividendsHeadsHtml1339(s,'dividendsSort1339');
 const d=s.detail?all.find(r=>r.symbol===s.detail.symbol&&r.ex_date===s.detail.date):null;
 const detailHtml=!d?'':dividendsDetailHtml1339(d,'dividendsDetailClose1339');
 const body=rows.slice((page-1)*50,page*50).map(r=>dividendsRowHtml1339(r,'dividendsDetail1339')).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>Financials</h3><span>${fmtInt(all.length)} dividends · ${fmtInt(official)} Official</span></div><p class="muted">Cash dividends on PSX for the last 5 years (Dec 2021 – Nov 2026). The verified data now covers announcements Dec 2021 – 11 Nov 2026: 1,412 events across 319 companies, all confirmed from PSX announcement sheets. Still missing: announcements Jan–Oct 2025, and any events on 3 unread PSX Announcement Sheets (2024-12-09, 2024-12-17, 17 Mar 2022). DPS is the dividend per share as announced (not split-adjusted). Price Before Ex is the close on the last trading day before the ex-date; Price After Ex is the close on the ex-date; Yield is DPS ÷ Price Before Ex. Face Value is the par value in force on the ex-date; Financial Year Ended is the year-end the dividend relates to. Dividend So Far (FY) is the total dividend per share announced so far in the same financial year — a first-quarter interim shows just that quarter, later announcements accumulate the earlier ones, and a Final row shows the whole year's total — with its yield on the price before this ex-date. Where a company has no usable recent price data, prices and yield show as Not available.</p><div class="si-search1336"><label>Search symbol or company <input id="dividend-search1339" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="dividendsSearch1339(this)"></label><label>Year <select aria-label="Filter by year" onchange="dividendsSet1339('year',this.value)">${yearOptions}</select></label></div>${detailHtml}<div class="table-wrap" tabindex="0" role="region" aria-label="Dividends"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="13">No dividends match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'dividend','dividends')}</span>`:`<button class="btn btn-secondary" onclick="dividendsSet1339('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'dividend','dividends')}</span><button class="btn btn-secondary" onclick="dividendsSet1339('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div></section>`;enhanceWorkspace();
}

/* 3-Year Dividend History (8th Records tab): the same DIVIDENDS_1339 data,
   filtered client-side to announcements from 2024–2026. No second copy of
   the data. Year is the announcement year. */
const divHistory1339={search:'',company:'',year:'',sort:'date',direction:'desc',page:1,detail:null};
function divHistoryWindow1339(){return dividendsData1339().filter(r=>['2024','2025','2026'].includes(r.announcement_date.slice(0,4)));}
function divHistoryCompanies1339(){
 const seen=new Map();
 for(const r of divHistoryWindow1339())if(!seen.has(r.symbol))seen.set(r.symbol,r.company);
 return [...seen.entries()].sort((a,b)=>a[0].localeCompare(b[0]));
}
function divHistorySet1339(key,value){divHistory1339[key]=value;if(key!=='page')divHistory1339.page=1;return renderDivHistory1339(document.getElementById('viewContainer'));}
function divHistorySearch1339(input){divHistory1339.search=input.value;divHistory1339.page=1;renderDivHistory1339(document.getElementById('viewContainer'));const next=document.getElementById('divhistory-search1339');if(next){next.focus();next.setSelectionRange(next.value.length,next.value.length);}}
function divHistorySort1339(key){const s=divHistory1339;if(s.sort===key)s.direction=s.direction==='asc'?'desc':'asc';else{s.sort=key;s.direction=key==='date'?'desc':'asc';}s.page=1;return renderDivHistory1339(document.getElementById('viewContainer'));}
function divHistoryDetail1339(sym,date){divHistory1339.detail={symbol:sym,date:date};return renderDivHistory1339(document.getElementById('viewContainer'));}
function divHistoryDetailClose1339(){divHistory1339.detail=null;return renderDivHistory1339(document.getElementById('viewContainer'));}
function divHistoryFiltered1339(){
 const s=divHistory1339,q=s.search.trim().toLowerCase();
 let rows=divHistoryWindow1339().filter(r=>(!s.company||r.symbol===s.company)&&(!s.year||r.announcement_date.slice(0,4)===s.year)&&(!q||[r.symbol,r.company].some(v=>String(v).toLowerCase().includes(q))));
 const key=s.sort,dir=s.direction==='asc'?1:-1;
 rows=[...rows].sort((a,b)=>{let x=key==='date'?a.ex_date:a.symbol,y=key==='date'?b.ex_date:b.symbol;return String(x).localeCompare(String(y))*dir||b.ex_date.localeCompare(a.ex_date);});
 return rows;
}
function renderDivHistory1339(container){
 const s=divHistory1339,all=divHistoryWindow1339();
 const rows=divHistoryFiltered1339(),pages=Math.max(1,Math.ceil(rows.length/50)),page=Math.min(s.page,pages);s.page=page;
 const companies=divHistoryCompanies1339();
 const byYear={};for(const r of all)byYear[r.announcement_date.slice(0,4)]=(byYear[r.announcement_date.slice(0,4)]||0)+1;
 const companyOptions=['<option value="">All companies</option>'].concat(companies.map(([sym,name])=>`<option value="${h(sym)}"${s.company===sym?' selected':''}>${h(sym)} — ${h(name)}</option>`)).join('');
 const yearOptions=['<option value="">All years</option>'].concat(['2024','2025','2026'].map(y=>`<option value="${y}"${s.year===y?' selected':''}>${y}</option>`)).join('');
 const heads=dividendsHeadsHtml1339(s,'divHistorySort1339');
 const d=s.detail?dividendsData1339().find(r=>r.symbol===s.detail.symbol&&r.ex_date===s.detail.date):null;
 const detailHtml=!d?'':dividendsDetailHtml1339(d,'divHistoryDetailClose1339');
 const body=rows.slice((page-1)*50,page*50).map(r=>dividendsRowHtml1339(r,'divHistoryDetail1339')).join('');
 container.innerHTML=recordsTabs1339()+`<section class="card"><div class="card-header"><h3>3-Year Dividend History</h3><span>${fmtInt(all.length)} announcements · ${fmtInt(companies.length)} companies</span></div><p class="muted">Cash dividend announcements from the last 3 calendar years (2024–2026): ${fmtInt(all.length)} announcements across ${fmtInt(companies.length)} companies — ${fmtInt(byYear['2024']||0)} in 2024, ${fmtInt(byYear['2025']||0)} in 2025, ${fmtInt(byYear['2026']||0)} in 2026. 2025 looks thin because announcements from Jan–Oct 2025 have not been researched yet; the gap is in the data, not in the market. Year is the announcement year. Dividend So Far (FY) is the total dividend per share announced so far in the same financial year — a first-quarter interim shows just that quarter, later announcements accumulate the earlier ones, and a Final row shows the whole year's total — with its yield on the price before this ex-date. Pick a company below, or search, to see its announcements.</p><div class="si-search1336"><label>Company <select aria-label="Filter by company" onchange="divHistorySet1339('company',this.value)">${companyOptions}</select></label><label>Search symbol or company <input id="divhistory-search1339" type="search" aria-label="Search symbol or company" value="${h(s.search)}" oninput="divHistorySearch1339(this)"></label><label>Year <select aria-label="Filter by year" onchange="divHistorySet1339('year',this.value)">${yearOptions}</select></label></div>${detailHtml}<div class="table-wrap" tabindex="0" role="region" aria-label="3-year dividend history"><table class="data-table"><thead><tr>${heads}</tr></thead><tbody>${body||'<tr><td colspan="13">No announcements match these filters.</td></tr>'}</tbody></table></div><div class="daily-pages1331">${pages<=1?`<span>${fmtInt(rows.length)} matching ${plural1339(rows.length,'announcement','announcements')}</span>`:`<button class="btn btn-secondary" onclick="divHistorySet1339('page',${page-1})" ${page<=1?'disabled':''}>Previous</button><span>Page ${page} of ${pages} · ${fmtInt(rows.length)} matching ${plural1339(rows.length,'announcement','announcements')}</span><button class="btn btn-secondary" onclick="divHistorySet1339('page',${page+1})" ${page>=pages?'disabled':''}>Next</button>`}</div></section>`;enhanceWorkspace();
}
