/* Heat Map: close-to-close price change for one date or period. Price only. */
const heatMap1350={date:'',period:'day',scope:'all',sector:''};
function heatMapSet1350(key,value){heatMap1350[key]=value;marketRefresh139();}
function heatMapStep1350(dir){
 const dates=heatMap1350.dates||[];const i=dates.indexOf(heatMap1350.date);const next=dates[i-dir];
 if(next){heatMap1350.date=next;marketRefresh139();}
}
function heatMapTile1350(m,periodLabel){
 // Colour and label follow the displayed 2-decimal value: -0.001% is 0.00%,
 // grey and unchanged, not red and down.
 const pct=m.pct==null?null:Math.round(m.pct*100)/100;
 let style='';
 if(pct!=null&&pct!==0){
  const alpha=Math.min(0.85,0.18+Math.abs(pct)*0.067).toFixed(2);
  const rgb=pct>0?'3,216,21':'246,49,49';
  style=`background:rgba(${rgb},${alpha});color:${alpha>0.5?'#fff':'inherit'}`;
 }
 const label=pct==null?'No data':`${pct>0?'+':''}${fmtNum(pct)}%`;
 const title=`${m.symbol}${m.company?' · '+m.company:''} · Close ${m.close==null?'Not available':fmtNum(m.close)} · ${periodLabel} change ${label}${m.baseline_date?' · vs '+fmtDate(m.baseline_date):''}`;
 return `<button class="heat-tile1350" style="${style}" title="${h(title)}" aria-label="${h(title)}" onclick="setExplorerSymbol('${h(m.symbol)}');marketTab1321('quickView')"><b>${h(m.symbol)}</b><span>${h(label)}</span></button>`;
}
function heatMapFilter1350(s,meta,sectors){
 const first=meta.dates.at(-1),last=meta.dates[0];
 const idx=meta.dates.indexOf(s.date);
 return `<section class="card filter-bar panels-filter1321 heat-filter1350"><label>Trading date <input type="date" min="${h(first)}" max="${h(last)}" value="${h(s.date)}" onchange="heatMapSet1350('date',this.value)"/></label><div class="daily-date-controls1332"><button class="btn btn-secondary" onclick="heatMapStep1350(1)" ${idx>=meta.dates.length-1?'disabled':''}>Previous stored date</button><button class="btn btn-secondary" onclick="heatMapStep1350(-1)" ${idx<=0?'disabled':''}>Next stored date</button></div><label>Period <select onchange="heatMapSet1350('period',this.value)">${[['day','Day'],['week','Weekly'],['month','Monthly'],['quarter','Quarterly'],['year','Yearly']].map(([v,l])=>`<option value="${v}" ${s.period===v?'selected':''}>${l}</option>`).join('')}</select></label><label>Heat map <select onchange="heatMapSet1350('scope',this.value)">${[['all','KSE All'],['kse100','KSE-100'],['sector','Sector']].map(([v,l])=>`<option value="${v}" ${s.scope===v?'selected':''}>${l}</option>`).join('')}</select></label>${s.scope==='sector'?`<label>Sector <select onchange="heatMapSet1350('sector',this.value)">${sectors.map(x=>`<option value="${h(x.sector)}" ${x.sector===s.sector?'selected':''}>${h(x.sector)} (${fmtInt(x.symbols)})</option>`).join('')}</select></label>`:''}</section>`;
}
async function renderHeatMap1350(container,ticket){
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='heatMap';
 const s=heatMap1350;
 let html=marketTabs1321('heatMap');
 const meta=await panelGet1322('/api/v139/market/meta');if(!current())return;
 if(!meta.dates.length){container.innerHTML=html+'<section class="card">No imported cash prices available.</section>';enhanceWorkspace();return;}
 s.dates=meta.dates;
 if(!s.date||!meta.dates.includes(s.date))s.date=meta.dates[0];
 let r;
 if(s.scope==='sector'&&!s.sector){
  // No sector chosen yet: the full sector list comes from the heat-map
  // response itself, so fetch once without a sector to learn it.
  const all=await panelGet1322('/api/v139/market/heat-map?date='+encodeURIComponent(s.date)+'&period='+encodeURIComponent(s.period)+'&scope=all');if(!current())return;
  if(all.status==='NO_DATA'){container.innerHTML=html+'<section class="card">No imported cash prices available.</section>';enhanceWorkspace();return;}
  s.sector=(all.sectors[0]||{}).sector||'';
  if(!s.sector){container.innerHTML=html+'<section class="card"><h3>Sector reference required</h3><p>Import the company reference with sector data through the existing reference import.</p></section>';enhanceWorkspace();return;}
 }
 const params=new URLSearchParams({date:s.date,period:s.period,scope:s.scope});
 if(s.scope==='sector'&&s.sector)params.set('sector',s.sector);
 r=await panelGet1322('/api/v139/market/heat-map?'+params);if(!current())return;
 const periodLabel={day:'Day',week:'Week',month:'Month',quarter:'Quarter',year:'Year'}[s.period];
 if(r.status==='NO_DATA'){container.innerHTML=html+'<section class="card">No imported cash prices available.</section>';enhanceWorkspace();return;}
 if(r.status==='NO_REFERENCE'){container.innerHTML=html+'<section class="card"><h3>Sector reference required</h3><p>Import the company reference with sector data through the existing reference import.</p></section>';enhanceWorkspace();return;}
 html+=heatMapFilter1350(s,meta,r.sectors||[]);
 const c=r.counts;
 const scopeLabel=s.scope==='all'?'KSE All':s.scope==='kse100'?'KSE-100':s.sector||'Sector';
 html+=`<section class="card heat-summary1350"><div class="card-header"><h3>${h(scopeLabel)} · ${h(periodLabel)} heat map</h3><span>${h(fmtDate(r.as_of))}${r.as_of!==s.date?` · showing nearest stored date on or before ${h(fmtDate(s.date))}`:''}</span></div><p><b class="pos">${fmtInt(c.up)} up</b> · <b class="neg">${fmtInt(c.down)} down</b> · ${fmtInt(c.unchanged)} unchanged · ${fmtInt(c.no_data)} no data · ${fmtInt(c.with_data)} of ${fmtInt(c.total)} with prices${s.scope==='kse100'?` · ${fmtInt(r.membership)} members in the imported KSE-100 list`:''}</p></section>`;
 const groups=new Map();
 for(const m of r.members){
  const key=m.sector||'Unclassified';
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(m);
 }
 for(const [sector,members] of [...groups.entries()].sort((a,b)=>a[0].localeCompare(b[0]))){
  const rp=m=>m.pct==null?null:Math.round(m.pct*100)/100;
  const up=members.filter(m=>rp(m)!=null&&rp(m)>0).length,down=members.filter(m=>rp(m)!=null&&rp(m)<0).length,unch=members.filter(m=>rp(m)===0).length;
  html+=`<section class="card heat-group1350"><div class="card-header"><h3>${h(sector)}</h3><span>${members.length===1?'1 symbol':fmtInt(members.length)+' symbols'} · ${fmtInt(up)} up · ${fmtInt(down)} down${unch?` · ${fmtInt(unch)} unchanged`:''}</span></div><div class="heat-grid1350">${members.map(m=>heatMapTile1350(m,periodLabel)).join('')}</div></section>`;
 }
 html+=`<section class="card"><p class="panels-note1321">Close-to-close % change. Day compares with the previous close; Weekly, Monthly, Quarterly and Yearly compare with the last stored close on or before 7 days, 1 month, 3 months or 12 months earlier. KSE-100 membership is the imported static list; historical reconstitutions are not modelled. Missing prices are shown as no data, never estimated. Click a tile to open that symbol in Quick View.</p><div class="heat-legend1350"><span><i style="background:rgba(3,216,21,.85)"></i>Up</span><span><i style="background:rgba(246,49,49,.85)"></i>Down</span><span><i style="background:var(--bg-card-alt)"></i>No data / unchanged</span></div></section>`;
 container.innerHTML=html;enhanceWorkspace();
}
