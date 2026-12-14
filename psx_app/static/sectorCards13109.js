/* Sector Cards (v1.3.109). Muhammad asked on 13 Dec 2026 with a
   KPI-card reference image: sector filter, one card per company,
   maximum four per row wrapping below (no scrollbar), icon +
   symbol on top, close rate, last-day change in rupees with the
   percentage in brackets (green/red text with a light shade), and
   a small two-year (2025-2026) line chart. Icons are designed
   monogram badges, not hotlinked logos. Data via
   /api/v139/market/sector-cards. */
const sectorCards13109={sector:'',report:null,period:'daily'};
const SC_PERIODS13110=[['daily','DoD','Day over Day'],['week','WoW','Week over Week'],['month','MoM','Month over Month'],['quarter','QoQ','Quarter over Quarter'],['year','YoY','Year over Year']];
function sectorCardsPeriod13110(period){
 sectorCards13109.period=period;
 document.querySelectorAll('.sc-period-btn13110').forEach(b=>b.classList.toggle('active',b.dataset.period===period));
 const grid=document.querySelector('.sc-grid13109');
 if(!grid||!sectorCards13109.report)return;
 grid.innerHTML=sectorCards13109.report.cards.map(scCard13109).join('');
 grid.querySelectorAll('.sc-card13109').forEach((card,i)=>{
  card.style.animationDelay=(i%8)*45+'ms';
  card.classList.remove('sc-flip13110');void card.offsetWidth;card.classList.add('sc-flip13110');
 });
}
function sectorCardsSelect13109(select){sectorCards13109.sector=select.value;renderSectorCards13109(document.getElementById('viewContainer'));}
function scIcon13109(symbol){
 let hash=0;
 for(let i=0;i<symbol.length;i++)hash=(hash*31+symbol.charCodeAt(i))%360;
 const initials=symbol.replace(/[^A-Z]/g,'').slice(0,2)||symbol.slice(0,2);
 return `<span class="sc-icon13109" style="background:hsl(${hash} 55% 38%)" aria-hidden="true">${h(initials)}</span>`;
}
function scChart13109(history,tone){
 if(!history||history.length<2)return '<p class="muted">No 2025-2026 history.</p>';
 const w=280,hgt=64,values=history.map(p=>p[1]);
 const min=Math.min(...values),max=Math.max(...values),span=(max-min)||1;
 const pts=values.map((v,i)=>`${(i/(values.length-1)*w).toFixed(1)},${(hgt-4-((v-min)/span)*(hgt-10)).toFixed(1)}`).join(' ');
 const area=`0,${hgt} ${pts} ${w},${hgt}`;
 const first=history[0][0],last=history[history.length-1][0];
 return `<svg class="sc-chart13109" viewBox="0 0 ${w} ${hgt}" preserveAspectRatio="none" aria-hidden="true"><polygon points="${area}" fill="${tone}" opacity="0.14"/><polyline points="${pts}" fill="none" stroke="${tone}" stroke-width="1.8"/></svg>
<div class="sc-chart-labels13109"><span>${h(first.slice(0,7))}</span><span>Historical Prices</span><span>${h(last.slice(0,7))}</span></div>`;
}
function scCard13109(card){
 const period=(card.periods&&card.periods[sectorCards13109.period])||null;
 const chg=period?period.change:null,pct=period?period.change_pct:null;
 const up=chg!=null&&chg>0,down=chg!=null&&chg<0;
 const tone=up?'var(--pos-green)':down?'var(--neg-red)':'var(--text-muted)';
 const shade=up?'sc-up13109':down?'sc-down13109':'';
 const change=chg==null?'Not available'
  :`${chg>0?'+':chg<0?'\u2212':''}Rs ${fmtNum(Math.abs(chg))} (${pct>0?'+':pct<0?'\u2212':''}${fmtNum(Math.abs(pct))}%) ${up?'\u2197':down?'\u2198':''}`;
 const base=period&&period.base_date?`<div class="sc-base13110">vs Rs ${fmtNum(period.base_close)} on ${h(fmtDate(period.base_date))}</div>`:'';
 return `<article class="sc-card13109 ${shade}">
<div class="sc-head13109">${scIcon13109(card.symbol)}<div><strong>${h(card.symbol)}</strong><small>${h(card.company||card.sector||'')}</small></div></div>
<div class="sc-close13109">${card.close==null?'Not available':'Rs '+fmtNum(card.close)}</div>
<div class="sc-change13109" style="color:${tone}">${change}</div>${base}
${scChart13109(card.history,tone)}
</article>`;
}
async function renderSectorCards13109(container,ticket){
 ticket=ticket||beginViewRender(container);
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='sectorCards';
 let html=marketTabs1321('sectorCards');
 try{
  const url='/api/v139/market/sector-cards'+(sectorCards13109.sector?`?sector=${encodeURIComponent(sectorCards13109.sector)}`:'');
  sectorCards13109.report=await panelGet1322(url);
  if(!current())return;
  const r=sectorCards13109.report;
  if(!r||r.status!=='OK'){
   html+=`<section class="card"><div class="card-header"><h3>Sector Cards</h3></div><p>No sector reference data is available.</p></section>`;
   if(current()){container.innerHTML=html;enhanceWorkspace();}
   return;
  }
  sectorCards13109.sector=r.sector;
  html+=`<section class="card"><div class="card-header"><h3>Sector Cards - ${h(r.sector||'')}</h3><span>${h(fmtDate(r.as_of))} · ${fmtInt(r.cards.length)} companies</span></div>
<div class="pos-filters13106"><label>Sector <select onchange="sectorCardsSelect13109(this)">
${(r.sectors||[]).map(s=>`<option value="${h(s.sector)}" ${s.sector===r.sector?'selected':''}>${h(s.sector)} (${fmtInt(s.symbols)})</option>`).join('')}
</select></label>
<span class="sc-periods13110">${SC_PERIODS13110.map(([key,label,full])=>`<button type="button" title="${full}" class="sc-period-btn13110 ${sectorCards13109.period===key?'active':''}" data-period="${key}" onclick="sectorCardsPeriod13110('${key}')">${label}</button>`).join('')}</span>
</div>
<div class="sc-grid13109">${r.cards.map(scCard13109).join('')}</div>
</section>`;
  if(current()){container.innerHTML=html;enhanceWorkspace();}
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Sector Cards</h3></div><p>${h(error.message||'Could not load sector cards.')}</p></section>`;enhanceWorkspace();}
 }
}
