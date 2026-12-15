/* Animated Race Bar Chart (v1.3.119; smooth motion v1.3.121).
   Muhammad asked 15 Dec 2026: race bars showing which share grew
   how many percent over the years, universes KSE-100 / KSE All /
   KSE-30 / sector-wise, year filter, All Sectors option, and a
   smooth continuous animation (not click-click steps). Bars are
   persistent nodes interpolated between month-end frames with
   requestAnimationFrame; ranks slide via transform. */
const raceChart13119={universe:'kse100',sector:'__ALL__',years:5,top:15,report:null,frame:0,playing:false,raf:null,speed:1,rows:new Map()};
const RC_COLORS13119=['#03D815','#2f9e44','#1971c2','#e8590c','#7048e8','#0ca678','#d6336c','#f08c00','#1098ad','#5f3dc4','#2b8a3e','#1864ab','#a61e4d','#e67700','#087f5b','#364fc7','#c2255c','#66a80f','#0b7285','#862e9c'];
const RC_ROW_H13119=30;
function rcColor13119(sym){let n=0;for(const ch of sym)n=(n*31+ch.charCodeAt(0))>>>0;return RC_COLORS13119[n%RC_COLORS13119.length];}
function rcStop13119(){raceChart13119.playing=false;if(raceChart13119.raf){cancelAnimationFrame(raceChart13119.raf);raceChart13119.raf=null;}const b=document.getElementById('rcPlay13119');if(b)b.textContent='▶ Play';}
function rcValuesAt13119(pos){
 const frames=raceChart13119.report.frames;
 const i=Math.max(0,Math.min(frames.length-1,Math.floor(pos)));
 const j=Math.min(frames.length-1,i+1);
 const t=Math.max(0,Math.min(1,pos-i));
 const a=frames[i].values,b=frames[j].values;
 const out={};
 for(const sym in a){const bv=(sym in b)?b[sym]:a[sym];out[sym]=a[sym]+(bv-a[sym])*t;}
 for(const sym in b){if(!(sym in a))out[sym]=b[sym]*t;}
 return {values:out,date:t<0.5?frames[i].date:frames[j].date};
}
function rcDraw13119(pos){
 const r=raceChart13119.report;const box=document.getElementById('rcBars13119');if(!r||!box)return;
 const frames=r.frames||[];if(!frames.length){box.innerHTML='<p>No data for this selection.</p>';return;}
 if(pos===undefined)pos=raceChart13119.frame;
 pos=Math.max(0,Math.min(frames.length-1,pos));
 const {values,date}=rcValuesAt13119(pos);
 const rows=Object.entries(values).sort((x,y)=>y[1]-x[1]).slice(0,raceChart13119.top);
 const max=Math.max(10,...rows.map(x=>Math.abs(x[1])));
 const dateEl=document.getElementById('rcDate13119');if(dateEl)dateEl.textContent=fmtDate(date);
 const scrub=document.getElementById('rcScrub13119');if(scrub&&document.activeElement!==scrub){scrub.max=frames.length-1;scrub.value=pos;}
 box.style.height=(rows.length*RC_ROW_H13119)+'px';
 const seen=new Set();
 rows.forEach(([sym,pct],rank)=>{
  seen.add(sym);
  let el=raceChart13119.rows.get(sym);
  if(!el||!box.contains(el)){
   el=document.createElement('div');el.className='rc-row13119';
   const meta=(r.symbols||{})[sym]||{};
   el.innerHTML=`<span class="rc-rank13119"></span><span class="rc-sym13119" title="${h(meta.company||'')}">${h(sym)}</span><span class="rc-track13119"><span class="rc-bar13119"></span></span><span class="rc-val13119"></span>`;
   box.appendChild(el);raceChart13119.rows.set(sym,el);
  }
  el.style.transform=`translateY(${rank*RC_ROW_H13119}px)`;
  el.style.opacity='1';el.style.zIndex=String(100-rank);
  el.querySelector('.rc-rank13119').textContent=rank+1;
  const bar=el.querySelector('.rc-bar13119');
  bar.style.width=Math.max(1.5,Math.abs(pct)/max*100)+'%';
  bar.style.background=pct<0?'#F63131':rcColor13119(sym);
  const val=el.querySelector('.rc-val13119');
  val.textContent=(pct>=0?'+':'')+fmtNum(pct)+'%';
  val.style.color=pct<0?'#F63131':'#03D815';
 });
 for(const [sym,el] of raceChart13119.rows){if(!seen.has(sym)&&box.contains(el)){el.style.opacity='0';}}
 const lead=document.getElementById('rcLead13119');
 if(lead&&rows.length){const [sym,pct]=rows[0];const meta=(r.symbols||{})[sym]||{};lead.textContent=`Leader: ${sym} ${meta.company?'('+meta.company+') ':''}${pct>=0?'+':''}${fmtNum(pct)}% since ${fmtDate(r.start)}`;}
}
function rcPlay13119(){
 const r=raceChart13119.report;if(!r||!r.frames||!r.frames.length)return;
 if(raceChart13119.playing){rcStop13119();return;}
 if(raceChart13119.frame>=r.frames.length-1)raceChart13119.frame=0;
 raceChart13119.playing=true;
 const b=document.getElementById('rcPlay13119');if(b)b.textContent='⏸ Pause';
 let last=performance.now();
 const step=(now)=>{
  if(!raceChart13119.playing)return;
  const dt=(now-last)/1000;last=now;
  // One month-frame per 0.9s at 1x, interpolated continuously.
  raceChart13119.frame+=dt*raceChart13119.speed/0.9;
  if(raceChart13119.frame>=r.frames.length-1){raceChart13119.frame=r.frames.length-1;rcDraw13119();rcStop13119();return;}
  rcDraw13119();
  raceChart13119.raf=requestAnimationFrame(step);
 };
 raceChart13119.raf=requestAnimationFrame(step);
}
function rcRestart13119(){rcStop13119();raceChart13119.frame=0;rcDraw13119();}
function rcScrub13119(el){rcStop13119();raceChart13119.frame=Number(el.value);rcDraw13119();}
function rcSpeed13119(el){raceChart13119.speed=Number(el.value);}
function rcFilter13119(changed){
 const uni=document.getElementById('rcUniverse13119');
 const sec=document.getElementById('rcSector13119');
 if(changed==='sector'&&sec&&sec.value!=='__ALL__'&&uni)uni.value='sector';
 raceChart13119.universe=uni?uni.value:'kse100';
 raceChart13119.sector=sec?sec.value:'__ALL__';
 raceChart13119.years=Number(document.getElementById('rcYears13119').value);
 raceChart13119.top=Number(document.getElementById('rcTop13119').value);
 rcStop13119();raceChart13119.frame=0;raceChart13119.rows=new Map();
 renderRaceChart13119(document.getElementById('viewContainer'),raceChart13119.ticket);
}
async function renderRaceChart13119(container,ticket){
 if(ticket!==undefined)raceChart13119.ticket=ticket;
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='raceChart';
 let html=marketTabs1321('raceChart');
 try{
  const q=new URLSearchParams({universe:raceChart13119.universe,years:String(raceChart13119.years)});
  if(raceChart13119.universe==='sector')q.set('sector',raceChart13119.sector||'__ALL__');
  raceChart13119.report=await panelGet1322('/api/v139/market/race-chart?'+q.toString());
  if(!current())return;
  const r=raceChart13119.report;
  const uniLabel={kse100:'KSE-100 Index',all:'KSE All Share',kse30:'KSE-30 Index',sector:'Sector-wise'}[r.universe||raceChart13119.universe];
  const sectorLabel=r.universe==='sector'?(r.sector==='__ALL__'||!r.sector?'All Sectors':r.sector):null;
  html+=`<section class="card"><div class="card-header"><h3>Race Chart - ${h(uniLabel)}${sectorLabel?' - '+h(sectorLabel):''}</h3><span id="rcDate13119"></span></div>
<div class="pos-filters13106">
<label>Universe <select id="rcUniverse13119" onchange="rcFilter13119('universe')">
${[['kse100','KSE-100 Index'],['all','KSE All Share'],['kse30','KSE-30 Index'],['sector','Sector-wise']].map(([v,l])=>`<option value="${v}" ${raceChart13119.universe===v?'selected':''}>${l}</option>`).join('')}
</select></label>
<label>Sector <select id="rcSector13119" onchange="rcFilter13119('sector')"><optgroup label="Sectors"><option value="__ALL__" ${raceChart13119.sector==='__ALL__'?'selected':''}>All Sectors</option>${(r.sectors||[]).map(s=>`<option value="${h(s)}" ${s===raceChart13119.sector?'selected':''}>${h(s)}</option>`).join('')}</optgroup></select></label>
<label>Years <select id="rcYears13119" onchange="rcFilter13119('years')">
${[[1,'1 Year'],[2,'2 Years'],[3,'3 Years'],[5,'5 Years'],[10,'10 Years'],[0,'All (from 2016)']].map(([v,l])=>`<option value="${v}" ${raceChart13119.years===v?'selected':''}>${l}</option>`).join('')}
</select></label>
<label>Top <select id="rcTop13119" onchange="rcFilter13119('top')">
${[10,15,20].map(v=>`<option value="${v}" ${raceChart13119.top===v?'selected':''}>${v}</option>`).join('')}
</select></label>
<button type="button" id="rcPlay13119" onclick="rcPlay13119()">▶ Play</button>
<button type="button" onclick="rcRestart13119()">↺ Restart</button>
<label>Speed <select onchange="rcSpeed13119(this)">${[0.25,0.5,1,2,4].map(v=>`<option value="${v}" ${raceChart13119.speed===v?'selected':''}>${v}×</option>`).join('')}</select></label>
</div>
<div class="rc-lead13119" id="rcLead13119"></div>
<div id="rcBars13119" class="rc-bars13119"></div>
<input type="range" id="rcScrub13119" class="rc-scrub13119" min="0" max="0" step="0.01" value="0" oninput="rcScrub13119(this)">
<p class="rc-note13119">Each bar is the share's percentage growth from ${h(fmtDate(r.start))} to the date shown, month by month, split-adjusted. Press Play and watch the race.</p>
</section>`;
  container.innerHTML=html;enhanceWorkspace();raceChart13119.rows=new Map();rcDraw13119();
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Race Chart</h3></div><p>${h(error.message||'Could not load race chart.')}</p></section>`;enhanceWorkspace();}
 }
}
