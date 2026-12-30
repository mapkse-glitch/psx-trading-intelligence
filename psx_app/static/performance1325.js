/* Imported-only performance. One bounded report, revision-scoped cache, no CDN. */
const perfTabs1325=[['daily','Daily'],['weekly','Weekly'],['monthly','Monthly'],['quarterly','Quarterly'],['halfyear','Half Year'],['ninemonth','Nine Month Ended'],['yearly','Yearly']];
state.performance={kind:'daily',keys:{},report:null,basis:'fiscal',index:'kse100'};
function perfBasisKind196(k){return ['halfyear','ninemonth','yearly'].includes(k);}
function changePerfBasis196(v){state.performance.basis=v;return renderPerformance1325(document.getElementById('viewContainer'));}
function changePerfIndex196(v){state.performance.index=v;return renderPerformance1325(document.getElementById('viewContainer'));}
function perfTabsHtml1325(){return `<div class="subtabs" role="group" aria-label="Market Performance periods">${perfTabs1325.map(([id,name])=>`<button class="subtab-btn ${state.performance.kind===id?'active':''}" aria-pressed="${state.performance.kind===id}" onclick="changePerformance1325('${id}')">${name}</button>`).join('')}</div>`;}
function changePerformance1325(kind,key){clearCalendarNotice1311();state.performance.kind=kind;if(key!==undefined)state.performance.keys[kind+'|'+state.performance.basis]=key||null;return renderPerformance1325(document.getElementById('viewContainer'));}
function perfCompact1325(value){if(value==null)return 'N/A';const abs=Math.abs(value);if(abs<1e-9)return '0';return abs>=1e9?fmtNum(value/1e9,1)+'B':abs>=1e6?fmtNum(value/1e6,1)+'M':abs>=1e3?fmtNum(value/1e3,1)+'K':fmtNum(value,abs<10?2:0);}
function perfValue1325(value,unit){return value==null?'N/A':unit==='shares'?fmtInt(value):fmtNum(value)+(unit==='%'?'%':'');}

/* v1.3.171 redesign: deep hover, KPI strip, prominent combo. Data/calculations unchanged. */
function perfTip171(lines){return lines.filter(Boolean).join('\n');}
function perfSigned171(v,dec=2){return v==null?'N/A':(v>0?'+':'')+fmtNum(v,dec);}
function perfShare171(part,total){return part==null||!total?null:part/total*100;}
function perfRowTip171(chart,r,rank,report){
 const lines=[`#${rank} · ${r.name}`];
 if(r.sector)lines.push('Sector: '+r.sector);
 if(r.close!=null&&r.baseline!=null){const pct=r.baseline?r.difference/r.baseline*100:null;
  lines.push(`Close ${fmtNum(r.close)} PKR · baseline ${fmtNum(r.baseline)} PKR (${fmtDate(r.baseline_date)} → ${fmtDate(r.date)})`);
  lines.push(`Move ${perfSigned171(r.difference)} PKR (${perfSigned171(pct)}%)`);}
 if(chart.unit==='shares'&&report){const sh=perfShare171(r.value,report.coverage.volume);
  if(sh!=null)lines.push(`Share of period volume: ${fmtNum(sh,1)}% of ${perfCompact1325(report.coverage.volume)} shares`);}
 if(r.eligible!=null)lines.push(`Coverage: ${r.eligible} of ${r.members} KSE100 members`);
 if(report&&report.index&&report.index.pct!=null&&(chart.unit==='%'||chart.unit==='PKR'))
  lines.push(`${report.index_name||'KSE-100 Index'} same period: ${perfSigned171(report.index.pct)}% (${perfSigned171(report.index.change,0)} pts)`);
 return perfTip171(lines);
}
function perfKpis171(r,kind){
 const idx=r.index,obs=r.coverage.observed_dates,vol=r.coverage.volume;
 const avg=obs?vol/obs:null;
 let best=null,worst=null;
 if(r.combo){r.combo.buckets.forEach(b=>{if(b.index_change==null)return;
  if(!best||b.index_change>best.index_change)best=b;
  if(!worst||b.index_change<worst.index_change)worst=b;});}
 const g=r.charts.find(c=>c.id==='scrip_percentage_gainers'),l=r.charts.find(c=>c.id==='scrip_percentage_losers');
 const card=(label,value,sub,cls='')=>`<div class="perf-kpi171"><span>${label}</span><strong class="${cls}">${value}</strong><small>${sub}</small></div>`;
 const tone=idx.change>0?'pos':idx.change<0?'neg':'';
 return `<div class="perf-kpis171">`
  +card((r.index_name||'KSE-100 Index')+' close',number1321(idx.close)+' pts',idx.date?fmtDate(idx.date):'N/A',tone)
  +card('Period return',idx.pct==null?'N/A':perfSigned171(idx.pct)+'%',idx.change==null?'N/A':perfSigned171(idx.change,0)+' pts vs '+(idx.baseline_date?fmtDate(idx.baseline_date):'N/A'),tone)
  +card('Sessions',obs?fmtInt(obs):'N/A','imported observations')
  +card('Total volume',perfCompact1325(vol)+' shares',avg?'avg '+perfCompact1325(avg)+' / session':'N/A')
  +(best?card('Best bucket',perfSigned171(best.index_change,0)+' pts',fmtDate(best.date),'pos')
        :card('Top gainer',g&&g.rows[0]?h(g.rows[0].name)+' '+perfSigned171(g.rows[0].value)+'%':'N/A',(r.universe||'KSE100')+' scrip','pos'))
  +(worst?card('Worst bucket',perfSigned171(worst.index_change,0)+' pts',fmtDate(worst.date),'neg')
        :card('Top loser',l&&l.rows[0]?h(l.rows[0].name)+' '+perfSigned171(l.rows[0].value)+'%':'N/A',(r.universe||'KSE100')+' scrip','neg'))
  +`</div>`;
}

function perfDonut171(title,segments,centreTop,centreSub){
 const total=segments.reduce((a,x)=>a+x.value,0);
 if(!total)return '';
 const R=54,C=2*Math.PI*R;let off=0;
 const arcs=segments.filter(x=>x.value>0).map(x=>{const frac=x.value/total,len=frac*C;
  const el=`<circle class="perf-donut-seg171" tabindex="0" role="img" aria-label="${h(x.tip)}" data-tip171="${h(x.tip)}" cx="70" cy="70" r="${R}" fill="none" stroke="${x.color}" stroke-width="22" stroke-dasharray="${Math.max(0,len-2)} ${C-len+2}" stroke-dashoffset="${-off}" transform="rotate(-90 70 70)"><title>${h(x.tip)}</title></circle>`;
  off+=len;return el;}).join('');
 const legend=segments.map(x=>`<span><i style="background:${x.color}"></i>${h(x.label)} <b>${fmtNum(x.value/total*100,1)}%</b></span>`).join('');
 return `<article class="card perf-donut-card171"><header class="performance-chart-head1325"><h3>${h(title)}</h3><span>share</span></header><div class="perf-donut-wrap171"><svg viewBox="0 0 140 140" role="img" aria-label="${h(title)} doughnut chart">${arcs}<text class="perf-donut-centre171" x="70" y="66" text-anchor="middle">${h(centreTop)}</text><text class="perf-donut-sub171" x="70" y="84" text-anchor="middle">${h(centreSub)}</text></svg><div class="perf-donut-legend171">${legend}</div></div></article>`;
}
function perfDonuts171(r,kind){
 const cards=[];
 if(r.combo){
  const b=r.combo.buckets.filter(x=>x.index_change!=null);
  const up=b.filter(x=>x.index_change>0),down=b.filter(x=>x.index_change<0),flat=b.filter(x=>x.index_change===0);
  const sum=a=>a.reduce((t,x)=>t+x.index_change,0);
  const seg=(label,a,color)=>({label,value:a.length,color,
   tip:perfTip171([`${label}: ${a.length} of ${b.length} buckets (${fmtNum(b.length?a.length/b.length*100:0,1)}%)`,
    `Net index move: ${perfSigned171(sum(a),0)} pts`,
    a.length?`Biggest: ${fmtDate(a.reduce((m,x)=>Math.abs(x.index_change)>Math.abs(m.index_change)?x:m).date)} ${perfSigned171(a.reduce((m,x)=>Math.abs(x.index_change)>Math.abs(m.index_change)?x:m).index_change,0)} pts`:null])});
  cards.push(perfDonut171('Up vs down buckets',[seg('Up',up,'#03D815'),seg('Down',down,'#F63131'),seg('Unchanged',flat,'#8795AA')],
   `${up.length}↑ ${down.length}↓`,kind==='weekly'||kind==='monthly'?'sessions':'buckets'));
  const totals=r.combo.sectors.map((sec,j)=>({label:sec,color:perfStackColors1325[j%perfStackColors1325.length],
   value:r.combo.buckets.reduce((t,x)=>t+(x.sectors?x.sectors[sec]||0:0),0)})).filter(x=>x.value>0);
  const tot=totals.reduce((a,x)=>a+x.value,0);
  totals.forEach(x=>x.tip=perfTip171([x.label,`Volume ${perfCompact1325(x.value)} shares`,`Share of period: ${fmtNum(x.value/tot*100,1)}%`]));
  cards.push(perfDonut171('Sector volume share',totals,perfCompact1325(tot),'shares'));
 }else{
  const sv=r.charts.find(c=>c.id==='sector_volume');
  if(sv&&sv.rows.length){const tot=r.coverage.volume;
   const segs=sv.rows.slice(0,5).map((x,j)=>({label:x.name,color:perfStackColors1325[j%perfStackColors1325.length],value:x.value,
    tip:perfTip171([`#${j+1} · ${x.name}`,`Volume ${perfCompact1325(x.value)} shares`,`Share of day: ${fmtNum(x.value/tot*100,1)}%`])}));
   const rest=tot-segs.reduce((a,x)=>a+x.value,0);
   if(rest>0)segs.push({label:'All other sectors',color:'#8795AA',value:rest,
    tip:perfTip171(['All other sectors',`Volume ${perfCompact1325(rest)} shares`,`Share of day: ${fmtNum(rest/tot*100,1)}%`])});
   cards.push(perfDonut171('Sector volume share',segs,perfCompact1325(tot),'shares'));
  }
 }
 return cards.filter(Boolean).length?`<div class="perf-donuts171">${cards.filter(Boolean).join('')}</div>`:'';
}

function perfBindTips171(root){
 if(!root||root.dataset.perfTips171)return;root.dataset.perfTips171='1';
 let tip=document.querySelector('.perf-tooltip171');
 if(!tip){tip=document.createElement('div');tip.className='perf-tooltip171';tip.setAttribute('role','tooltip');tip.hidden=true;document.body.appendChild(tip);}
 const show=el=>{const text=el.getAttribute('data-tip171');if(!text)return;
  tip.innerHTML=text.split('\n').map((line,i)=>i===0?`<b>${h(line)}</b>`:`<span>${h(line)}</span>`).join('');
  tip.hidden=false;const r=el.getBoundingClientRect();
  tip.style.left=Math.min(Math.max(8,r.left),innerWidth-tip.offsetWidth-8)+'px';
  tip.style.top=Math.max(8,Math.min(r.top>tip.offsetHeight+16?r.top-tip.offsetHeight-8:r.bottom+8,innerHeight-tip.offsetHeight-8))+'px';};
 const hide=()=>{tip.hidden=true;};
 root.addEventListener('mouseover',e=>{const el=e.target.closest('[data-tip171]');el?show(el):hide();});
 root.addEventListener('mouseleave',hide);
 root.addEventListener('focusin',e=>{const el=e.target.closest('[data-tip171]');if(el)show(el);});
 root.addEventListener('focusout',hide);
}

function perfChart1325(chart,report){
 const rows=chart.rows, note=chart.unavailable?'Import the KSE100 membership sheet to enable this chart.':!rows.length?'No eligible '+(chart.tone==='neg'?'losers':chart.tone==='pos'?'gainers':'volume leaders')+' in this period.':null;
 const heading=`<header class="performance-chart-head1325"><h3>${h(chart.title)}</h3><span>${h(chart.unit)}</span></header>`;
 if(note)return `<article class="card performance-chart1325">${heading}<p class="performance-empty1325">${h(note)}</p></article>`;
 const max=Math.max(...rows.map(r=>Math.abs(r.value)),1),negative=chart.tone==='neg';
 const bars=rows.map((r,i)=>{const tip=perfRowTip171(chart,r,i+1,report);
  const sub=r.sector?h(r.sector):r.eligible!=null?`${r.eligible}/${r.members} members`:'';
  return `<div class="perf-hrow1328 perf-row171" tabindex="0" role="img" aria-label="${h(tip)}" data-tip171="${h(tip)}"><span class="perf-rank171">${i+1}</span><span class="perf-hlabel1328">${h(r.name)}${sub?`<small>${sub}</small>`:''}</span><div class="perf-htrack1328 ${negative?'perf-hnegative1328':''}"><i class="performance-fill-${h(chart.tone)}1325" style="width:${Math.min(100,Math.abs(r.value)/max*100)}%"></i></div><strong class="perf-hvalue1328">${h(perfValue1325(r.value,chart.unit))}</strong></div>`;
 }).join('');
 return `<article class="card performance-chart1325 perf-card171">${heading}<div class="perf-hbars1328" aria-label="${h(chart.title)} horizontal bars">${bars}</div><p class="performance-note1325">Hover or focus a row for sector, close vs baseline, share and index comparison.</p><details class="performance-data1325" data-chart="${h(chart.id)}" ontoggle="perfData1325(this)"><summary>Chart data · ${rows.length} ${rows.length===1?'leader':'leaders'}</summary><div class="performance-table1325"></div></details></article>`;
}
const perfStackColors1325=['#3979D6','#86B8F7','#9764C9','#D4A72C','#5DB3B6','#8795AA','#C777A1'];
function perfCardinal1340(points){
 if(!points.length)return '';
 let path=`M ${points[0][0]} ${points[0][1]}`;
 for(let i=0;i<points.length-1;i++){
  const p0=points[Math.max(0,i-1)],p1=points[i],p2=points[i+1],p3=points[Math.min(points.length-1,i+2)];
  // Cardinal spline with tension 0.5; separate segments preserve missing sessions.
  const k=1/12;
  path+=` C ${(p1[0]+(p2[0]-p0[0])*k).toFixed(2)} ${(p1[1]+(p2[1]-p0[1])*k).toFixed(2)} ${(p2[0]-(p3[0]-p1[0])*k).toFixed(2)} ${(p2[1]-(p3[1]-p1[1])*k).toFixed(2)} ${p2[0].toFixed(2)} ${p2[1].toFixed(2)}`;
 }
 return path;
}
function perfCombo1325(combo,kind,report){
 if(!combo)return '';
 const rows=combo.buckets,phone=(typeof innerWidth!=='undefined'&&innerWidth<=650),W=phone?380:Math.max(860,rows.length*56+170),H=phone?380:420,L=phone?46:88,R=phone?W-46:W-92,T=phone?34:42,B=phone?300:320,labelEvery=phone?Math.max(1,Math.ceil(rows.length/6)):1;
 const maxV=Math.max(...rows.map(r=>r.volume||0),1)*1.12;
 const changes=rows.map(r=>r.index_change).filter(v=>v!=null),minP=Math.min(0,...changes),maxP=Math.max(0,...changes),pad=Math.max((maxP-minP)*.12,1),low=minP-pad,high=maxP+pad;
 const yP=v=>B-(v-low)/(high-low)*(B-T),yV=v=>B-v/maxV*(B-T),step=(R-L)/Math.max(1,rows.length);
 const totalVol=rows.reduce((a,r)=>a+(r.volume||0),0),avgVol=rows.length?totalVol/rows.length:null;
 let cum=0;const cums=rows.map(r=>r.index_change==null?null:(cum+=r.index_change));
 let svg=`<svg viewBox="0 0 ${W} ${H}" style="${phone?'min-width:0;width:100%':`min-width:${W}px`}" role="img" aria-label="Index change in points as a line, and imported cash-market volume as stacked sector columns"><defs><linearGradient id="perfVol171" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5B9BF8"/><stop offset="1" stop-color="#2F66C4"/></linearGradient></defs><text class="performance-axis1325" x="${L}" y="20">Volume · shares</text><text class="performance-axis1325" x="${R}" y="20" text-anchor="end">Index change · points</text>`;
 for(let i=0;i<=4;i++){const yy=T+(B-T)*i/4;svg+=`<line class="performance-grid1325" x1="${L}" x2="${R}" y1="${yy}" y2="${yy}"/><text class="performance-axis1325" x="${L-8}" y="${yy+4}" text-anchor="end">${h(perfCompact1325(maxV*(1-i/4)))}</text><text class="performance-axis1325" x="${R+8}" y="${yy+4}">${h(perfCompact1325(high-(high-low)*i/4))}</text>`;}
 if(low<0&&high>0)svg+=`<line class="perf-zero171" x1="${L}" x2="${R}" y1="${yP(0)}" y2="${yP(0)}"/>`;
 let segments=[],seg=[];
 rows.forEach((r,i)=>{const x=L+step*(i+.5);let cumulative=0;
  const topSector=r.sectors?combo.sectors.map(s=>[s,r.sectors[s]||0]).sort((a,b)=>b[1]-a[1])[0]:null;
  const tip=perfTip171([fmtDate(r.date),
   r.index_change==null?'Index change: N/A':`Index ${perfSigned171(r.index_change,0)} pts · cumulative ${perfSigned171(cums[i],0)} pts`,
   r.volume==null?'Volume: N/A':`Volume ${perfCompact1325(r.volume)} shares (${fmtNum(perfShare171(r.volume,totalVol),1)}% of period${avgVol?`, ${fmtNum(r.volume/avgVol,2)}× avg`:''})`,
   topSector&&topSector[1]?`Top sector: ${topSector[0]} ${fmtNum(perfShare171(topSector[1],r.volume),1)}%`:null,
   `Baseline ${fmtDate(r.baseline_date)} → ${fmtDate(r.index_date)}`]);
  if(r.sectors){combo.sectors.forEach((sec,j)=>{const v=r.sectors[sec]||0,yy=yV(cumulative+v),hh=(B-T)*v/maxV;
   if(v)svg+=`<rect class="performance-stack1325" x="${x-step*.31}" y="${yy}" width="${step*.62}" height="${hh}" rx="2" fill="${perfStackColors1325[j%perfStackColors1325.length]}"></rect>`;cumulative+=v;});}
  else svg+=`<text class="performance-axis1325" x="${x}" y="${B-8}" text-anchor="middle">—</text>`;
  svg+=`<rect class="perf-hit171" tabindex="0" role="img" aria-label="${h(tip)}" data-tip171="${h(tip)}" x="${x-step/2}" y="${T}" width="${step}" height="${B-T}"><title>${h(tip)}</title></rect>`;
  if(r.index_change!=null){seg.push([x,yP(r.index_change)]);}else if(seg.length){segments.push(seg);seg=[];}
  if(i%labelEvery===0||i===rows.length-1){const label=['weekly','monthly'].includes(kind)?fmtDate(r.date).replace(/ \d{4}$/,''):fmtDate(r.date).replace(/^\d+ /,'');
  svg+=`<text class="performance-category1325" transform="translate(${x},${B+24}) rotate(35)" text-anchor="start">${h(label)}</text>`;}
 });
 if(seg.length)segments.push(seg);const path=segments.map(perfCardinal1340).join(' ');
 svg+=`<path class="index-line-halo1340" d="${path}"/><path class="performance-line1325" d="${path}"/>`;
 rows.forEach((r,i)=>{if(r.index_change!=null)svg+=`<circle class="performance-dot1325 ${r.index_change>0?'perf-dot-pos171':r.index_change<0?'perf-dot-neg171':''}" cx="${L+step*(i+.5)}" cy="${yP(r.index_change)}" r="${phone?3.5:5}"></circle>`;});
 svg+='</svg>';
 const obsLabel={weekly:'Daily',monthly:'Daily',quarterly:'Monthly'}[kind]||'Monthly';
 return `<article class="card performance-combo1325 perf-main171"><header class="performance-chart-head1325"><h3>${h(report&&report.index_name?report.index_name+' change':'Index change')} &amp; sector volume</h3><span>${obsLabel} observations · hover for detail</span></header><div class="performance-legend1325"><span><i class="performance-line-key1325"></i>Index change · points (right)</span>${combo.sectors.map((sec,j)=>`<span><i style="background:${perfStackColors1325[j%perfStackColors1325.length]}"></i>${h(sec)}</span>`).join('')}</div><div class="performance-plot1325" tabindex="0" role="region" aria-label="Index change and volume chart">${svg}</div><p class="performance-note1325">${h(combo.volume_source)} (left axis). Missing observations are gaps, not zero. Hover a column: index move, cumulative, volume share, top sector.</p><details class="performance-data1325" data-chart="combo" ontoggle="perfData1325(this)"><summary>Chart data &amp; source dates</summary><div class="performance-table1325"></div></details></article>`;
}
// Horizontal sector stacks with an index-point line; weekly retains its original chart.
function perfComboHorizontal1328(combo,kind){
 const rows=combo.buckets, maxV=Math.max(...rows.map(r=>r.volume||0),1),changes=rows.map(r=>r.index_change).filter(v=>v!=null),lo=Math.min(0,...changes),hi=Math.max(0,...changes),pad=Math.max((hi-lo)*.08,1),low=lo-pad,high=hi+pad;
 const xp=v=>(v-low)/(high-low)*100,rowHeight=48,H=Math.max(rowHeight,rows.length*rowHeight);let path='',pen=false;
 rows.forEach((r,i)=>{if(r.index_change==null){pen=false;return;}path+=`${pen?'L':'M'}${xp(r.index_change).toFixed(4)},${(i+.5)*rowHeight} `;pen=true;});
 const labels=rows.map(r=>`<div class="perf-combo-label1328" title="${h(fmtDate(r.date))}">${h(kind==='monthly'?fmtDate(r.date).replace(/ \d{4}$/,''):fmtDate(r.date).replace(/^\d+ /,''))}</div>`).join('');
 const tracks=rows.map(r=>{let widths=0;const segments=r.sectors?combo.sectors.map((sector,j)=>{const v=r.sectors[sector]||0,width=v/maxV*100;widths+=width;return v?`<i tabindex="0" class="performance-stack1325" style="width:${width}%;background:${perfStackColors1325[j%perfStackColors1325.length]}" role="img" aria-label="${h(fmtDate(r.date)+' · '+sector+': '+fmtInt(v)+' '+plural1339(v,'share'))}" title="${h(sector+': '+fmtInt(v)+' '+plural1339(v,'share'))}"></i>`:''}).join(''):'';
  const tip=r.index_change==null?'Index change unavailable':`${fmtNum(r.index_change)} points · index ${fmtDate(r.index_date)} · baseline ${fmtDate(r.baseline_date)}`;
  return `<div class="perf-combo-row1328"><div class="perf-combo-stack1328">${segments}</div>${r.volume==null?'<span class="perf-combo-missing1328">Volume unavailable</span>':''}${r.index_change!=null?`<span class="perf-combo-dot1328" style="left:${xp(r.index_change)}%" tabindex="0" role="img" aria-label="${h(fmtDate(r.date)+': '+tip)}" title="${h(tip)}"></span>`:''}</div>`;
 }).join('');
 const legend=`<div class="performance-legend1325"><span><i class="performance-line-key1325"></i>Index change · points</span>${combo.sectors.map((s,j)=>`<span><i style="background:${perfStackColors1325[j%perfStackColors1325.length]}"></i>${h(s)}</span>`).join('')}</div>`;
 return `<article class="card performance-combo1325"><header class="performance-chart-head1325"><h3>${h(report&&report.index_name?report.index_name+' change':'Index change')} &amp; sector volume</h3><span>${kind==='monthly'?'Daily':'Monthly'} observations</span></header>${legend}<p class="perf-combo-scales1328">Volume: 0 to ${h(perfCompact1325(maxV))} ${plural1339(maxV,'share')} · Index line: ${h(perfCompact1325(low))} to ${h(perfCompact1325(high))} points</p><div class="perf-combo-grid1328"><div>${labels}</div><div class="perf-combo-tracks1328">${tracks}<svg viewBox="0 0 100 ${H}" preserveAspectRatio="none" class="perf-combo-line1328" aria-hidden="true"><path d="${path}" vector-effect="non-scaling-stroke" /></svg></div></div><p class="performance-note1325">${h(combo.volume_source)}. Bars show volume; the line uses a separate index-point scale. Missing observations are gaps, not zero. Each index change compares the bucket's last close with the last stored close before it began.</p><details class="performance-data1325" data-chart="combo" ontoggle="perfData1325(this)"><summary>Chart data &amp; source dates</summary><div class="performance-table1325"></div></details></article>`;
}
function perfData1325(details){if(!details.open||details.dataset.ready)return;const r=state.performance.report;if(!r)return;const box=details.querySelector('.performance-table1325');let headers,rows;
 if(details.dataset.chart==='combo'){headers=['Period start','Index date','Baseline date','Index change (pts)','Imported volume',...r.combo.sectors];rows=r.combo.buckets.map(x=>[fmtDate(x.date),fmtDate(x.index_date),fmtDate(x.baseline_date),number1321(x.index_change),x.volume==null?'N/A':fmtInt(x.volume),...r.combo.sectors.map(s=>x.sectors?fmtInt(x.sectors[s]):'N/A')]);}
 else {const ch=r.charts.find(x=>x.id===details.dataset.chart);if(!ch)return;headers=['Scrip / sector',`Value (${ch.unit})`,'Coverage / baseline'];rows=ch.rows.map(x=>[h(x.name),perfValue1325(x.value,ch.unit),x.eligible!=null?`${x.eligible} / ${x.members} ${plural1339(x.members,'member')}`:x.baseline_date?fmtDate(x.baseline_date)+' → '+fmtDate(x.date):'Imported cash volume']);}
 box.innerHTML=smallTable(headers,rows);details.dataset.ready='1';enhanceWorkspace();
}
async function renderPerformance1325(container){
 const ticket=beginViewRender(container),s=state.performance,kind=s.kind,basis=perfBasisKind196(kind)?s.basis:'fiscal',index=s.index,key=s.keys[kind+'|'+basis]||null;
 const current=()=>currentViewRender(container,ticket)&&s.kind===kind&&s.index===index&&(perfBasisKind196(kind)?s.basis:'fiscal')===basis&&(s.keys[kind+'|'+basis]||null)===key;
 s.report=null;container.innerHTML=perfTabsHtml1325()+(typeof skeleton139==='function'?skeleton139('Loading market performance…'):'<section class="card performance-loading1325" role="status">Loading imported market performance…</section>');
 try{
  const params=new URLSearchParams({period:kind,basis,index});if(key)params.set('key',key);
  const r=await panelGet1322('/api/v139/market-performance?'+params);if(!current())return;
  s.report=r;
  if(r.status!=='OK'){container.innerHTML=perfTabsHtml1325()+'<section class="card"><h3>No eligible period available</h3><p>No imported dates are eligible for this period type. Weekly periods use Monday–Friday; fiscal nine-month periods use July–March. Import authentic cash and KSE100 index data through the existing Import and Update Center. No sample records are substituted.</p></section>';enhanceWorkspace();return;}
  const titles={daily:'Date',weekly:'Year / week · Monday–Friday',monthly:'Month',quarterly:'Fiscal quarter',halfyear:basis==='calendar'?'Calendar half-year':'Fiscal half-year',ninemonth:basis==='calendar'?'Nine months ended (Jan–Sep)':'Nine months ended',yearly:basis==='calendar'?'Calendar year (Jan–Dec)':'Fiscal year'};
  const filter=kind==='daily'?`<input type="date" aria-label="Performance date" value="${h(r.selected)}" min="${h(r.options[r.options.length-1].key)}" max="${h(r.options[0].key)}" onchange="changePerformance1325('daily',this.value)">`:`<select aria-label="${h(titles[kind])}" onchange="changePerformance1325('${kind}',this.value)">${r.options.map(o=>`<option value="${h(o.key)}" ${r.selected===o.key?'selected':''}>${h(o.label)}${kind==='weekly'?' · '+fmtDate(o.start)+' – '+fmtDate(o.end):''}</option>`).join('')}</select>`;
  const idx=r.index,tone=pnlClass(idx.change),word=idx.change==null?'Comparison unavailable':idx.change>0?'UP':idx.change<0?'DOWN':'UNCHANGED';
  const periodHeading=kind==='daily'?fmtDate(r.selected):kind==='weekly'?'Week ended '+fmtDate(r.end):kind==='monthly'?'Month ended '+r.label:({quarterly:'Quarter ended ',halfyear:'Half-year ended ',ninemonth:'Nine months ended ',yearly:'Year ended '})[kind]+fmtDate(r.end)+' · '+r.label;
  const periodTag=basis==='calendar'?'CY':{daily:'DoD',weekly:'WoW',monthly:'MoM',quarterly:'QoQ',halfyear:'Period',ninemonth:'Period',yearly:'FY'}[kind];
  const basisCtl=perfBasisKind196(kind)?`<label>Basis <select aria-label="Fiscal or calendar basis" onchange="changePerfBasis196(this.value)"><option value="fiscal" ${basis==='fiscal'?'selected':''}>Fiscal Year (Jul–Jun)</option><option value="calendar" ${basis==='calendar'?'selected':''}>Calendar Year-End (Jan–Dec)</option></select></label>`:'';
  const indexCtl=`<label>Index <select aria-label="Index" onchange="changePerfIndex196(this.value)"><option value="kse100" ${index==='kse100'?'selected':''}>KSE-100 Index</option><option value="allshare" ${index==='allshare'?'selected':''}>KSE All Share Index</option></select></label>`;
  let html=perfTabsHtml1325()+`<section class="card filter-bar performance-filter1325">${indexCtl}${basisCtl}<label>${h(titles[kind])} ${filter}</label><span>${basis==='calendar'?'Calendar: Jan–Dec':'Fiscal year: Jul–Jun'} · Weeks: Mon–Fri</span>${key?`<button class="btn btn-secondary" onclick="changePerformance1325('${kind}',null)">Latest period</button>`:''}</section>`;
  html+=`<section class="card performance-hero1325"><div><div class="eyebrow">MARKET PERFORMANCE ${r.partial?'· PARTIAL PERIOD':''}</div><h2>Market Performance of ${h(periodHeading)}</h2><p>${fmtDate(r.start)} – ${fmtDate(r.end)}${r.requested&&r.requested!==r.selected?' · Requested '+h(fmtDate(r.requested))+'; last available session shown':''}</p><span class="badge ${r.partial?'badge-amber':'badge-green'}">${r.partial?'Incomplete imported period':'Final weekday reached · import coverage applies'}</span></div><div class="performance-index1325"><span>${h(r.index_name||'KSE-100 Index')} · ${idx.date?fmtDate(idx.date):'N/A'}</span><strong class="${tone}">${number1321(idx.close)} <small>points</small></strong><b class="${tone}">${word}${idx.change!=null?' by '+fmtNum(Math.abs(idx.change))+' pts | '+fmtPct(idx.pct,false):''}</b><small>${periodTag} · Baseline ${idx.baseline_date?fmtDate(idx.baseline_date):'unavailable'}</small></div></section>`;
  html+=`<div class="performance-stats1325"><span>Cash through <b>${r.cash_as_of?fmtDate(r.cash_as_of):'unavailable'}</b></span><span>Imported volume <b>${fmtInt(r.coverage.volume)} ${plural1339(r.coverage.volume,'share')}</b></span><span>${h(r.universe||'KSE100')} returns <b>${r.coverage.eligible} / ${r.coverage.members} ${plural1339(r.coverage.members,'member')}</b></span></div>`;
  html+=`<details class="card performance-method1325"><summary>Calculation &amp; coverage${r.warnings.length?' · '+r.warnings.length+' notes':''}</summary><p>${h(r.method)}</p><p>Cash coverage: ${r.cash_first?fmtDate(r.cash_first):'unavailable'} – ${r.cash_as_of?fmtDate(r.cash_as_of):'unavailable'}. Membership: ${h(r.coverage.membership_source||'not imported')}.</p><ul>${r.warnings.map(x=>`<li>${h(x)}</li>`).join('')}</ul></details>`;
  if(!r.coverage.members)html+='<p class="performance-warning1325" role="status">Imported KSE100 membership is missing. Volume charts remain available; KSE100 return charts are not fabricated.</p>';
  html+=perfKpis171(r,kind);html+=perfDonuts171(r,kind);html+=perfCombo1325(r.combo,kind,r);html+='<div class="performance-grid-layout1325 perf-grid171">'+r.charts.map(c=>perfChart1325(c,r)).join('')+'</div>';
  container.innerHTML=html;perfBindTips171(container);enhanceWorkspace();
 }catch(error){if(current()){s.report=null;container.innerHTML=perfTabsHtml1325()+`<section class="card"><h3>Performance could not be loaded</h3><p>${h(error.message)}</p><button class="btn btn-secondary" onclick="renderPerformance1325(document.getElementById('viewContainer'))">Retry</button><button class="btn btn-secondary" onclick="changePerformance1325('${kind}',null)">Latest period</button></section>`;}}
}
function exportPerformance1325(){
 const r=state.performance.report;if(!r||r.status!=='OK'){showToast('Load a market performance period before exporting.');return;}
 const rows=[['Market Performance',r.label],['Basis',r.basis||'fiscal'],['Index',r.index_name||'KSE-100 Index'],['Period start',r.start,'Period end',r.end],['Cash date',r.cash_as_of,'Index date',r.index.date],['Index close',r.index.close,'Change (pts)',r.index.change,'Change (%)',r.index.pct],['Method',r.method],...r.warnings.map(x=>['Coverage',x])];
 r.charts.forEach(ch=>{rows.push([], [ch.title],['Scrip / sector',`Value (${ch.unit})`,'Baseline date','End date','Eligible members','Sector members']);ch.rows.forEach(x=>rows.push([x.name,x.value,x.baseline_date,x.date,x.eligible,x.members]));});
 if(r.combo){rows.push([],['Index change and imported sector volume'],['Bucket start','Index date','Baseline date','Index change (pts)','Volume',...r.combo.sectors]);r.combo.buckets.forEach(x=>rows.push([x.date,x.index_date,x.baseline_date,x.index_change,x.volume,...r.combo.sectors.map(s=>x.sectors?.[s]??null)]));}
 const safe=value=>{let s=value==null?'':String(value);if(typeof value==='string'&&/^[\s]*[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"';};
 const blob=new Blob(['\uFEFF'+rows.map(row=>row.map(safe).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='Market_Performance_'+r.selected+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
