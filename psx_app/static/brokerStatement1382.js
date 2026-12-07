/* Broker Statement tab (account performance pages 04 / 05): per-date view of
   the Sherman Securities (Pvt.) Ltd. Client Detail statements, 1–7 Dec 2026.
   Data comes from the baked file brokerStatementsData1382.js (generated from
   ~/workspace/psx-broker-statements/broker_statements.json — verified against
   the statement PDFs). Each account page shows only its own account's data.
   Signed ledger balances use the broker's convention: positive = Dr,
   negative = Cr. The closing ledger balance EXCLUDES entries dated after the
   statement date (T+1 settlement entries and the daily DFC demand reversal);
   the statement Total as printed (which includes them) is shown separately. */
const brokerStmt1382={ "91404":{date:""}, "91269":{date:""} };
function brokerStmtDate1382(accountId,value){brokerStmt1382[accountId].date=value;renderAccountView(document.getElementById('viewContainer'),accountId);}
function brokerStmtLatest1382(accountId){brokerStmt1382[accountId].date='';renderAccountView(document.getElementById('viewContainer'),accountId);}
function brokerStmtSigned1382(v,side){if(v==null||side==null)return 'Not available';return 'Rs '+fmtNum(Math.abs(v))+' '+side;}
function brokerStmtChange1382(cur,prev){
 if(cur==null||prev==null)return 'No previous statement';
 const d=cur-prev,sign=d>0?'+':d<0?'\u2212':'';
 const pct=prev!==0?' ('+(d>0?'+':d<0?'\u2212':'')+fmtNum(Math.abs(d)/Math.abs(prev)*100)+'%)':'';
 return 'Rs '+sign+fmtNum(Math.abs(d))+pct;
}
function brokerStmtChangeClass1382(cur,prev){if(cur==null||prev==null)return '';return pnlClass(cur-prev);}
function renderBrokerStatement1382(accountId){
 const data=(typeof BROKER_STATEMENTS_1382!=='undefined')?BROKER_STATEMENTS_1382[accountId]:null;
 if(!data||!data.dates||!data.dates.length)return `<div class="card"><div class="card-title">Broker Statement — Account ${escapeHtml(accountId)}</div><p>Broker statement data is not available for this account.</p></div>`;
 const dates=[...data.dates].sort((a,b)=>a.date.localeCompare(b.date));
 const selDate=brokerStmt1382[accountId].date;
 const sel=dates.find(d=>d.date===selDate)||dates[dates.length-1];
 const idx=dates.findIndex(d=>d.date===sel.date);
 const prev=idx>0?dates[idx-1]:null;
 const allWd=data.dates.flatMap(d=>d.withdrawals||[]);
 const hedgeOk=sel.futures.every(f=>f.diff===0);
 const hedgeTotal=sel.futures.reduce((s,f)=>s+(f.diff||0),0);
 const nextDayDates=[...new Set((sel.next_day||[]).map(e=>e.date))];
 const options=[...dates].reverse().map(d=>`<option value="${d.date}"${d.date===sel.date?' selected':''}>${fmtDate(d.date)}</option>`).join('');
 const holdRows=sel.holdings.map(r=>`<tr><td><b>${escapeHtml(r.s)}</b></td><td>${escapeHtml(r.c)}</td><td class="num">${fmtInt(r.q)}</td><td class="num">${fmtNum(r.avg)}</td><td class="num">${fmtNum(r.cost)}</td><td class="num">${fmtNum(r.close)}</td><td class="num">${fmtNum(r.mv)}</td><td class="num ${pnlClass(r.m2m)}">${fmtNum(r.m2m)}</td></tr>`).join('');
 const futRows=sel.futures.map(f=>`<tr><td><b>${escapeHtml(f.ct)}</b></td><td class="num">${fmtInt(f.q)}</td><td class="num">${fmtNum(f.avg)}</td><td class="num">${fmtNum(f.close)}</td><td class="num">${fmtNum(f.out)}</td><td class="num ${pnlClass(f.pl)}">${fmtNum(f.pl)}</td><td class="num">${f.diff===0?'0':fmtInt(f.diff)}</td></tr>`).join('');
 const wdRows=allWd.map(w=>`<tr><td>${fmtDate(w.date)}</td><td class="num">${fmtNum(w.amount)}</td><td>${escapeHtml(w.cheque||'Not available')}</td><td>${escapeHtml(w.narration)}</td></tr>`).join('');
 const wdTotal=allWd.reduce((s,w)=>s+(w.amount||0),0);
 const histRows=dates.map(d=>{
   const wd=(d.withdrawals||[]).reduce((s,w)=>s+(w.amount||0),0);
   const hdiff=(d.futures||[]).reduce((s,f)=>s+(f.diff||0),0);
   const mark=d.date===sel.date?' <b>(selected)</b>':'';
   return `<tr><td><button class="text-button" onclick="brokerStmtDate1382('${escapeHtml(accountId)}','${d.date}')">${fmtDate(d.date)}</button>${mark}</td><td class="num">${brokerStmtSigned1382(d.ledger_close,d.ledger_close_side)}</td><td class="num">${fmtNum(d.holdings_total.mv)}</td><td class="num ${pnlClass(d.holdings_total.m2m)}">${fmtNum(d.holdings_total.m2m)}</td><td class="num">${fmtNum(d.futures_total.out)}</td><td class="num">${hdiff===0?'Fully hedged':fmtInt(hdiff)}</td><td class="num">${wd?fmtNum(wd):'—'}</td></tr>`;
 }).join('');
 return `
  <div class="records-filters1379">
    <label>Statement date
      <select onchange="brokerStmtDate1382('${escapeHtml(accountId)}',this.value)" aria-label="Statement date">${options}</select>
    </label>
    <button class="btn btn-secondary" onclick="brokerStmtLatest1382('${escapeHtml(accountId)}')">Latest statement</button>
    <span class="muted">${escapeHtml(data.name)} · CDC ${escapeHtml(data.cdc)} · ${dates.length} statements on file (1–7 Dec 2026)</span>
  </div>
  <div class="grid-4">
    <div class="kpi-box"><div class="kpi-label">Ledger balance — close of ${fmtDate(sel.date)}</div><div class="kpi-value">${brokerStmtSigned1382(sel.ledger_close,sel.ledger_close_side)}</div><div class="kpi-sub">Change vs ${prev?fmtDate(prev.date):'—'}: <span class="${brokerStmtChangeClass1382(sel.ledger_close,prev?prev.ledger_close:null)}">${brokerStmtChange1382(sel.ledger_close,prev?prev.ledger_close:null)}</span></div><div class="kpi-sub">Statement Total as printed: ${brokerStmtSigned1382(sel.ledger_total,sel.ledger_total_side)}</div></div>
    <div class="kpi-box"><div class="kpi-label">Total equity position (holdings market value)</div><div class="kpi-value">${fmtNum(sel.holdings_total.mv)}</div><div class="kpi-sub">Change vs ${prev?fmtDate(prev.date):'—'}: <span class="${brokerStmtChangeClass1382(sel.holdings_total.mv,prev?prev.holdings_total.mv:null)}">${brokerStmtChange1382(sel.holdings_total.mv,prev?prev.holdings_total.mv:null)}</span></div><div class="kpi-sub">${sel.holdings.length} ${plural1339(sel.holdings.length,'symbol')} · ${fmtInt(sel.holdings_total.q)} shares</div></div>
    <div class="kpi-box"><div class="kpi-label">CDC cost</div><div class="kpi-value">${fmtNum(sel.holdings_total.cost)}</div><div class="kpi-sub">Avg cost ${sel.holdings_total.q?fmtNum(sel.holdings_total.cost/sel.holdings_total.q):'Not available'} per share</div></div>
    <div class="kpi-box"><div class="kpi-label">Futures outstanding (short)</div><div class="kpi-value">${fmtNum(sel.futures_total.out)}</div><div class="kpi-sub">${sel.futures.length} ${plural1339(sel.futures.length,'contract')} · ${fmtInt(sel.futures_total.q)} shares short</div></div>
    <div class="kpi-box"><div class="kpi-label">Hedge difference</div><div class="kpi-value ${hedgeOk?'pos':'neg'}">${hedgeOk?'Fully hedged':fmtInt(hedgeTotal)+' shares'}</div><div class="kpi-sub">Inventory ${fmtInt(sel.holdings_total.q)} shares = futures short ${fmtInt(sel.futures_total.q)} shares · diff ${fmtInt(hedgeTotal)}</div></div>
    <div class="kpi-box"><div class="kpi-label">Day M2M profit / loss</div><div class="kpi-value ${pnlClass(sel.holdings_total.m2m)}">${fmtNum(sel.holdings_total.m2m)}</div><div class="kpi-sub">Previous day: ${prev?fmtNum(prev.holdings_total.m2m):'—'} · Change: <span class="${brokerStmtChangeClass1382(sel.holdings_total.m2m,prev?prev.holdings_total.m2m:null)}">${brokerStmtChange1382(sel.holdings_total.m2m,prev?prev.holdings_total.m2m:null)}</span></div></div>
    <div class="kpi-box"><div class="kpi-label">Profit withheld</div><div class="kpi-value">${fmtNum(sel.withheld)}</div><div class="kpi-sub">As printed on the statement</div></div>
    <div class="kpi-box"><div class="kpi-label">Net worth (as printed)</div><div class="kpi-value ${pnlClass(sel.net_worth)}">${fmtNum(sel.net_worth)}</div><div class="kpi-sub">Ledger balance − CDC balance − Profit withheld</div></div>
    <div class="kpi-box"><div class="kpi-label">Margin excess (as printed)</div><div class="kpi-value ${pnlClass(sel.margin_excess)}">${fmtNum(sel.margin_excess)}</div><div class="kpi-sub">Ledger balance − CDC balance</div></div>
  </div>
  <p class="muted">Statement Total as printed (${brokerStmtSigned1382(sel.ledger_total,sel.ledger_total_side)}) includes ${(sel.next_day||[]).length} ${plural1339((sel.next_day||[]).length,'entry','entries')} dated ${nextDayDates.length?nextDayDates.map(fmtDate).join(', '):'—'} — T+1 settlement of this date's trades and the daily DFC demand reversal. The closing balance above excludes those entries.</p>
  <div class="grid-2">
    <section class="card"><div class="card-header"><div class="card-title">CDC Holdings — ${fmtDate(sel.date)}</div><span>${sel.holdings.length} symbols · ${fmtInt(sel.holdings_total.q)} shares</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="CDC holdings"><table class="data-table"><thead><tr><th>Symbol</th><th>Company</th><th class="num">Quantity</th><th class="num">Avg Rate (Rs)</th><th class="num">Cost (Rs)</th><th class="num">Closing (Rs)</th><th class="num">Market Value (Rs)</th><th class="num">M2M P/L (Rs)</th></tr></thead><tbody>${holdRows}<tr><td><b>Total</b></td><td></td><td class="num"><b>${fmtInt(sel.holdings_total.q)}</b></td><td class="num"></td><td class="num"><b>${fmtNum(sel.holdings_total.cost)}</b></td><td class="num"></td><td class="num"><b>${fmtNum(sel.holdings_total.mv)}</b></td><td class="num ${pnlClass(sel.holdings_total.m2m)}"><b>${fmtNum(sel.holdings_total.m2m)}</b></td></tr></tbody></table></div></section>
    <section class="card"><div class="card-header"><div class="card-title">Futures (Hedge) — ${fmtDate(sel.date)}</div><span>${sel.futures.length} contracts · ${fmtInt(sel.futures_total.q)} shares short</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Futures hedge"><table class="data-table"><thead><tr><th>Contract</th><th class="num">Quantity (short)</th><th class="num">Avg Rate (Rs)</th><th class="num">Closing (Rs)</th><th class="num">Outstanding Amt (Rs)</th><th class="num">P/L (Rs)</th><th class="num">Hedge diff (shares)</th></tr></thead><tbody>${futRows}<tr><td><b>Total</b></td><td class="num"><b>${fmtInt(-sel.futures_total.q)}</b></td><td class="num"></td><td class="num"></td><td class="num"><b>${fmtNum(-sel.futures_total.out)}</b></td><td class="num ${pnlClass(sel.futures_total.pl)}"><b>${fmtNum(sel.futures_total.pl)}</b></td><td class="num"><b>${fmtInt(hedgeTotal)}</b></td></tr></tbody></table></div><p class="muted">Hedge check: ${hedgeOk?'every contract\u2019s short quantity matches the CDC inventory quantity for that symbol — fully hedged (total diff 0 shares).':'MISMATCH — total diff '+fmtInt(hedgeTotal)+' shares.'} Futures P/L prints as 0.00 on the statement (Avg Rate = Closing for every contract).</p></section>
  </div>
  <section class="card"><div class="card-header"><div class="card-title">Withdrawals — all dates</div><span>${allWd.length} ${plural1339(allWd.length,'withdrawal')} · Total Rs ${fmtNum(wdTotal)}</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Withdrawals"><table class="data-table"><thead><tr><th>Date</th><th class="num">Amount (Rs)</th><th>Cheque No.</th><th>Narration</th></tr></thead><tbody>${wdRows||'<tr><td colspan="4">No withdrawals in the statements on file.</td></tr>'}</tbody></table></div><p class="muted">Record from the statements on file (1–7 Dec 2026). New withdrawals append here as new statements arrive.</p></section>
  <section class="card"><div class="card-header"><div class="card-title">Daily History</div><span>One row per statement date — select a date to view it above</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Daily history"><table class="data-table"><thead><tr><th>Date</th><th class="num">Ledger balance (close)</th><th class="num">Holdings value (Rs)</th><th class="num">M2M (Rs)</th><th class="num">Futures outstanding (Rs)</th><th class="num">Hedge diff</th><th class="num">Withdrawals (Rs)</th></tr></thead><tbody>${histRows}</tbody></table></div></section>
  <p class="muted">Source: Sherman Securities (Pvt.) Ltd. Client Detail statement for ${escapeHtml(data.name)} (CDC ${escapeHtml(data.cdc)}), ${fmtDate(sel.date)}. Figures are exactly as printed on the statement; signed ledger balances use the broker\u2019s convention (Dr positive, Cr negative). Net worth and margin excess are shown exactly as printed on the statement.</p>`;
}
