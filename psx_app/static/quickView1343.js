/* Quick View: imported symbol history and last traded market session. */
const quickView1343={symbol:'',sessions:'1',report:null};
function quickViewSelect1343(value){setExplorerSymbol(value);quickView1343.report=null;const c=document.getElementById('viewContainer');c.innerHTML=marketTabs1321('quickView')+skeleton139();marketRefresh139();}
function quickVal1343(value,volume=false){return value==null?'—':h(volume?fmtInt(value):fmtNum(value));}
function quickRsi1343(t){
 if(!t||t.rsi==null)return '—';
 return quickVal1343(t.rsi);
}
// RSI badge + gauge bar, presented the Stock Screener way (app.js
// screenerRow1351): same zone text, same badge classes and the same thin
// bar. The zone comes from the backend (technical.rsi_zone), whose bands
// match the screener's screenerRsiZone1351 exactly. NEUTRAL has no coloured
// badge in the screener either — it renders as plain zone text. Since
// v1.3.95 the zone sits in its own column beside the RSI value; v1.3.96
// read it on one line — "Nature: Oversold" — never wrapped. v1.3.104
// (Muhammad, 11 Dec 2026): "Nature" is the heading above, the zone
// (Neutral / Weak / Strong / Oversold / Overbought) sits beneath it.
function quickRsiBadge1343(z){
 const cls=z==='STRONG'?'badge-green':(z==='OVERSOLD'||z==='OVERBOUGHT')?'badge-red':(z==='WEAK'?'badge-amber':'');
 return cls?` <span class="badge ${cls}">${h(z)}</span>`:(z?` ${h(z)}`:'');
}
function quickRsiCell1343(t){
 if(!t||t.rsi==null)return `<div class="small-metric1321 quick-rsi1395"><div><span>RSI(14)</span><strong>—</strong></div><div class="quick-rsi-nature1396"><span>Nature</span><strong>—</strong></div></div>`;
 const z=t.rsi_zone;
 const bar=`<div title="RSI(14) ${quickVal1343(t.rsi)}" style="width:56px;height:6px;background:var(--bg-card-alt);border-radius:3px;overflow:hidden;margin-top:3px"><div style="width:${Math.max(0,Math.min(100,Number(t.rsi)))}%;height:100%;background:${z==='OVERSOLD'||z==='OVERBOUGHT'?'var(--neg-red)':(z==='WEAK'?'var(--warn-amber)':'var(--pos-green)')}\"></div></div>`;
 return `<div class="small-metric1321 quick-rsi1395"><div><span>RSI(14)</span><strong>${quickRsi1343(t)}</strong>${bar}</div><div class="quick-rsi-nature1396"><span>Nature</span><strong>${quickRsiBadge1343(z)||'—'}</strong></div></div>`;
}
function quickDate1343(value){return value?h(fmtDate(value)):'—';}
function quickLock1345(coverage,tone){
 if(!coverage||coverage.count==null)return '<span title="No sessions have sufficient data to assess this estimate">Unavailable</span>';
 const incomplete=coverage.checked<coverage.total;
 const text=(incomplete?'≥':'')+fmtInt(coverage.count);
 const detail=`Estimated intraday touches · ${coverage.checked} of ${coverage.total} imported records assessed${incomplete?' · incomplete':''}`;
 return `<span class="${tone==='neg'?'semantic-low1322':'semantic-high1322'}" tabindex="0" title="${h(detail)}" aria-label="${h(text+' · '+detail)}">${h(text)}</span>`;
}
// N sessions means N close-to-close movements, requiring the previous close
// plus N stored sessions. An invalid endpoint is never skipped or replaced.
function quickSession1346(closes,raw){
 if(!/^[0-9]+$/.test(raw)||!Number.isSafeInteger(Number(raw))||Number(raw)<1)return {error:'Enter a positive whole number of sessions.'};
 const n=Number(raw),len=closes.length;
 if(len<=n)return {error:`Not enough historical records for ${fmtInt(n)} ${n===1?'session':'sessions'}.`};
 const before=closes[len-n-1],first=closes[len-n],last=closes[len-1];
 if(!Number.isFinite(before[1])||before[1]<=0||!Number.isFinite(last[1])||last[1]<=0)return {error:'Closing price unavailable for this period.'};
 return {n,start:first[0],end:last[0],baseline:before[0],change:last[1]-before[1],pct:(last[1]-before[1])*100/before[1]};
}
function quickMovement1346(closes){
 if(closes.length<2)return {status:'unavailable'};
 let i=closes.length-1;
 if(!Number.isFinite(closes[i][1])||!Number.isFinite(closes[i-1][1]))return {status:'unavailable'};
 let dir=Math.sign(closes[i][1]-closes[i-1][1]);
 if(!dir)return {status:'unchanged'};
 let count=0;
 while(i>0){
  if(!Number.isFinite(closes[i][1])||!Number.isFinite(closes[i-1][1]))break;
  if(Math.sign(closes[i][1]-closes[i-1][1])!==dir)break;
  count++;i--;
 }
 const partial=i===0||!Number.isFinite(closes[i-1][1]);
 let reversal=null;
 // Only announce a reversal on its first session. A flat or missing close
 // terminates the old streak; never bridge a gap.
 if(count===1 && i>0 && Number.isFinite(closes[i][1]) && Number.isFinite(closes[i-1][1]) && Math.sign(closes[i][1]-closes[i-1][1])===-dir){
  let previous=0;
  while(i>0 && Number.isFinite(closes[i][1]) && Number.isFinite(closes[i-1][1]) && Math.sign(closes[i][1]-closes[i-1][1])===-dir){previous++;i--;}
  reversal={count:previous,status:dir>0?'negative':'positive',partial:i===0||!Number.isFinite(closes[i-1][1])};
 }
 return {status:dir>0?'positive':'negative',count,partial,reversal};
}
function quickSessionUpdate1346(input){
 quickView1343.sessions=input.value;
 const hl=document.getElementById('quickSessionHighLow1397');
 if(hl&&quickView1343.report)hl.innerHTML=quickSessionHighLowHtml1397(quickView1343.report);
 const out=document.getElementById('quickSessionResult1346');if(!out)return;
 if(!quickView1343.report){out.textContent='Loading symbol data…';return;}
 const result=quickSession1346(quickView1343.report.closes||[],input.value);
 if(result.error){out.textContent=result.error;return;}
 const sign=result.change>0?'+':'',tone=pnlClass(result.change);
 out.innerHTML=`<strong>${h(fmtInt(result.n))} ${result.n===1?'session':'sessions'}</strong> · ${quickDate1343(result.start)} – ${quickDate1343(result.end)} · Previous close: ${quickDate1343(result.baseline)}<br><span class="${tone}">Net change: <b>${sign}${h(fmtNum(result.change))}</b> · <b>${sign}${h(fmtNum(result.pct))}%</b></span>`;
}
// v1.3.97 (Muhammad): Session Related High Low at the bottom of the
// Ready card only, below Average/Volume, driven by the Number of
// Sessions filter — that many sessions' high and low in one row.
// Pure calculation, DOM-free for tests.
function quickSessionHighLow1397(bars,raw){
 if(!/^[0-9]+$/.test(raw)||!Number.isSafeInteger(Number(raw))||Number(raw)<1)return {error:'Enter a positive whole number of sessions.'};
 const n=Number(raw),all=Array.isArray(bars)?bars:[];
 const rows=all.slice(-n);
 if(!rows.length)return {error:'No session data available.'};
 const highs=rows.map(r=>r[1]).filter(v=>Number.isFinite(v));
 const lows=rows.map(r=>r[2]).filter(v=>Number.isFinite(v));
 return {n,available:rows.length,
  high:highs.length?Math.max(...highs):null,
  low:lows.length?Math.min(...lows):null};
}
function quickSessionHighLowHtml1397(r){
 const result=quickSessionHighLow1397(r?.session_bars,quickView1343.sessions);
 const heading=`<h4>Session Related High Low${result.error?'':` (${fmtInt(result.n)} ${result.n===1?'Session':'Sessions'})`}</h4>`;
 if(result.error)return heading+`<p class="small-coverage1321">${h(result.error)}</p>`;
 const note=result.available<result.n?`<p class="small-coverage1321">Based on ${fmtInt(result.available)} available ${result.available===1?'session':'sessions'}</p>`:'';
 return heading+`<div class="small-metric-row1321">${metric1321('Session High',number1321(result.high))}${metric1321('Session Low',number1321(result.low))}</div>`+note;
}
function quickUnusualText1346(u){
 const side=u.side==='upper'?'Upper':'Lower';
 const prevSide=u.previous_side==='upper'?'upper':'lower';
 if(u.kind==='both_locks')return `Both locks touched in one session — high ${quickVal1343(u.high)} reached the estimated upper lock ${quickVal1343(u.upper_limit)}, low ${quickVal1343(u.low)} reached the estimated lower lock ${quickVal1343(u.lower_limit)}.`;
 if(u.kind==='upper_lock_negative_close')return `Touched the estimated upper lock ${quickVal1343(u.upper_limit)} but closed negative at ${quickVal1343(u.close)} (${u.change_pct>0?'+':''}${h(fmtNum(u.change_pct))}% vs previous close ${quickVal1343(u.previous)}).`;
 if(u.kind==='lower_lock_positive_close')return `Touched the estimated lower lock ${quickVal1343(u.lower_limit)} but closed positive at ${quickVal1343(u.close)} (${u.change_pct>0?'+':''}${h(fmtNum(u.change_pct))}% vs previous close ${quickVal1343(u.previous)}).`;
 if(u.kind==='lock_flip')return `Flipped from ${prevSide==='upper'?'an':'a'} ${prevSide} lock on ${quickDate1343(u.previous_date)} to ${u.side==='upper'?'an':'a'} ${side.toLowerCase()} lock.`;
 return 'Unusual price movement.';
}
function quickMovementCard1346(r){
 const m=quickMovement1346(r.closes||[]),name=h(r.symbol);
 let text='Movement unavailable',tone='';
 if(m.status==='unchanged')text='Unchanged in the latest trading session';
 if(m.status==='positive'||m.status==='negative'){
  tone=m.status==='positive'?'pos':'neg';
  text=`${m.status==='positive'?'Positive':'Negative'} for ${m.partial?'at least ':''}${fmtInt(m.count)} consecutive trading ${m.count===1?'session':'sessions'}`;
 }
 const rev=m.reversal?`<p class="${tone}">After ${m.reversal.partial?'at least ':''}${fmtInt(m.reversal.count)} consecutive ${m.reversal.status} ${m.reversal.count===1?'session':'sessions'}, turned ${m.status} in the latest session.</p>`:'';
 const la=r.lock_analysis||null;
 let locks='';
 if(la){
  for(const s of la.streaks||[]){
   const side=s.side==='upper'?'Upper':'Lower',st=s.side==='upper'?'pos':'neg';
   locks+=s.count>=2
    ?`<p class="${st}"><b>${name}</b> — ${side} lock for ${s.partial?'at least ':''}${fmtInt(s.count)} consecutive trading sessions (${quickDate1343(s.start)} – ${quickDate1343(s.end)}).</p>`
    :`<p class="${st}"><b>${name}</b> — touched the ${side.toLowerCase()} lock in the latest session (${quickDate1343(s.end)}).</p>`;
  }
  if(la.ended){
   const side=la.ended.side==='upper'?'Upper':'Lower';
   locks+=`<p><b>${name}</b> — ${side}-lock run of ${la.ended.partial?'at least ':''}${fmtInt(la.ended.count)} sessions ended on ${quickDate1343(la.ended.end)}.</p>`;
  }
  if(la.scanned){
   const u=la.last_upper, l=la.last_lower;
   locks+=u
    ?`<p class="pos"><b>${name}</b> — Last upper lock ${quickDate1343(u.date)} · High ${quickVal1343(u.high)} · Est. lock ${quickVal1343(u.upper_limit)}.</p>`
    :`<p class="quick-muted1349">No upper lock touched in the available history.</p>`;
   locks+=l
    ?`<p class="neg"><b>${name}</b> — Last lower lock ${quickDate1343(l.date)} · Low ${quickVal1343(l.low)} · Est. lock ${quickVal1343(l.lower_limit)}.</p>`
    :`<p class="quick-muted1349">No lower lock touched in the available history.</p>`;
  }
  const unusual=(la.unusual||[]).map(u=>`<p class="quick-unusual1346"><b>Unusual movement</b> · ${quickDate1343(u.date)} — ${h(quickUnusualText1346(u))}</p>`).join('');
  locks+=unusual||(la.scanned?`<p class="quick-muted1349">No unusual price movement in the last ${fmtInt(la.scanned)} stored sessions.</p>`:'');
  locks+='<small>Locks are estimated from the previous close: 10% or PKR 1, whichever is greater. Price movement only; volume is not used here.</small>';
 }
 return `<section class="card quick-move1346"><div class="card-header"><h3>Unusual Movement</h3></div><p class="${tone}"><b>${name}</b> — ${h(text)}</p>${rev}${locks}</section>`;
}
function quickVolume1348(v){
 const change=v?.change_pct, diff=v?.difference, tone=diff==null?'':diff>0?'semantic-high1322':diff<0?'semantic-low1322':'';
 const pctTone=change==null?'':tone;
 const pct=change==null?'—':`${change>0?'+':''}${h(fmtNum(change))}%`;
 const amount=diff==null?'—':`${diff>0?'+':''}${h(fmtInt(diff))}`;
 return `<section class="card quick-volume1348"><div class="card-header"><h3>Volume Change</h3></div><div class="quick-volume-grid1348"><div><span>Latest volume · ${quickDate1343(v?.latest_date)}</span><b>${quickVal1343(v?.latest,true)}</b></div><div><span>Previous volume · ${quickDate1343(v?.previous_date)}</span><b>${quickVal1343(v?.previous,true)}</b></div><div><span>Volume difference</span><b class="${tone}">${amount}</b></div><div><span>Volume change</span><b class="${pctTone}">${pct}</b></div></div></section>`;
}
function quickBreakouts1348(r){
 const groups=new Map(), unavailable=[];
 for(const row of r.breakouts||[]){
  for(const [key,heading,tone] of [['high','High breakout','semantic-high1322'],['low','Low breakdown','semantic-low1322']]){
   const x=row[key];if(!x){unavailable.push(`${row.range} ${key}`);continue;}if(!x.hit)continue;
   const id=JSON.stringify([key,x.previous,x.previous_date,x.current_date]);
   if(!groups.has(id))groups.set(id,{x,heading,tone,periods:[]});
   groups.get(id).periods.push(row.range);
  }
 }
 const alerts=[...groups.values()].map(g=>`<div class="quick-alert-event1349 ${g.tone}"><b>${h(r.symbol)} · ${h(g.heading)} — ${h(g.periods.join(', '))}</b><br>Previous level ${quickVal1343(g.x.previous)} · ${quickDate1343(g.x.previous_date)}; close ${quickVal1343(g.x.current)} · ${quickDate1343(g.x.current_date)} · ${h(fmtInt(g.x.elapsed_sessions))} ${g.x.elapsed_sessions===1?'session':'sessions'} since the previous level.</div>`).join('');
 const missing=unavailable.length?`<p class="quick-muted1349">Unavailable: ${h(unavailable.join(', '))}.</p>`:'';
 return `<section class="card quick-alerts1348"><div class="card-header"><h3>Historical Breakout Alerts</h3></div>${alerts||((r.breakouts||[]).some(row=>row.high||row.low)?'<p>No confirmed breakout or breakdown in available periods.</p>':'<p>Breakout data unavailable.</p>')}${missing}</section>`;
}
function quickStructure1349(st){
 st=st||{};const state=st.state||'unavailable',tone=state==='bullish'?'semantic-high1322':state==='bearish'?'semantic-low1322':'';
 const desc={bullish:'Higher Highs and Higher Lows indicate a bullish daily structure.',bearish:'Lower Highs and Lower Lows indicate a bearish daily structure.',sideways:'Highs and lows are within 0.5% of the preceding session, indicating a sideways daily structure.',mixed:'Highs and lows do not align in one direction; the daily structure is mixed.',unavailable:'Not enough complete consecutive daily records to determine the structure.'};
 let duration=st.sessions?`<p>Current ${h(state)} structure: ${st.partial?'at least ':''}${h(fmtInt(st.sessions))} consecutive ${st.sessions===1?'session':'sessions'}.</p>`:'';
 let prev=st.previous?`<p>The previous ${h(st.previous.state)} structure lasted ${st.previous.partial?'at least ':''}${h(fmtInt(st.previous.sessions))} ${st.previous.sessions===1?'session':'sessions'}.</p>`:'';
 let strength='';
 if(st.sessions && (state==='bullish'||state==='bearish'))strength=`<p>Trend strength: ${st.sessions===1?'developing':'sustained'} ${h(state)} alignment over ${st.partial?'at least ':''}${h(fmtInt(st.sessions))} ${st.sessions===1?'session':'sessions'}.</p>`;
 else if(st.sessions)strength='<p>Trend strength: no clear directional alignment.</p>';
 const labels={HH:'Higher High',HL:'Higher Low',LH:'Lower High',LL:'Lower Low'};
 const events=Object.entries(labels).map(([key,label])=>{const e=st.events?.[key];return `<div><span>Latest ${h(label)} (${key})</span><b class="${e?(key==='HH'||key==='HL'?'semantic-high1322':'semantic-low1322'):''}">${e?`${quickVal1343(e.price)} · ${quickDate1343(e.date)}`:'—'}</b></div>`}).join('');
 const level=(name,x)=>`<div><span>Previous session ${name}</span><b>${x?`${quickVal1343(x.price)} · ${quickDate1343(x.date)}`:'—'}</b></div>`;
 const sig=st.signal;let signal='<p>No identifiable BOS or CHoCH signal in available complete records.</p>';
 if(sig){const col=sig.direction==='bullish'?'semantic-high1322':'semantic-low1322';signal=`<p class="${col}"><b>Potential ${h(sig.direction)} ${h(sig.kind)}</b> · Close ${quickVal1343(sig.close)} on ${quickDate1343(sig.date)} crossed the previous ${sig.direction==='bullish'?'high':'low'} ${quickVal1343(sig.level)} from ${quickDate1343(sig.level_date)}.</p>`;}
 return `<section class="card quick-structure1349"><div class="card-header"><h3>Market Structure Analysis</h3></div><p class="${tone}"><b>${h(desc[state]||desc.unavailable)}</b></p>${duration}${prev}${strength}<div class="quick-structure-grid1349">${events}${level('high',st.relevant?.high)}${level('low',st.relevant?.low)}</div>${signal}<small>Daily comparison with the previous stored session; 0.5% similarity band. Signals are potential, not guaranteed.</small></section>`;
}
// v1.3.90: one Futures card per traded month from the current month
// forward (r.futures_cards, chronological — December, January,
// February, …), each rendered exactly like the single December card
// was; no traded futures month means no Futures card, no placeholder
// and no empty box. Screen order: Ready first, then the futures
// months. The grid class carries the symbol-card count
// (quick-cards-count1390-N) so styles.css can share the row equally
// between the symbol cards (1, 2, 3 or 4 across). Since v1.3.95 the
// Technical Analysis, Unusual Movement and Volume Change cards are
// always fixed below the symbol-cards row, whatever the count.
function quickCardsHtml1390(r){
 const futuresCards=Array.isArray(r.futures_cards)?r.futures_cards:[];
 const symbolCards=1+futuresCards.length;
 const countClass=futuresCards.length?` quick-has-futures1387 quick-cards-count1390-${symbolCards>=5?'many':symbolCards}`:'';
 return `<div class="quick-cards1343${countClass}">${smallSymbolCard1321(r.card,{},{hideSelectedSessions:true,quickViewRows:true,extraHtml:`<section class="small-window1321 quick-session-hl1397" id="quickSessionHighLow1397">${quickSessionHighLowHtml1397(r)}</section>`})}${futuresCards.map(c=>smallSymbolCard1321(c,{},{hideSelectedSessions:true,futuresCard:true,quickViewRows:true})).join('')}<div class="quick-side1347"><section class="card"><div class="card-header"><h3>Technical Analysis</h3></div><div class="quick-tech1343">${quickRsiCell1343(r.technical)}${metric1321('EMA 200',quickVal1343(r.technical?.ema200))}${['R1','R2','R3'].map(k=>metric1321(k,quickVal1343(r.technical?.pivots?.[k]),'pos')).join('')}${metric1321('Daily Pivot',quickVal1343(r.technical?.pivots?.P))}${['S1','S2','S3'].map(k=>metric1321(k,quickVal1343(r.technical?.pivots?.[k]),'neg')).join('')}</div></section>${quickMovementCard1346(r)}${quickVolume1348(r.volume_comparison)}</div></div>`;
}
async function renderQuickView1343(container,ticket){
 const current=()=>currentViewRender(container,ticket)&&state.currentView==='market'&&state.market.tab==='quickView';
 const meta=await panelGet1322('/api/v139/market/quick-view/meta');if(!current())return;
 if(!meta.symbols.some(x=>x.symbol===quickView1343.symbol))quickView1343.symbol=meta.symbols.find(x=>x.has_history)?.symbol||meta.symbols[0]?.symbol||'';
 const requested=quickView1343.symbol;
 let html=marketTabs1321('quickView')+`<section class="card filter-bar panels-filter1321 quick-filter1346"><label>Symbol <select id="quickSymbol1343" aria-label="Symbol" data-searchable onchange="quickViewSelect1343(this.value)" ${requested?'':'disabled'}>${meta.symbols.map(x=>`<option value="${h(x.symbol)}" ${x.symbol===requested?'selected':''}>${h(x.symbol)}${x.company?' · '+h(x.company):''}</option>`).join('')}</select></label><label class="quick-sessions1346">Number of Sessions <input id="quickSessions1346" type="number" min="1" step="1" inputmode="numeric" value="${h(quickView1343.sessions)}" oninput="quickSessionUpdate1346(this)" aria-describedby="quickSessionResult1346"></label><div id="quickSessionResult1346" class="quick-session-result1346" aria-live="polite"></div></section>`;
 if(!requested){container.innerHTML=html+'<section class="card">No imported symbols available.</section>';enhanceWorkspace();quickSessionUpdate1346(document.getElementById('quickSessions1346'));return;}
 container.innerHTML=html+(typeof skeleton139==='function'?skeleton139('Loading symbol data…'):'<section class="card" role="status">Loading symbol data…</section>');enhanceWorkspace();quickView1343.report=null;quickSessionUpdate1346(document.getElementById('quickSessions1346'));
 const r=await panelGet1322('/api/v139/market/quick-view/'+encodeURIComponent(requested));if(!current()||requested!==quickView1343.symbol)return;
 // Preserve edits made to the input during the request.
 quickView1343.report=r;
 html+=`<section class="card quick-title1343"><div class="card-header"><h3>${h(r.symbol)} · ${h(r.company||'Company unavailable')}</h3></div>${(typeof aliasBanner1339==='function'&&r.alias_info)?aliasBanner1339(r.alias_info):(typeof previousSymbolLine1339==='function'?previousSymbolLine1339(r.symbol):'')}${typeof splitInfoHtml1339==='function'?splitInfoHtml1339(r.symbol):''}<div class="quick-dates1343"><span>First Available Record Date: <b>${quickDate1343(r.first)}</b></span><span>Last Available Record Date: <b>${quickDate1343(r.last)}</b></span></div></section>`;
 html+=quickCardsHtml1390(r);
 html+=quickBreakouts1348(r);
 if(r.top10){html+=`<p class="quick-rank1343"><b>${h(r.symbol)}</b> · Top 10 by imported volume · Rank ${h(String(r.top10.rank))} · ${h(fmtInt(r.top10.volume))} ${plural1339(r.top10.volume,'share')} · ${quickDate1343(r.market_date)}</p>`;}
 if(r.top5_blocks?.length){html+=`<div class="quick-top5-grid1347">${r.top5_blocks.map(renderTop5Block1344).join('')}</div>`;}
 html+=quickStructure1349(r.structure);
 const metrics=[['max_high','Maximum High','pos'],['max_close','Maximum Closing','pos'],['min_low','Minimum Low','neg'],['min_close','Minimum Closing','neg'],['max_average','Maximum Average',''],['min_average','Minimum Average',''],['max_volume','Maximum Volume',''],['min_volume','Minimum Volume','']];
 const headings=metrics.map(([,label])=>`<th scope="col" class="num">${h(label)}</th>`).join('');
 const labels=['7 Days','14 Days','30 Days','90 Days','180 Days','1 Year','All-Time High Since 1 October 2023','All-Time High Since 27 February 2026'];
 const rows=labels.map((label,i)=>{const row=r.ranges[i];const cells=metrics.map(([key,,tone])=>{const val=row?.metrics?.[key];return `<td class="num"><span class="quick-value1344 ${val?.value==null?'':tone}">${quickVal1343(val?.value,key.includes('volume'))}</span><small class="quick-date1344">${quickDate1343(val?.date)}</small></td>`}).join('');return `<tr><th scope="row">${h(label)}</th>${cells}<td class="num ${row?.upper_lock_coverage?.count==null?'':'pos'}">${quickLock1345(row?.upper_lock_coverage,'pos')}</td><td class="num ${row?.lower_lock_coverage?.count==null?'':'neg'}">${quickLock1345(row?.lower_lock_coverage,'neg')}</td></tr>`;}).join('');
 html+=`<section class="card"><div class="card-header"><h3>Historical Price and Volume Analysis</h3><span>Through ${quickDate1343(r.last)} · Scroll to see all columns →</span></div><div class="table-wrap quick-table1343" tabindex="0" role="region" aria-label="Scrollable historical price and volume statistics"><table class="data-table"><thead><tr><th scope="col">Historical Range</th>${headings}<th scope="col" class="num">Upper Lock Count<br><small>Est. touch</small></th><th scope="col" class="num">Lower Lock Count<br><small>Est. touch</small></th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
 container.innerHTML=html;enhanceWorkspace();if(typeof shareSplitsRefreshCloses1339==='function')shareSplitsRefreshCloses1339();const input=document.getElementById('quickSessions1346');input.value=quickView1343.sessions;quickSessionUpdate1346(input);
}
