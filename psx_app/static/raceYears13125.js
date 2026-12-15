/* Race Chart by Years (v1.3.125). Muhammad, 15 Dec 2026: same as
   Race Chart with same filters, but select calendar years (at
   least four, e.g. 2023 2024 2025 2026) and show one smaller
   animated race per year, two side by side, so the top shares of
   each year can be compared after the race. */
const raceYears13125={universe:'kse100',sector:'__ALL__',years:[2023,2024,2025,2026],top:15,report:null,frame:0,playing:false,raf:null,speed:1,rows:{}};
const RY_ROW_H13125=22;
function ryStop13125(){raceYears13125.playing=false;if(raceYears13125.raf){cancelAnimationFrame(raceYears13125.raf);raceYears13125.raf=null;}const b=document.getElementById('ryPlay13125');if(b)b.textContent='▶ Play';}
function ryValuesAt13125(frames,pos){
 const i=Math.max(0,Math.min(frames.length-1,Math.floor(pos)));
 const j=Math.min(frames.length-1,i+1);
 const t=Math.max(0,Math.min(1,pos-i));
 const a=frames[i].values,b=frames[j].values;const out={};
 for(const sym in a){const bv=(sym in b)?b[sym]:a[sym];out[sym]=a[sym]+(bv-a[sym])*t;}
 for(const sym in b){if(!(sym in a))out[sym]=b[sym]*t;}
 return {values:out,date:t<0.5?frames[i].date:frames[j].date};
}
function ryDraw13125(){
 const r=raceYears13125.report;if(!r)return;
 const maxFrames=Math.max(1,...r.years_data.map(y=>y.frames.length));
 const pos=Math.max(0,Math.min(maxFrames-1,raceYears13125.frame));
 const scrub=document.getElementById('ryScrub13125');
 if(scrub&&document.activeElement!==scrub){scrub.max=maxFrames-1;scrub.value=pos;}
 for(const yd of r.years_data){
  const box=document.getElementById('ryBars13125-'+yd.year);if(!box||!yd.frames.length)continue;
  const p=Math.min(pos,yd.frames.length-1);
  const {values,date}=ryValuesAt13125(yd.frames,p);
  const rows=Object.entries(values).sort((x,y)=>y[1]-x[1]).slice(0,raceYears13125.top);
  const max=Math.max(10,...rows.map(x=>Math.abs(x[1])));
  const dateEl=document.getElementById('ryDate13125-'+yd.year);if(dateEl)dateEl.textContent=fmtDate(date);
  box.style.height=(rows.length*RY_ROW_H13125)+'px';
  const map=raceYears13125.rows[yd.year]||(raceYears13125.rows[yd.year]=new Map());
  const seen=new Set();
  rows.forEach(([sym,pct],rank)=>{
   seen.add(sym);
   let el=map.get(sym);
   if(!el||!box.contains(el)){
    el=document.createElement('div');el.className='rc-row13119 ry-row13125';
    const meta=(r.symbols||{})[sym]||{};
    el.innerHTML=`<span class="rc-rank13119"></span><span class="rc-sym13119" title="${h(meta.company||'')}">${h(sym)}</span><span class="rc-track13119"><span class="rc-bar13119"></span></span><span class="rc-val13119"></span>`;
    box.appendChild(el);map.set(sym,el);
   }
   el.style.transform=`translateY(${rank*RY_ROW_H13125}px)`;
   el.style.opacity='1';el.style.zIndex=String(100-rank);
   el.querySelector('.rc-rank13119').textContent=rank+1;
   const bar=el.querySelector('.rc-bar13119');
   bar.style.width=Math.max(1.5,Math.abs(pct)/max*100)+'%';
   bar.style.background=pct<0?'#F63131':rcColor13119(sym);
   const val=el.querySelector('.rc-val13119');
   val.textContent=(pct>=0?'+':'')+fmtNum(pct)+'%';
   val.style.color=pct<0?'#F63131':'#03D815';
  });
  for(const [sym,el] of map){if(!seen.has(sym)&&box.contains(el))el.style.opacity='0';}
  const lead=document.getElementById('ryLead13125-'+yd.year);
  if(lead&&rows.length){const [sym,pct]=rows[0];lead.textContent=`Leader: ${sym} ${pct>=0?'+':''}${fmtNum(pct)}% in ${yd.year}`;}
 }
}
function ryPlay13125(){
 const r=raceYears13125.report;if(!r||!r.years_data.length)return;
 if(raceYears13125.playing){ryStop13125();return;}
 const maxFrames=Math.max(...r.years_data.map(y=>y.frames.length));
 if(raceYears13125.frame>=maxFrames-1)raceYears13125.frame=0;
 raceYears13125.playing=true;
 const b=document.getElementById('ryPlay13125');if(b)b.textContent='⏸ Pause';
 let last=performance.now();
 const step=(now)=>{
  if(!raceYears13125.playing)return;
  const dt=(now-last)/1000;last=now;
  raceYears13125.frame+=dt*raceYears13125.speed/0.9;
  if(raceYears13125.frame>=maxFrames-1){raceYears13125.frame=maxFrames-1;ryDraw13125();ryStop13125();return;}
  ryDraw13125();
  raceYears13125.raf=requestAnimationFrame(step);
 };
 raceYears13125.raf=requestAnimationFrame(step);
}
function ryRestart13125(){ryStop13125();raceYears13125.frame=0;ryDraw13125();}
function ryScrub13125(el){ryStop13125();raceYears13125.frame=Number(el.value);ryDraw13125();}
function rySpeed13125(el){raceYears13125.speed=Number(el.value);}
function ryFilter13125(changed){
 const uni=document.getElementById('ryUniverse13125');
 const sec=document.getElementById('rySector13125');
 if(changed==='sector'&&sec&&sec.value!=='__ALL__'&&uni)uni.value='sector';
 raceYears13125.universe=uni?uni.value:'kse100';
 raceYears13125.sector=sec?sec.value:'__ALL__';
 raceYears13125.top=Number(document.getElementById('ryTop13125').value);
 const checked=[...document.querySelectorAll('.ry-year13125:checked')].map(el=>Number(el.value)).sort((a,b)=>a-b);
 if(checked.length)raceYears13125.years=checked.slice(0,8);
 ryStop13125();raceYears13125.frame=0;raceYears13125.rows={};
 renderRaceYears13125(document.getElementById('viewContainer'),raceYears13125.ticket);
}
async function renderRaceYears13125(container,ticket){
 if(ticket!==undefined)raceYears13125.ticket=ticket;
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='raceYears';
 let html=marketTabs1321('raceYears');
 try{
  const q=new URLSearchParams({universe:raceYears13125.universe,years:raceYears13125.years.join(',')});
  if(raceYears13125.universe==='sector')q.set('sector',raceYears13125.sector||'__ALL__');
  raceYears13125.report=await panelGet1322('/api/v139/market/race-chart-by-years?'+q.toString());
  if(!current())return;
  const r=raceYears13125.report;
  const uniLabel={kse100:'KSE-100 Index',all:'KSE All Share',kse30:'KSE-30 Index',sector:'Sector-wise'}[r.universe||raceYears13125.universe];
  const sectorLabel=r.universe==='sector'?(r.sector==='__ALL__'||!r.sector?'All Sectors':r.sector):null;
  const thisYear=new Date().getFullYear();
  const allYears=[];for(let y=2016;y<=thisYear;y++)allYears.push(y);
  html+=`<section class="card"><div class="card-header"><h3>Race Chart by Years - ${h(uniLabel)}${sectorLabel?' - '+h(sectorLabel):''}</h3></div>
<div class="pos-filters13106">
<label>Universe <select id="ryUniverse13125" onchange="ryFilter13125('universe')">
${[['kse100','KSE-100 Index'],['all','KSE All Share'],['kse30','KSE-30 Index'],['sector','Sector-wise']].map(([v,l])=>`<option value="${v}" ${raceYears13125.universe===v?'selected':''}>${l}</option>`).join('')}
</select></label>
<label>Sector <select id="rySector13125" onchange="ryFilter13125('sector')"><optgroup label="Sectors"><option value="__ALL__" ${raceYears13125.sector==='__ALL__'?'selected':''}>All Sectors</option>${(r.sectors||[]).map(s=>`<option value="${h(s)}" ${s===raceYears13125.sector?'selected':''}>${h(s)}</option>`).join('')}</optgroup></select></label>
<label>Top <select id="ryTop13125" onchange="ryFilter13125('top')">
${[10,15,20].map(v=>`<option value="${v}" ${raceYears13125.top===v?'selected':''}>${v}</option>`).join('')}
</select></label>
<button type="button" id="ryPlay13125" onclick="ryPlay13125()">▶ Play</button>
<button type="button" onclick="ryRestart13125()">↺ Restart</button>
<label>Speed <select onchange="rySpeed13125(this)">${[0.25,0.5,1,2,4].map(v=>`<option value="${v}" ${raceYears13125.speed===v?'selected':''}>${v}×</option>`).join('')}</select></label>
</div>
<div class="ry-years13125"><span>Years:</span>${allYears.map(y=>`<label><input type="checkbox" class="ry-year13125" value="${y}" ${raceYears13125.years.includes(y)?'checked':''} onchange="ryFilter13125('years')"> ${y}</label>`).join('')}</div>
<div class="ry-grid13125">
${r.years_data.map(yd=>`<div class="ry-panel13125"><div class="ry-head13125"><strong>${yd.year}</strong><span id="ryDate13125-${yd.year}"></span></div><div class="rc-lead13119" id="ryLead13125-${yd.year}"></div><div id="ryBars13125-${yd.year}" class="rc-bars13119"></div></div>`).join('')}
</div>
<input type="range" id="ryScrub13125" class="rc-scrub13119" min="0" max="11" step="0.01" value="0" oninput="ryScrub13125(this)">
<p class="rc-note13119">Each chart is one calendar year: every bar is the share's percentage growth within that year, month by month, split-adjusted. Select at least four years to compare which shares were on top in each year.</p>
</section>`;
  container.innerHTML=html;enhanceWorkspace();raceYears13125.rows={};ryDraw13125();
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Race Chart by Years</h3></div><p>${h(error.message||'Could not load race chart by years.')}</p></section>`;enhanceWorkspace();}
 }
}
