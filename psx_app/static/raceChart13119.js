/* Animated Race Bar Chart (v1.3.119). Muhammad asked 15 Dec 2026:
   race bars showing which share grew how many percent over the
   years, universes KSE-100 / KSE All / KSE-30 / sector-wise, with
   a year filter. Month-end frames, split-adjusted. */
const raceChart13119={universe:'kse100',sector:'',years:5,top:15,report:null,frame:0,playing:false,timer:null,speed:1};
const RC_COLORS13119=['#03D815','#2f9e44','#1971c2','#e8590c','#7048e8','#0ca678','#d6336c','#f08c00','#1098ad','#5f3dc4','#2b8a3e','#1864ab','#a61e4d','#e67700','#087f5b','#364fc7','#c2255c','#66a80f','#0b7285','#862e9c'];
function rcColor13119(sym){let n=0;for(const ch of sym)n=(n*31+ch.charCodeAt(0))>>>0;return RC_COLORS13119[n%RC_COLORS13119.length];}
function rcStop13119(){raceChart13119.playing=false;if(raceChart13119.timer){clearInterval(raceChart13119.timer);raceChart13119.timer=null;}const b=document.getElementById('rcPlay13119');if(b)b.textContent='▶ Play';}
function rcDraw13119(){
 const r=raceChart13119.report;const box=document.getElementById('rcBars13119');if(!r||!box)return;
 const frames=r.frames||[];if(!frames.length){box.innerHTML='<p>No data for this selection.</p>';return;}
 raceChart13119.frame=Math.max(0,Math.min(raceChart13119.frame,frames.length-1));
 const fr=frames[raceChart13119.frame];
 const rows=Object.entries(fr.values).sort((a,b)=>b[1]-a[1]).slice(0,raceChart13119.top);
 const max=Math.max(10,...rows.map(x=>Math.abs(x[1])));
 const dateEl=document.getElementById('rcDate13119');if(dateEl)dateEl.textContent=fmtDate(fr.date);
 const scrub=document.getElementById('rcScrub13119');if(scrub){scrub.max=frames.length-1;scrub.value=raceChart13119.frame;}
 box.innerHTML=rows.map(([sym,pct],i)=>{
  const meta=(r.symbols||{})[sym]||{};
  const w=Math.max(1.5,Math.abs(pct)/max*100);
  const neg=pct<0;
  return `<div class="rc-row13119"><span class="rc-rank13119">${i+1}</span><span class="rc-sym13119" title="${h(meta.company||'')}">${h(sym)}</span><span class="rc-track13119"><span class="rc-bar13119" style="width:${w}%;background:${neg?'#F63131':rcColor13119(sym)}"></span></span><span class="rc-val13119" style="color:${neg?'#F63131':'#03D815'}">${pct>=0?'+':''}${fmtNum(pct)}%</span></div>`;
 }).join('');
 const lead=document.getElementById('rcLead13119');
 if(lead&&rows.length){const [sym,pct]=rows[0];const meta=(r.symbols||{})[sym]||{};lead.textContent=`Leader: ${sym} ${meta.company?'('+meta.company+') ':''}${pct>=0?'+':''}${fmtNum(pct)}% since ${fmtDate(r.start)}`;}
}
function rcPlay13119(){
 const r=raceChart13119.report;if(!r||!r.frames||!r.frames.length)return;
 if(raceChart13119.playing){rcStop13119();return;}
 if(raceChart13119.frame>=r.frames.length-1)raceChart13119.frame=0;
 raceChart13119.playing=true;
 const b=document.getElementById('rcPlay13119');if(b)b.textContent='⏸ Pause';
 const step=()=>{raceChart13119.frame++;if(raceChart13119.frame>=r.frames.length){raceChart13119.frame=r.frames.length-1;rcDraw13119();rcStop13119();return;}rcDraw13119();};
 raceChart13119.timer=setInterval(step,Math.round(450/raceChart13119.speed));
 rcDraw13119();
}
function rcRestart13119(){rcStop13119();raceChart13119.frame=0;rcDraw13119();}
function rcScrub13119(el){rcStop13119();raceChart13119.frame=Number(el.value);rcDraw13119();}
function rcSpeed13119(el){raceChart13119.speed=Number(el.value);if(raceChart13119.playing){rcStop13119();rcPlay13119();}}
function rcFilter13119(){
 raceChart13119.universe=document.getElementById('rcUniverse13119').value;
 const sec=document.getElementById('rcSector13119');raceChart13119.sector=sec?sec.value:'';
 raceChart13119.years=Number(document.getElementById('rcYears13119').value);
 raceChart13119.top=Number(document.getElementById('rcTop13119').value);
 rcStop13119();raceChart13119.frame=0;
 renderRaceChart13119(document.getElementById('viewContainer'));
}
async function renderRaceChart13119(container,ticket){
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='raceChart';
 let html=marketTabs1321('raceChart');
 try{
  const q=new URLSearchParams({universe:raceChart13119.universe,years:String(raceChart13119.years)});
  if(raceChart13119.universe==='sector'&&raceChart13119.sector)q.set('sector',raceChart13119.sector);
  raceChart13119.report=await panelGet1322('/api/v139/market/race-chart?'+q.toString());
  if(!current())return;
  const r=raceChart13119.report;
  if(r.sector)raceChart13119.sector=r.sector;
  const uniLabel={kse100:'KSE-100 Index',all:'KSE All Share',kse30:'KSE-30 Index',sector:'Sector-wise'}[r.universe||raceChart13119.universe];
  html+=`<section class="card"><div class="card-header"><h3>Race Chart - ${h(uniLabel)}${r.universe==='sector'&&r.sector?' - '+h(r.sector):''}</h3><span id="rcDate13119"></span></div>
<div class="pos-filters13106">
<label>Universe <select id="rcUniverse13119" onchange="rcFilter13119()">
${[['kse100','KSE-100 Index'],['all','KSE All Share'],['kse30','KSE-30 Index'],['sector','Sector-wise']].map(([v,l])=>`<option value="${v}" ${raceChart13119.universe===v?'selected':''}>${l}</option>`).join('')}
</select></label>
<label>Sector <select id="rcSector13119" onchange="rcFilter13119()" ${raceChart13119.universe==='sector'?'':'disabled'}>${(r.sectors||[]).map(s=>`<option value="${h(s)}" ${s===(r.sector||raceChart13119.sector)?'selected':''}>${h(s)}</option>`).join('')}</select></label>
<label>Years <select id="rcYears13119" onchange="rcFilter13119()">
${[[1,'1 Year'],[2,'2 Years'],[3,'3 Years'],[5,'5 Years'],[10,'10 Years'],[0,'All (from 2016)']].map(([v,l])=>`<option value="${v}" ${raceChart13119.years===v?'selected':''}>${l}</option>`).join('')}
</select></label>
<label>Top <select id="rcTop13119" onchange="rcFilter13119()">
${[10,15,20].map(v=>`<option value="${v}" ${raceChart13119.top===v?'selected':''}>${v}</option>`).join('')}
</select></label>
<button type="button" id="rcPlay13119" onclick="rcPlay13119()">▶ Play</button>
<button type="button" onclick="rcRestart13119()">↺ Restart</button>
<label>Speed <select onchange="rcSpeed13119(this)">${[0.5,1,2,4].map(v=>`<option value="${v}" ${raceChart13119.speed===v?'selected':''}>${v}×</option>`).join('')}</select></label>
</div>
<div class="rc-lead13119" id="rcLead13119"></div>
<div id="rcBars13119" class="rc-bars13119"></div>
<input type="range" id="rcScrub13119" class="rc-scrub13119" min="0" max="0" value="0" oninput="rcScrub13119(this)">
<p class="rc-note13119">Each bar is the share's percentage growth from ${h(fmtDate(r.start))} to the date shown, month by month, split-adjusted. Press Play and watch the race.</p>
</section>`;
  container.innerHTML=html;enhanceWorkspace();rcDraw13119();
 }catch(error){
  if(current()){container.innerHTML=html+`<section class="card"><div class="card-header"><h3>Race Chart</h3></div><p>${h(error.message||'Could not load race chart.')}</p></section>`;enhanceWorkspace();}
 }
}
