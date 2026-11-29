/* Heat Map treemap: close-to-close price change for one date or period.
   Tile SIZE is today's volume (or value traded); tile COLOUR is the % change
   of the selected period. Sectors are laid out first, then symbols inside
   each sector, with a squarified treemap in plain JS (no libraries). */
const heatMap1350={date:'',period:'week',scope:'all',sector:'',size:'volume',zoom:''};
function heatMapSet1350(key,value){heatMap1350[key]=value;if(key==='scope')heatMap1350.zoom='';marketRefresh139();}
function heatMapZoom1350(sector){heatMap1350.zoom=sector||'';marketRefresh139();}
function heatMapStep1350(dir){
 const dates=heatMap1350.dates||[];const i=dates.indexOf(heatMap1350.date);const next=dates[i-dir];
 if(next){heatMap1350.date=next;marketRefresh139();}
}
/* Colour scale, legend stops -10/-7/-3/0/+3/+7/+10. Muted near zero, full
   dashboard green #03D815 / red #F63131 at the extremes. */
const HEAT_STOPS1350=[[-10,[246,49,49]],[-7,[221,65,67]],[-3,[178,92,98]],[0,[122,128,138]],[3,[68,168,85]],[7,[27,198,44]],[10,[3,216,21]]];
function heatMapColor1350(pct){
 if(pct==null)return null;
 const p=Math.max(-10,Math.min(10,pct));
 let a=HEAT_STOPS1350[0],b=HEAT_STOPS1350[HEAT_STOPS1350.length-1];
 for(let i=0;i<HEAT_STOPS1350.length-1;i++){
  if(p>=HEAT_STOPS1350[i][0]&&p<=HEAT_STOPS1350[i+1][0]){a=HEAT_STOPS1350[i];b=HEAT_STOPS1350[i+1];break;}
 }
 const t=b[0]===a[0]?0:(p-a[0])/(b[0]-a[0]);
 const c=a[1].map((v,i)=>Math.round(v+(b[1][i]-v)*t));
 const lum=(0.299*c[0]+0.587*c[1]+0.114*c[2])/255;
 return {bg:`rgb(${c[0]},${c[1]},${c[2]})`,fg:lum<0.45?'#ffffff':'#14161a'};
}
function heatMapWeight1350(m){
 const v=heatMap1350.size==='value'?m.value:m.volume;
 return (v==null||!(v>0))?0:v;
}
function heatMapLabel1350(m){
 const pct=m.pct==null?null:Math.round(m.pct*100)/100;
 return pct==null?'No data':`${pct>0?'+':''}${fmtNum(pct)}%`;
}
/* Squarified treemap: items [{w, ref}] sorted by weight desc. Returns rects
   [{x,y,w,h,ref}] filling the given rectangle. */
function heatMapSquarify1350(items,x,y,w,h){
 const total=items.reduce((a,b)=>a+b.w,0);
 const out=[];
 if(!items.length||total<=0||w<=0||h<=0)return out;
 const scale=(w*h)/total;
 const worst=(row,side)=>{
  if(!row.length)return Infinity;
  const s=row.reduce((a,b)=>a+b.w,0)*scale;
  const mx=Math.max(...row.map(i=>i.w))*scale,mn=Math.min(...row.map(i=>i.w))*scale;
  return Math.max((side*side*mx)/(s*s),(s*s)/(side*side*mn));
 };
 let rest=items.slice(),cx=x,cy=y,cw=w,ch=h;
 while(rest.length){
  const side=Math.min(cw,ch);
  let row=[rest[0]],i=1;
  while(i<rest.length&&worst(row.concat([rest[i]]),side)<=worst(row,side)){row.push(rest[i]);i++;}
  const rowArea=row.reduce((a,b)=>a+b.w,0)*scale;
  // The strip runs along the SHORTER side of the remaining rectangle:
  // width is shorter -> horizontal strip across the full width, else a
  // vertical strip down the full height.
  if(cw<ch){
   const rh=rowArea/cw;let rx=cx;
   for(const it of row){const iw=(it.w*scale)/rh;out.push({x:rx,y:cy,w:iw,h:rh,ref:it.ref});rx+=iw;}
   cy+=rh;ch-=rh;
  }else{
   const rw=rowArea/ch;let ry=cy;
   for(const it of row){const ih=(it.w*scale)/rw;out.push({x:cx,y:ry,w:rw,h:ih,ref:it.ref});ry+=ih;}
   cx+=rw;cw-=rw;
  }
  rest=rest.slice(row.length);
 }
 return out;
}
function heatMapTipEl1350(){
 let t=document.getElementById('heatTip1350');
 if(!t){
  t=document.createElement('div');t.id='heatTip1350';
  t.style.cssText='position:fixed;z-index:9999;display:none;pointer-events:none;max-width:340px;padding:8px 10px;border-radius:6px;background:#1a2233;color:#f2f5fa;border:1px solid #3a4763;font-size:12px;line-height:1.55;box-shadow:0 4px 14px rgba(0,0,0,.45);';
  document.body.appendChild(t);
 }
 return t;
}
function heatMapShowTip1350(e,html){
 const t=heatMapTipEl1350();
 t.innerHTML=html;t.style.display='block';heatMapMoveTip1350(e);
}
function heatMapMoveTip1350(e){
 const t=document.getElementById('heatTip1350');if(!t||t.style.display==='none')return;
 const pad=14,x=Math.min(e.clientX+pad,window.innerWidth-t.offsetWidth-8),y=Math.min(e.clientY+pad,window.innerHeight-t.offsetHeight-8);
 t.style.left=Math.max(8,x)+'px';t.style.top=Math.max(8,y)+'px';
}
function heatMapHideTip1350(){
 const t=document.getElementById('heatTip1350');if(t)t.style.display='none';
}
function heatMapTileEl1350(m,rect,periodLabel){
 const pct=m.pct==null?null:Math.round(m.pct*100)/100;
 const label=heatMapLabel1350(m);
 const el=document.createElement('button');
 el.className='heat-leaf1350';
 el.style.left=Math.round(rect.x+1)+'px';el.style.top=Math.round(rect.y+1)+'px';
 el.style.width=Math.max(0,Math.round(rect.w-2))+'px';el.style.height=Math.max(0,Math.round(rect.h-2))+'px';
 const title=`${m.symbol}${m.company?' · '+m.company:''} · Close ${m.close==null?'Not available':fmtNum(m.close)} · ${periodLabel} change ${label}${m.baseline_date?' · vs '+fmtDate(m.baseline_date):''} · Volume ${m.volume==null?'Not available':fmtInt(m.volume)+' shares'} · Value ${m.value==null?'Not available':'PKR '+fmtInt(m.value)}`;
 el.setAttribute('aria-label',title);
 const tipHtml=`<b>${h(m.symbol)}</b>${m.company?' · '+h(m.company):''}<br>Close ${m.close==null?'Not available':h(fmtNum(m.close))} · ${h(periodLabel)} change ${h(label)}${m.baseline_date?' · vs '+h(fmtDate(m.baseline_date)):''}<br>Volume ${m.volume==null?'Not available':h(fmtInt(m.volume))+' shares'} · Value ${m.value==null?'Not available':'PKR '+h(fmtInt(m.value))}`;
 el.onmouseenter=e=>heatMapShowTip1350(e,tipHtml);
 el.onmousemove=e=>heatMapMoveTip1350(e);
 el.onmouseleave=()=>heatMapHideTip1350();
 el.onclick=()=>{heatMapHideTip1350();setExplorerSymbol(m.symbol);marketTab1321('quickView');};
 if(pct==null){el.classList.add('heat-nodata1350');}
 else{const col=heatMapColor1350(pct);el.style.background=col.bg;el.style.color=col.fg;}
 if(rect.w>=52&&rect.h>=34){el.innerHTML=`<b>${h(m.symbol)}</b><span>${h(label)}</span>`;}
 else if(rect.w>=30&&rect.h>=15){el.innerHTML=`<b>${h(m.symbol)}</b>`;}
 return el;
}
function heatMapDraw1350(r,periodLabel){
 const tree=document.getElementById('heatTree1350');
 if(!tree)return;
 heatMapHideTip1350();
 tree.innerHTML='';
 const s=heatMap1350;
 const W=tree.clientWidth,H=tree.clientHeight;
 if(W<10||H<10)return;
 const groups=new Map();
 for(const m of r.members){
  const key=m.sector||'Unclassified';
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(m);
 }
 let blocks=[...groups.entries()];
 if(s.scope!=='sector'&&s.zoom)blocks=blocks.filter(([k])=>k===s.zoom);
 const withW=blocks.map(([sector,members])=>{
  const items=members.map(m=>({m,w:heatMapWeight1350(m)})).sort((a,b)=>b.w-a.w);
  const maxW=items.length?items[0].w:0;
  const eps=maxW>0?maxW*0.005:1;
  return {sector,members,items:items.map(it=>({w:it.w>0?it.w:eps,ref:it.m})),total:items.reduce((a,b)=>a+(b.w>0?b.w:eps),0)};
 });
 const maxTotal=Math.max(0,...withW.map(b=>b.total));
 const blockItems=withW.map(b=>({w:b.total>0?b.total:(maxTotal>0?maxTotal*0.01:1),ref:b}));
 for(const rect of heatMapSquarify1350(blockItems,0,0,W,H)){
  const b=rect.ref;
  const block=document.createElement('div');
  block.className='heat-block1350';
  block.style.left=Math.round(rect.x+2)+'px';block.style.top=Math.round(rect.y+2)+'px';
  block.style.width=Math.max(0,Math.round(rect.w-4))+'px';block.style.height=Math.max(0,Math.round(rect.h-4))+'px';
  const bw=rect.w-4,bh=rect.h-4;
  const headerH=(bh>=40&&bw>=70)?22:0;
  if(headerH&&s.scope!=='sector'){
   const head=document.createElement('button');
   head.className='heat-sector1350';
   head.textContent=b.sector;
   head.title=s.zoom?`${b.sector} — click to show all sectors`:`${b.sector} — click to zoom into this sector`;
   head.onclick=()=>heatMapZoom1350(s.zoom? '' : b.sector);
   block.appendChild(head);
  }
  const inner=document.createElement('div');
  inner.className='heat-inner1350';
  inner.style.top=headerH+'px';
  inner.style.height=Math.max(0,bh-headerH)+'px';
  block.appendChild(inner);
  tree.appendChild(block);
  for(const leaf of heatMapSquarify1350(b.items,0,0,bw,Math.max(0,bh-headerH))){
   inner.appendChild(heatMapTileEl1350(leaf.ref,leaf,periodLabel));
  }
 }
}
function heatMapFilter1350(s,meta,sectors){
 const first=meta.dates.at(-1),last=meta.dates[0];
 const idx=meta.dates.indexOf(s.date);
 return `<section class="card filter-bar panels-filter1321 heat-filter1350"><label>Trading date <input type="date" min="${h(first)}" max="${h(last)}" value="${h(s.date)}" onchange="heatMapSet1350('date',this.value)"/></label><div class="daily-date-controls1332"><button class="btn btn-secondary" onclick="heatMapStep1350(1)" ${idx>=meta.dates.length-1?'disabled':''}>Previous stored date</button><button class="btn btn-secondary" onclick="heatMapStep1350(-1)" ${idx<=0?'disabled':''}>Next stored date</button></div><label>Period <select onchange="heatMapSet1350('period',this.value)">${[['day','Day'],['week','Weekly'],['month','Monthly'],['quarter','Quarterly'],['year','Yearly']].map(([v,l])=>`<option value="${v}" ${s.period===v?'selected':''}>${l}</option>`).join('')}</select></label><label>Heat map <select onchange="heatMapSet1350('scope',this.value)">${[['all','KSE All'],['kse100','KSE-100'],['sector','Sector']].map(([v,l])=>`<option value="${v}" ${s.scope===v?'selected':''}>${l}</option>`).join('')}</select></label>${s.scope==='sector'?`<label>Sector <select onchange="heatMapSet1350('sector',this.value)">${sectors.map(x=>`<option value="${h(x.sector)}" ${x.sector===s.sector?'selected':''}>${h(x.sector)} (${fmtInt(x.symbols)})</option>`).join('')}</select></label>`:''}<label>Tile size <select onchange="heatMapSet1350('size',this.value)">${[['volume','Volume'],['value','Value traded']].map(([v,l])=>`<option value="${v}" ${s.size===v?'selected':''}>${l}</option>`).join('')}</select></label></section>`;
}
async function renderHeatMap1350(container,ticket){
 const current=()=>currentViewRender(container,ticket)&&state.market.tab==='heatMap';
 const s=heatMap1350;
 if(!window.heatMapResize1350){
  window.heatMapResize1350=true;
  let t=null;
  window.addEventListener('resize',()=>{
   if(!document.querySelector('.heat-tree1350'))return;
   clearTimeout(t);
   t=setTimeout(()=>{if(state&&state.market&&state.market.tab==='heatMap')marketRefresh139();},200);
  });
 }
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
 html+=`<section class="card heat-summary1350"><div class="card-header"><h3>${h(scopeLabel)} · ${h(periodLabel)} heat map</h3><span>${h(fmtDate(r.as_of))}${r.as_of!==s.date?` · showing nearest stored date on or before ${h(fmtDate(s.date))}`:''}</span></div><p><b class="pos">${fmtInt(c.up)} up</b> · <b class="neg">${fmtInt(c.down)} down</b> · ${fmtInt(c.unchanged)} unchanged · ${fmtInt(c.no_data)} no data · ${fmtInt(c.with_data)} of ${fmtInt(c.total)} with prices${s.scope==='kse100'?` · ${fmtInt(r.membership)} members in the imported KSE-100 list`:''} · sized by ${s.size==='value'?'value traded':'volume'}</p>${s.zoom?`<p><button class="btn btn-secondary" onclick="heatMapZoom1350('')">← All sectors</button> <b>${h(s.zoom)}</b></p>`:''}</section>`;
 html+='<section class="card"><div class="heat-tree1350" id="heatTree1350"></div></section>';
 const stops=[-10,-7,-3,0,3,7,10].map(p=>{
  const col=heatMapColor1350(p);
  return `<span><i style="background:${col.bg}"></i>${p>0?'+':''}${p}%</span>`;
 }).join('');
 html+=`<section class="card"><p class="panels-note1321">Close-to-close % change. Day compares with the previous close; Weekly, Monthly, Quarterly and Yearly compare with the last stored close on or before 7 days, 1 month, 3 months or 12 months earlier. Tile size is today's ${s.size==='value'?'value traded':'volume'}; colour is the ${periodLabel.toLowerCase()} % change. KSE-100 membership is the imported static list; historical reconstitutions are not modelled. Missing prices are shown as no data, never estimated. Click a tile to open that symbol in Quick View; click a sector name to zoom into that sector.</p><div class="heat-legend1350">${stops}<span><i style="background:var(--bg-card-alt);border:1px dashed var(--border-color)"></i>No data</span></div></section>`;
 container.innerHTML=html;enhanceWorkspace();
 heatMapDraw1350(r,periodLabel);
}
