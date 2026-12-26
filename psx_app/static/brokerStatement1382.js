/* Broker Statement tab (account performance pages 04 / 05): per-date view of
   the Sherman Securities (Pvt.) Ltd. Client Detail statements.
   v1.3.85: the tab reads /api/broker-statements first (the live
   broker_statements table, seeded with the 10 verified 1–7 Dec 2026
   statements and updated by statement PDFs imported through the Import &
   Update Center), so a new statement date appears with no redeploy.
   The baked file brokerStatementsData1382.js stays as the fallback when
   the API is unavailable, so the tab never goes blank: the first paint
   uses whatever data is already loaded, and brokerStmtRefresh1385
   re-renders the account view once the API data arrives.
   Signed ledger balances use the broker's convention: positive = Dr,
   negative = Cr. The Ledger Balance card's main figure is the actual
   balance: the statement Total with the next-day DFC DEMAND narration
   removed (the Total as printed is shown below it). The Daily History table shows
   ledger balance, CDC balance, futures outstanding, the CDC − futures
   difference, equity position (Net Worth of Client as printed) and profit
   withheld per date. The holdings table shows symbols only (no company
   names), matching the Financials and Financial Announcements tables:
   Symbol, Quantity, Closing Ready, Closing Future (the futures contract
   for that symbol, matched by stripping the contract-month suffix, e.g. -DEC/-DECB/-JAN/-JANB;
   v1.3.169: any month, so January/February rollover contracts match)
   and their Difference (Ready − Future).
   The futures table shows Contract, Quantity, Current Rate, Previous Day
   Closing, their Difference per contract and the Difference Amount
   (Difference × Quantity, using the displayed signed quantity) with a
   totals row (a contract missing on the previous statement date shows
   N/A for those columns). The tab's tables use the compact
   .broker-stmt1384 styling so they fit the page width.
   v1.3.86: the KPI row is 6 cards — Ledger Balance (green when the
   balance is Cr, red when Dr, per the broker's Dr-positive/Cr-negative
   sign convention), Total Equity Position, Futures Outstanding
   (v1.3.174: not '(short)' -- in futures' last week the current-month
   leg can be long while the next-month leg is short),
   Hedge Difference, Profit Withheld (with the previous statement date's
   withheld and the difference) and Net Worth (with the previous
   statement date's net worth and the difference). Two KPI cards were
   removed (the cost card and the day mark-to-market card).
   Net Worth card: FIRST card in the row. The broker prints net worth
   with a minus sign, but it is a plus position, so the card (and the
   Daily History Equity Position column, the same figure) displays the
   absolute value with no minus, the figure in green; the previous-day
   figure likewise has no minus, and the difference is displayed
   current minus displayed previous, green when it increased and red
   when it decreased. Display only — the stored/API net_worth stays
   exactly as printed. */
const brokerStmtApi1385={data:null,loading:null,lastAccount:null,failed:false,failedAt:0};
// v1.3.169: a failed/empty API load is not cached forever — the next
// visit (after a short pause, or a manual Refresh) retries, and while
// the baked saved copy is on screen it is labelled as such.
function brokerStmtUsingSaved1385(accountId){
 const api=brokerStmtApi1385.data;
 const live=api&&api[accountId]&&api[accountId].dates&&api[accountId].dates.length;
 return !live&&(brokerStmtApi1385.failed||!!api);
}
function brokerStmtData1385(accountId){
 const api=brokerStmtApi1385.data;
 if(api&&api[accountId]&&api[accountId].dates&&api[accountId].dates.length)return api[accountId];
 return (typeof BROKER_STATEMENTS_1382!=='undefined')?BROKER_STATEMENTS_1382[accountId]:null;
}
async function brokerStmtLoad1385(){
 if(brokerStmtApi1385.data)return brokerStmtApi1385.data;
 if(brokerStmtApi1385.loading)return brokerStmtApi1385.loading;
 if(typeof panelGet1322!=='function')return null;
 if(brokerStmtApi1385.failed&&Date.now()-brokerStmtApi1385.failedAt<10000)return null;
 const p=panelGet1322('/api/broker-statements').then(d=>{
   const hasDates=d&&Object.values(d).some(a=>a&&a.dates&&a.dates.length);
   if(hasDates){brokerStmtApi1385.data=d;brokerStmtApi1385.failed=false;return d;}
   brokerStmtApi1385.failed=true;brokerStmtApi1385.failedAt=Date.now();return null;
 }).catch(()=>{brokerStmtApi1385.failed=true;brokerStmtApi1385.failedAt=Date.now();return null;});
 brokerStmtApi1385.loading=p;
 p.then(()=>{if(brokerStmtApi1385.loading===p)brokerStmtApi1385.loading=null;});
 return p;
}
async function brokerStmtRefresh1385(accountId){
 const before=brokerStmtApi1385.data,beforeFailed=brokerStmtApi1385.failed;
 await brokerStmtLoad1385();
 if((!brokerStmtApi1385.data||brokerStmtApi1385.data===before)&&brokerStmtApi1385.failed===beforeFailed)return;
 if(brokerStmtApi1385.lastAccount!==accountId)return;
 if(typeof document!=='undefined'&&!document.querySelector('.broker-stmt1384'))return;
 if(typeof state==='undefined'||!state.accTab||state.accTab[accountId]!=='broker_statement')return;
 if(typeof renderAccountView==='function')renderAccountView(document.getElementById('viewContainer'),accountId);
}
const brokerStmt1382={ "91404":{date:""}, "91269":{date:""} };
function brokerStmtDate1382(accountId,value){brokerStmt1382[accountId].date=value;renderAccountView(document.getElementById('viewContainer'),accountId);}
function brokerStmtLatest1382(accountId){brokerStmt1382[accountId].date='';renderAccountView(document.getElementById('viewContainer'),accountId);}
function brokerStmtSigned1382(v,side){if(v==null||side==null)return 'N/A';return 'Rs '+fmtNum(Math.abs(v))+' '+side;}
function brokerStmtChange1382(cur,prev){
 if(cur==null||prev==null)return 'No previous statement';
 const d=cur-prev,sign=d>0?'+':d<0?'\u2212':'';
 const pct=prev!==0?' ('+(d>0?'+':d<0?'\u2212':'')+fmtNum(Math.abs(d)/Math.abs(prev)*100)+'%)':'';
 return 'Rs '+sign+fmtNum(Math.abs(d))+pct;
}
function brokerStmtChangeClass1382(cur,prev){if(cur==null||prev==null)return '';return pnlClass(cur-prev);}
// Ledger change colour (v1.3.169): Dr positive / Cr negative, so more
// credit (a negative change) is green and more debit red — the reverse
// of the generic change class, matching the Overview ledger figure.
function brokerStmtLedgerChangeClass1382(cur,prev){if(cur==null||prev==null)return '';return pnlClass(prev-cur);}
// Ledger balance colour (v1.3.86): the broker's sign convention is Dr
// positive / Cr negative, so a Cr balance (negative signed value) is
// green and a Dr balance (positive signed value) is red — the opposite
// of pnlClass, hence explicit. Zero stays neutral.
function brokerStmtLedgerClass1382(v){if(v==null)return '';return v<0?'pos':v>0?'neg':'';}
// Net worth display value: the broker prints it negative, but it is a
// plus position — show the absolute value (no minus). Display only;
// the stored/API net_worth is unchanged. Missing stays missing.
function brokerStmtNetWorthDisp1382(v){return v==null?null:Math.abs(v);}
// H Difference = CDC balance - futures outstanding (the Daily History
// CDC - Futures Difference for the selected date). It is not a
// plus/minus figure, so the card shows it (and the previous day's)
// without the minus sign in the neutral figure colour; only the
// change line is coloured, by the gap: shrinking vs the previous
// statement is green, growing is red.
function brokerStmtHDiffClass1382(cur,prev){
 if(cur==null||prev==null)return '';
 const a=Math.abs(cur),b=Math.abs(prev);
 return a<b?'pos':a>b?'neg':'';
}
// Actual ledger balance (v1.3.94): the statement Total includes the
// next-day DFC DEMAND credit, so it is not the actual credit/debit
// balance. Remove that narration: actual = Total + DFC DEMAND credit
// - DFC DEMAND debit, signed in the broker's convention (Dr positive,
// Cr negative). Credit shows green, debit red, as before.
function brokerStmtDfcDemand1382(rec){
 return ((rec&&rec.next_day)||[]).filter(v=>/(?:DFC|UIN)\s*DEMAN?D/i.test(v.narration||''))  // Sherman printed 'DFC DEMAD' 14 Dec 2026 and renamed it 'UIN DEMAND' from 16 Dec 2026 (Muhammad approved matcher fix)
   .reduce((sum,v)=>sum+(v.credit||0)-(v.debit||0),0);
}
function brokerStmtActualLedger1382(rec){
 if(!rec||rec.ledger_total==null)return null;
 return rec.ledger_total+brokerStmtDfcDemand1382(rec);
}
function brokerStmtActualSigned1382(v){
 if(v==null)return 'N/A';
 return 'Rs '+fmtNum(Math.abs(v))+(v<0?' Cr':v>0?' Dr':'');
}
function renderBrokerStatement1382(accountId){
 brokerStmtApi1385.lastAccount=accountId;
 const data=brokerStmtData1385(accountId);
 if(!data||!data.dates||!data.dates.length)return `<div class="card"><div class="card-title">Broker Statement — Account ${escapeHtml(accountId)}</div><p>Broker statement data: N/A for this account.</p></div>`;
 const dates=[...data.dates].sort((a,b)=>a.date.localeCompare(b.date));
 const rangeTxt=fmtDate(dates[0].date)+'–'+fmtDate(dates[dates.length-1].date);
 const selDate=brokerStmt1382[accountId].date;
 const sel=dates.find(d=>d.date===selDate)||dates[dates.length-1];
 const idx=dates.findIndex(d=>d.date===sel.date);
 const prev=idx>0?dates[idx-1]:null;
 // Each statement's ledger window re-lists the previous day's withdrawal,
 // so the same cheque can arrive in two statement records; show it once.
 const wdSeen=new Set();
 const allWd=data.dates.flatMap(d=>d.withdrawals||[]).filter(w=>{
   const k=[w.date,w.cheque||'',w.amount].join('|');
   if(wdSeen.has(k))return false;
   wdSeen.add(k);return true;
 });
 const nwDisp=brokerStmtNetWorthDisp1382(sel.net_worth);
 const nwPrevDisp=brokerStmtNetWorthDisp1382(prev?prev.net_worth:null);
 const hDiff=sel.holdings_total.mv-sel.futures_total.out;
 const hDiffPrev=prev?prev.holdings_total.mv-prev.futures_total.out:null;
 const selActual=brokerStmtActualLedger1382(sel);
 const prevActual=prev?brokerStmtActualLedger1382(prev):null;
 const selDfc=brokerStmtDfcDemand1382(sel);
 const prevDfc=prev?brokerStmtDfcDemand1382(prev):null;
 // Hedge net per symbol (Muhammad, 22 Dec 2026): ready quantity +
 // signed futures quantity across ALL months (current + next month
 // together) must net to zero per symbol. Computed from holdings +
 // futures, never by summing per-contract diffs (a symbol with two
 // contracts would double-count).
 const hedgeNetBySymbol={};
 sel.holdings.forEach(r=>{hedgeNetBySymbol[r.s]=(hedgeNetBySymbol[r.s]||0)+(r.q||0);});
 sel.futures.forEach(f=>{const sym=f.s||f.ct.replace(/-(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]?$/,'');hedgeNetBySymbol[sym]=(hedgeNetBySymbol[sym]||0)+(f.q||0);});
 const hedgeNets=Object.values(hedgeNetBySymbol);
 const hedgeOk=hedgeNets.every(n=>n===0);
 const hedgeTotal=hedgeNets.reduce((s,n)=>s+n,0);
 const futSignedQty=sel.futures.reduce((s,f)=>s+(f.q||0),0);
 const options=[...dates].reverse().map(d=>`<option value="${d.date}"${d.date===sel.date?' selected':''}>${fmtDate(d.date)}</option>`).join('');
 // Holdings Closing Future: the current-month contract (statement
 // month) when both current and next month exist, whichever row
 // order Sherman prints; after expiry the next month is the only
 // contract and shows. Plain month beats a variant letter, then
 // contract name, so the pick is deterministic.
 const stmtMonth=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'][Number(sel.date.slice(5,7))-1];
 const futRank=f=>{const m=f.ct.match(/-(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)([A-Z]?)$/);return (m&&m[1]===stmtMonth?'0':'1')+'|'+(m&&m[2]?'1':'0')+'|'+f.ct;};
 const futBySymbol={};
 sel.futures.forEach(f=>{const sym=f.s||f.ct.replace(/-(?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[A-Z]?$/,'');if(!futBySymbol[sym]||futRank(f)<futRank(futBySymbol[sym]))futBySymbol[sym]=f;});
 const holdRows=sel.holdings.map(r=>{
   const f=futBySymbol[r.s];
   const diff=f?r.close-f.close:null;
   const diffTxt=diff==null?'N/A':(diff>0?'+':diff<0?'\u2212':'')+fmtNum(Math.abs(diff));
   return `<tr><td><b>${escapeHtml(r.s)}</b></td><td class="num">${fmtInt(r.q)}</td><td class="num">${fmtNum(r.close)}</td><td class="num">${f?fmtNum(f.close):'N/A'}</td><td class="num ${pnlClass(diff)}">${diffTxt}</td></tr>`;
 }).join('');
 const prevFut={};
 (prev?prev.futures:[]).forEach(f=>{prevFut[f.ct]=f;});
 const futRows=sel.futures.map(f=>{
   const pf=prevFut[f.ct];
   const diff=pf?f.close-pf.close:null;
   const diffTxt=diff==null?'N/A':(diff>0?'+':diff<0?'\u2212':'')+fmtNum(Math.abs(diff));
   const amt=diff==null?null:Math.round(diff*f.q*100)/100;
   const amtTxt=amt==null?'N/A':fmtNum(amt);
   return `<tr><td><b>${escapeHtml(f.ct)}</b></td><td class="num">${fmtInt(f.q)}</td><td class="num">${fmtNum(f.close)}</td><td class="num">${pf?fmtNum(pf.close):'N/A'}</td><td class="num ${pnlClass(diff)}">${diffTxt}</td><td class="num ${pnlClass(amt)}">${amtTxt}</td></tr>`;
 }).join('');
 const futAmtAny=sel.futures.some(f=>prevFut[f.ct]);
 const futAmtTotal=sel.futures.reduce((s,f)=>{const pf=prevFut[f.ct];return s+(pf?Math.round((f.close-pf.close)*f.q*100)/100:0);},0);
 const wdRows=allWd.map(w=>`<tr><td>${fmtDate(w.date)}</td><td class="num">${fmtNum(w.amount)}</td><td>${escapeHtml(w.cheque||'N/A')}</td><td>${escapeHtml(w.narration)}</td></tr>`).join('');
 const wdTotal=allWd.reduce((s,w)=>s+(w.amount||0),0);
 const histRows=[...dates].reverse().map(d=>{
   const cdcFut=d.holdings_total.mv-d.futures_total.out;
   const mark=d.date===sel.date?' <b>(selected)</b>':'';
   return `<tr><td><button class="text-button" onclick="brokerStmtDate1382('${escapeHtml(accountId)}','${d.date}')">${fmtDate(d.date)}</button>${mark}</td><td class="num">${brokerStmtSigned1382(d.ledger_total,d.ledger_total_side)}</td><td class="num">${fmtNum(d.holdings_total.mv)}</td><td class="num">${fmtNum(d.futures_total.out)}</td><td class="num ${pnlClass(cdcFut)}">${fmtNum(cdcFut)}</td><td class="num ${d.net_worth==null?'':'pos'}">${fmtNum(brokerStmtNetWorthDisp1382(d.net_worth))}</td><td class="num">${fmtNum(d.withheld)}</td></tr>`;
 }).join('');
 return `
  <div class="broker-stmt1384">
  <div class="records-filters1379">
    <label>Statement date
      <select onchange="brokerStmtDate1382('${escapeHtml(accountId)}',this.value)" aria-label="Statement date">${options}</select>
    </label>
    <button class="btn btn-secondary" onclick="brokerStmtLatest1382('${escapeHtml(accountId)}')">Latest statement</button>
    <span class="muted">${escapeHtml(data.name)} · CDC ${escapeHtml(data.cdc)} · ${dates.length} statements on file (${rangeTxt})</span>
  </div>
  ${brokerStmtUsingSaved1385(accountId)?`<p class="notice card" role="status"><b>Saved copy — live statement data unavailable.</b> The figures below are from the saved statements on file (${rangeTxt}) and may be stale; the live data will be retried automatically.</p>`:''}
  <div class="grid-4">
    <div class="kpi-box"><div class="kpi-label">Net Worth</div><div class="kpi-value ${nwDisp==null?'':'pos'}">${fmtNum(nwDisp)}</div><div class="kpi-sub">Previous day: ${prev?fmtNum(nwPrevDisp):'—'} · Change: <span class="${brokerStmtChangeClass1382(nwDisp,nwPrevDisp)}">${brokerStmtChange1382(nwDisp,nwPrevDisp)}</span></div><div class="kpi-sub">CDC balance + Profit withheld − Statement Total</div></div>
    <div class="kpi-box"><div class="kpi-label">Ledger balance — ${fmtDate(sel.date)}</div><div class="kpi-value ${brokerStmtLedgerClass1382(selActual)}">${brokerStmtActualSigned1382(selActual)}</div><div class="kpi-sub">Statement Total as printed: <span class="${/^(cr|credit)/i.test(sel.ledger_total_side||'')?'pos':/^(dr|debit)/i.test(sel.ledger_total_side||'')?'neg':''}">${brokerStmtSigned1382(sel.ledger_total,sel.ledger_total_side)}</span>${selDfc?' · DFC Demand: Rs '+fmtNum(selDfc):''}</div><div class="kpi-sub">Change vs ${prev?fmtDate(prev.date):'—'}: <span class="${brokerStmtLedgerChangeClass1382(selActual,prevActual)}">${brokerStmtChange1382(selActual,prevActual)}</span></div></div>
    <div class="kpi-box"><div class="kpi-label">Total equity position (holdings market value)</div><div class="kpi-value">${fmtNum(sel.holdings_total.mv)}</div><div class="kpi-sub">Change vs ${prev?fmtDate(prev.date):'—'}: <span class="${brokerStmtChangeClass1382(sel.holdings_total.mv,prev?prev.holdings_total.mv:null)}">${brokerStmtChange1382(sel.holdings_total.mv,prev?prev.holdings_total.mv:null)}</span></div><div class="kpi-sub">${sel.holdings.length} ${plural1339(sel.holdings.length,'symbol')} · ${fmtInt(sel.holdings_total.q)} shares</div></div>
    <div class="kpi-box"><div class="kpi-label">Futures outstanding</div><div class="kpi-value">${fmtNum(sel.futures_total.out)}</div><div class="kpi-sub">${sel.futures.length} ${plural1339(sel.futures.length,'contract')} · ${fmtInt(sel.futures_total.q)} shares outstanding</div></div>
    <div class="kpi-box"><div class="kpi-label">Hedge difference</div><div class="kpi-value ${hedgeOk?'pos':'neg'}">${hedgeOk?'Fully hedged':fmtInt(hedgeTotal)+' shares'}</div><div class="kpi-sub">Ready + current/next-month futures (signed), per symbol · net diff ${fmtInt(hedgeTotal)} shares</div></div>
    <div class="kpi-box"><div class="kpi-label">H Difference Amount</div><div class="kpi-value">${fmtNum(Math.abs(hDiff))}</div><div class="kpi-sub">Previous day: ${prev?fmtNum(Math.abs(hDiffPrev)):'—'} · Change: <span class="${brokerStmtHDiffClass1382(hDiff,hDiffPrev)}">${brokerStmtChange1382(hDiff,hDiffPrev)}</span></div><div class="kpi-sub">CDC balance − Futures outstanding</div></div>
    <div class="kpi-box"><div class="kpi-label">Profit withheld</div><div class="kpi-value">${fmtNum(sel.withheld)}</div><div class="kpi-sub">Previous day: ${prev?fmtNum(prev.withheld):'—'} · Change: <span class="${brokerStmtChangeClass1382(sel.withheld,prev?prev.withheld:null)}">${brokerStmtChange1382(sel.withheld,prev?prev.withheld:null)}</span></div><div class="kpi-sub">As printed on the statement</div></div>
    <div class="kpi-box"><div class="kpi-label">DFC Demand</div><div class="kpi-value">${fmtNum(selDfc)}</div><div class="kpi-sub">Previous day: ${prev?fmtNum(prevDfc):'—'} · Change: <span class="${brokerStmtChangeClass1382(selDfc,prevDfc)}">${brokerStmtChange1382(selDfc,prevDfc)}</span></div><div class="kpi-sub">Demand narration included in the statement Total</div></div>
  </div>
  <div class="grid-2">
    <section class="card"><div class="card-header"><div class="card-title">CDC Holdings — ${fmtDate(sel.date)}</div><span>${sel.holdings.length} symbols · ${fmtInt(sel.holdings_total.q)} shares</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="CDC holdings"><table class="data-table"><thead><tr><th>Symbol</th><th class="num">Quantity</th><th class="num">Closing Ready (Rs)</th><th class="num">Closing Future (Rs)</th><th class="num">Difference (Rs)</th></tr></thead><tbody>${holdRows}<tr><td><b>Total</b></td><td class="num"><b>${fmtInt(sel.holdings_total.q)}</b></td><td class="num"></td><td class="num"></td><td class="num"></td></tr></tbody></table></div></section>
    <section class="card"><div class="card-header"><div class="card-title">Futures (Hedge) — ${fmtDate(sel.date)}</div><span>${sel.futures.length} contracts · ${fmtInt(sel.futures_total.q)} shares outstanding</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Futures hedge"><table class="data-table"><thead><tr><th>Contract</th><th class="num">Quantity</th><th class="num">Current Rate (Rs)</th><th class="num">Previous Day Closing (Rs)</th><th class="num">Difference (Rs)</th><th class="num">Difference Amount (Rs)</th></tr></thead><tbody>${futRows}<tr><td><b>Total</b></td><td class="num"><b>${fmtInt(futSignedQty)}</b></td><td class="num"></td><td class="num"></td><td class="num"></td><td class="num"><b>${futAmtAny?fmtNum(futAmtTotal):'N/A'}</b></td></tr></tbody></table></div><p class="muted">Hedge check: ${hedgeOk?'ready + current-month + next-month futures (signed) = 0 for every symbol — fully hedged (net diff 0 shares).':'MISMATCH — ready + current/next-month futures (signed) does not net to zero for every symbol; net diff '+fmtInt(hedgeTotal)+' shares.'}</p></section>
  </div>
  <div id="basisChange13168-${escapeHtml(accountId)}"></div>
  <section class="card"><div class="card-header"><div class="card-title">Daily History</div><span>One row per statement date — select a date to view it above</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Daily history"><table class="data-table"><thead><tr><th>Date</th><th class="num">Ledger Balance (Rs)</th><th class="num">CDC Balance (Rs)</th><th class="num">Futures Outstanding (Rs)</th><th class="num">CDC − Futures Difference (Rs)</th><th class="num">Equity Position (Rs)</th><th class="num">Profit Withheld (Rs)</th></tr></thead><tbody>${histRows}</tbody></table></div></section>
  <section class="card"><div class="card-header"><div class="card-title">Withdrawals — all dates</div><span>${allWd.length} ${plural1339(allWd.length,'withdrawal')} · Total Rs ${fmtNum(wdTotal)}</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Withdrawals"><table class="data-table"><thead><tr><th>Date</th><th class="num">Amount (Rs)</th><th>Cheque No.</th><th>Narration</th></tr></thead><tbody>${wdRows||'<tr><td colspan="4">No withdrawals in the statements on file.</td></tr>'}</tbody></table></div><p class="muted">Record from the statements on file (${rangeTxt}). New withdrawals append here as new statements arrive.</p></section>
  <p class="muted">Source: Sherman Securities (Pvt.) Ltd. Client Detail statement for ${escapeHtml(data.name)} (CDC ${escapeHtml(data.cdc)}), ${fmtDate(sel.date)}. Figures are exactly as printed on the statement; signed ledger balances use the broker\u2019s convention (Dr positive, Cr negative). Net Worth is a plus position, shown without the minus sign the broker prints it with.</p></div>`;
}
