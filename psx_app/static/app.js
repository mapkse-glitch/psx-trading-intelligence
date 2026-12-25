// PSX Trading Intelligence Dashboard v1.3.10 — Frontend Application
const DEFAULT_QUICK_SYMBOLS = [
  "ATRL", "OGDC", "PPL", "PSO", "LUCK", "MLCF", "UBL", "HBL", "SYS", "TRG", "SAZEW", "FFC", "HUBC", "ENGROH"
];

function getSymbolSearchCounts() {
  try {
    const raw = localStorage.getItem("psx_symbol_search_counts_v2");
    return raw ? JSON.parse(raw) : {};
  } catch (e) {
    return {};
  }
}

function recordSymbolSearch(sym) {
  if (!sym) return;
  const clean = String(sym).trim().toUpperCase().split("-")[0];
  if (!clean || clean === "ALL" || clean === "CORE36" || clean.length > 10) return;
  try {
    const counts = getSymbolSearchCounts();
    counts[clean] = (counts[clean] || 0) + 1;
    localStorage.setItem("psx_symbol_search_counts_v2", JSON.stringify(counts));
  } catch (e) {
    // ignore storage errors
  }
}

function getQuickSelectSymbols(limit = 14) {
  const counts = getSymbolSearchCounts();
  const pool = new Set([...Object.keys(counts), ...DEFAULT_QUICK_SYMBOLS]);
  const arr = Array.from(pool);
  arr.sort((a, b) => {
    const ca = counts[a] || 0;
    const cb = counts[b] || 0;
    if (cb !== ca) return cb - ca;
    const ia = DEFAULT_QUICK_SYMBOLS.indexOf(a);
    const ib = DEFAULT_QUICK_SYMBOLS.indexOf(b);
    return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
  });
  return arr.slice(0, limit).map((sym) => ({
    symbol: sym,
    count: counts[sym] || 0,
  }));
}

const state = {
  currentView: "overview",
  apiCache: {},
  stagedBatch: null,
  ideas: {
    scope_or_sector: "CORE36",
    direction: "ALL",
    query: "",
  },
  analyst: {
    symbol: "ATRL",
    action: "Evaluate Buy / Hold / Sell",
  },
  top5Filter: { ticker: "ATRL", start_date: "2026-10-01", end_date: null, search: "", end_date_manual: false },
  accTab: { "91404": "broker_statement", "91269": "broker_statement" },
  accSelectedDate: { "91404": null, "91269": null },
  accDateManual: { "91404": false, "91269": false },
  commitInFlight: false,
  uploadInFlight: false,
  lastSnapshotId: null,
  freshnessStatus: null,
  freshnessInFlight: null,
  // Separate, independent per-sheet filter state for Module C (matching Futures_Analysis.xlsx)
  futures: {
    subtab: "monthly_comparison",
    apply_rolling: true,
    meta: null,
    monthly_comparison: { selected_date: null },
    month_filter: { selected_date: null, contract_month: "OCT" },
    symbol_filter: { contract_month: "OCTB", base_symbol: "OGDC", selected_date: "ALL" },
    annualized_comparison: { selected_date: null },
    date_filter: { selected_date: null },
    future_symbol_summary: { contract_symbol: "AGHA-OCT" },
    date_summary: { selected_date: null },
  },
  technical: {
    subtab: "core36",
    selectedSymbol: "ATRL",
    search: "",
    signalFilter: "ALL",
    screenerSort: { key: null, dir: -1 },
    screenerItems: [],
    forecastSort: { key: null, dir: -1 },
    forecastItems: [],
  },
  selectedDoc: "CLOUD_HOSTING_AND_SYNC_GUIDE.md",
};

const VIEW_TITLES = {
  overview: "Overview",
  import: "02 • Import and Update Center",
  top5: "03 • Top 5 Volume & Rate Register",
  acc91404: "04 • Account 91404 Performance",
  acc91269: "05 • Account 91269 Performance",
  futures: "06 • Futures Comparison & Annualized Analysis",
  technical: "07 • Technical Analysis, Setup Generator & 36-Ticker",
  market: "08 • Market Explorer",
  reconciliation: "11 • Data Quality & Legacy Reconciliation",
  exports: "09 • Exports & reports",
  performance: "10 • Market Performance",
  companyrecords: "Alphabetical Company Records",
  topvolumes: "Top Symbol Volumes",
  records: "09 • Records",
  settings: "12 • Settings, Rule Versioning & Database Backup",
  highlow: "12 • Symbol High-Low Analysis",
  monthlysector: "13 • Monthly Sector Performance",
  monthlyindex: "14 • Monthly Index Performance",
};

function fmtNum(v, decimals = 2) {
  if (v === null || v === undefined || v === "N/A" || (typeof v === "string" && v.trim() === "") || Number.isNaN(Number(v))) return "N/A";
  return Number(v).toLocaleString("en-US", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

// Display dates only; database values, date inputs and sorting keys stay ISO.
function fmtDate(v) {
 if(!v)return '—';const str=String(v),months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
 const display=(y,m,d)=>`${Number(d)} ${months[Number(m)-1]} ${y}`;
 let match=str.match(/^(\d{4})-(\d{2})-(\d{2})$/);
 const legacy=str.match(/^(\d{2})-(\d{2})-(\d{4})$/);if(!match&&legacy)match=[str,legacy[3],legacy[2],legacy[1]];
 if(match){const [,y,m,d]=match,check=new Date(`${y}-${m}-${d}T12:00:00Z`);if(!Number.isNaN(check.getTime())&&check.toISOString().slice(0,10)===`${y}-${m}-${d}`)return display(y,m,d);return str;}
 if(/^\d{4}-\d{2}-\d{2}[T ]/.test(str)){
  const date=new Date(str);if(!Number.isNaN(date.getTime())){
   const parts=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Karachi',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(date),get=t=>parts.find(p=>p.type===t)?.value;
   return `${display(get('year'),get('month'),get('day'))} ${get('hour')}:${get('minute')} PKT`;
  }
 }return str;
}
/* Month and year for the Overview account cards ("Dec 2026"), from an ISO date.
   The card's month comes from the account's own latest trading day. */
function fmtMonthYear(v){
 if(!v)return '—';const str=String(v),months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
 const match=str.match(/^(\d{4})-(\d{2})-(\d{2})/);
 if(!match)return str;
 return `${months[Number(match[2])-1]} ${match[1]}`;
}
function escapeHtml(v) { return String(v ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }

function fmtInt(v) {
  if (v === null || v === undefined || v === "N/A" || (typeof v === "string" && v.trim() === "") || Number.isNaN(Number(v))) return "N/A";
  return Math.round(Number(v)).toLocaleString("en-US");
}

function fmtPct(v, isFraction = true) {
  if (v === null || v === undefined || v === "N/A" || (typeof v === "string" && v.trim() === "") || Number.isNaN(Number(v))) return "N/A";
  const pct = isFraction ? Number(v) * 100 : Number(v);
  const sign = pct > 0 ? "+" : "";
  return `${sign}${pct.toFixed(2)}%`;
}

// Singular/plural helper for count+noun strings (approved text-corrections batch, 2026-11-30).
// n===1 returns the singular; otherwise the explicit plural, or singular+'s'.
function plural1339(n, singular, plural) { return Number(n) === 1 ? singular : (plural || singular + 's'); }

function pnlClass(v) {
  if (v === null || v === undefined || v === "N/A") return "";
  const n = Number(v);
  if (n > 0) return "pos";
  if (n < 0) return "neg";
  return "";
}

function showToast(msg, isError = false) {
  const el = document.getElementById("toastBanner");
  el.textContent = msg;
  el.style.borderColor = isError ? "var(--neg-red)" : "var(--pos-green)";
  el.style.backgroundColor = isError ? "var(--neg-red-bg)" : "var(--pos-green-bg)";
  el.style.color = isError ? "var(--neg-red)" : "var(--pos-green)";
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 5500);
}

function copyTextToClipboard(text, label = "Analysis report") {
  navigator.clipboard.writeText(text).then(() => {
    showToast(`Copied ${label} to clipboard!`);
  }).catch(() => {
    showToast(`Could not copy to clipboard automatically.`, true);
  });
}

function databaseNotice1313(payload) {
  const el = document.getElementById('databaseNotice1313');
  if (!el) return;
  if (!payload) { el.classList.add('hidden'); return; }
  el.innerHTML = `<h3 class="neg">Database connection unavailable</h3><p>${escapeHtml(payload.detail || 'Prices and saved records cannot be loaded right now.')}</p><button class="btn btn-primary" onclick="refreshCurrentView()">Retry connection</button> <a class="btn btn-secondary" href="/api/health?diagnose=true" target="_blank" rel="noopener noreferrer">Connection diagnostics</a>`;
  el.classList.remove('hidden');
  document.getElementById('sidebarDbStatus').textContent = 'Database unavailable';
  document.querySelector('.status-pill').dataset.connection = 'unavailable';
}

// Concurrent identical GETs share one request, including across page transitions.
// A refresh/import swaps state.apiCache and therefore also isolates in-flight reads.
const apiFlights1323=new WeakMap();
async function apiGet(url, useCache = true) {
 const scope=state.apiCache;
 if(useCache&&scope[url])return scope[url];
 let flights=apiFlights1323.get(scope);if(!flights){flights=new Map();apiFlights1323.set(scope,flights);}
 let request=flights.get(url);
 if(!request){
  request=(async()=>{
   const res=await fetch(url);
   if(!res.ok){const err=await res.json().catch(()=>({detail:res.statusText}));if(res.status===503&&err.code)databaseNotice1313(err);const error=new Error(err.detail||'API request failed');error.code=err.code;throw error;}
   const data=await res.json();databaseNotice1313(null);return data;
  })();
  flights.set(url,request);
 }
 try{const data=await request;if(useCache&&state.apiCache===scope)scope[url]=data;return data;}
 finally{if(flights.get(url)===request)flights.delete(url);}
}

function clearClientCache() {
  state.apiCache = {};
  if (typeof brokerStmtApi1385 !== "undefined") { brokerStmtApi1385.data = null; brokerStmtApi1385.loading = null; brokerStmtApi1385.failed = false; brokerStmtApi1385.failedAt = 0; }
  renderLatestBadge(state.currentView).catch(() => {});
}

async function refreshCurrentView() {
  const fresh = await verifyWorkspaceFreshness(true);
  clearClientCache();
  await switchView(state.currentView);
  showToast(fresh.status === 'CURRENT' ? "Latest cloud snapshot verified; refreshed current data." : (fresh.status === 'LOCAL' ? "Refreshed local canonical data (cloud sync is not configured)." : fresh.message), !['CURRENT','LOCAL'].includes(fresh.status));
}

async function switchView(view) {
  if (view === "exports") { exportCurrentModule(); return; }
  // Keep existing programmatic view names working after moving their navigation.
  if (view === 'highlow') { state.market.tab='highLow'; view='market'; }
  else if (view === 'monthlysector' || view === 'monthlyindex') { state.market.tab='monthlyPerformance'; analytics1335.monthlyView=view==='monthlysector'?'sector':'index'; view='market'; }
  state.currentView = view;
  if (view === 'reconciliation' || view === 'settings') document.getElementById('systemManagementNav').open=true;
  toggleMenu(false);
  document.querySelectorAll(".nav-btn[data-view]").forEach((b) => {
    b.classList.toggle("active", b.dataset.view === view);
  });
  document.getElementById("viewTitle").textContent = VIEW_TITLES[view] || "Dashboard";
  const previous = document.getElementById("viewContainer");
  const container = document.createElement('div');
  container.id = 'viewContainer'; container.className = 'view-container'; container.tabIndex = -1; container.dataset.view = view;
  container.innerHTML = typeof skeleton139==='function'?skeleton139('Loading workspace…'):'<p class="loading" role="status">Loading workspace…</p>';
  previous.replaceWith(container);

  container.style.animation = "none";
  container.offsetHeight;
  container.style.animation = "";

  renderLatestBadge(view).catch(() => {});
  try {
    if (view === "overview") await renderOverview(container);
    else if (view === "import") await renderImportCenter(container);
    else if (view === "top5") await renderTop5View(container);
    else if (view === "acc91404") await renderAccountView(container, "91404");
    else if (view === "acc91269") await renderAccountView(container, "91269");
    else if (view === "futures") await renderFuturesView(container);
    else if (view === "technical") await renderTechnicalView(container);
    else if (view === "market") await renderMarketView(container);
    else if (view === "performance") await renderPerformance1325(container);
    else if (view === "companyrecords") await renderCompanyRecords1339(container);
    else if (view === "topvolumes") await renderTopVolume1339(container);
    else if (view === "records") await renderRecords1339(container);
    else if (view === "highlow") await renderAnalytics1335(container,'high');
    else if (view === "monthlysector") await renderAnalytics1335(container,'sector');
    else if (view === "monthlyindex") await renderAnalytics1335(container,'index');
    else if (view === "reconciliation") await renderReconciliationView(container);
    else if (view === "exports") await renderExportsView(container);
    else if (view === "settings") await renderSettingsView(container);
  } catch (err) {
    container.innerHTML = err.code
      ? '<div class="card"><h3>Records not loaded</h3><p>Restore the database connection using the controls above. No empty replacement data have been created.</p></div>'
      : `<div class="card"><h3 class="neg">Error loading view</h3><p>${escapeHtml(err.message)}</p><button class="btn btn-primary" onclick="refreshCurrentView()">Retry</button></div>`;
  }
}

// ============================================================================
// SHARED COMPONENT BUILDERS:
// 1. Trading Ideas Generator Card
// 2. Automated Technical Analyst Card
// ============================================================================
function buildQuickSelectBarHtml(activeSymbol, onClickFnName) {
  const quickItems = getQuickSelectSymbols(13);
  return quickItems.map((item) => {
    const isAct = item.symbol === activeSymbol;
    const countBadge = "";
    return `<button type="button" class="quick-pill ${isAct ? "active" : ""}" onclick="${onClickFnName}('${item.symbol}')" title="Click to analyze">${item.symbol}${countBadge}</button>`;
  }).join("");
}

function buildTradingIdeasCardHtml(ideasRes, filtersMeta) {
  if (ideasRes.status === "BLOCKED") return `<section class="card notice" id="tradingIdeasCard"><h3>Setups paused: check dates</h3><p>${escapeHtml(ideasRes.message)}</p><button class="btn btn-secondary" onclick="switchView('settings')">Review date integrity</button></section>`;
  const idState = state.ideas;
  const sectorOptions = (filtersMeta?.sectors || []).map(
    (s) => `<option value="${escapeHtml(s)}" ${idState.scope_or_sector === s ? "selected" : ""}>Sector: ${escapeHtml(s)}</option>`
  ).join("");

  return `
    <div class="card card-hero" id="tradingIdeasCard">
      <div class="card-header">
        <div>
          <div class="card-title">
            <span class="badge badge-blue">CARD 1</span>
            1. Trading Ideas Generator — possible trades, not promises
          </div>
          <div class="card-subtitle">Stocks checked: ${ideasRes.candidates_scanned}. Uses the full stored price history, plus available trading-volume and same-day futures context. A checked stock does not automatically qualify for a trade.</div>
        </div>
        <span class="badge badge-green" title="Every number below is computed directly from the canonical SQLite database — 9-Factor Technicals (Module D), Module A Top 5 Volume Register and Module C Futures basis. No external AI/prompts involved.">Pure Data &amp; Analysis • As of ${fmtDate(ideasRes.market_latest_date || (ideasRes.setups[0] ? ideasRes.setups[0].trade_date : "latest data"))}</span>
      </div>

      <div class="filter-bar" style="margin-bottom:14px;">
        <div class="filter-group">
          <label>Stock / Index / Sector:</label>
          <select id="ideasScopeSelect" onchange="runTradingIdeasGenerator()">
            <option value="CORE36" ${idState.scope_or_sector === "CORE36" ? "selected" : ""}>Core 36 watchlist (not an index)</option>
            <option value="TOP5_VOL" ${idState.scope_or_sector === "TOP5_VOL" ? "selected" : ""}>Top 5 Volume Register</option>
            <option value="FUTURES" ${idState.scope_or_sector === "FUTURES" ? "selected" : ""}>Futures-observed symbols (eligibility unverified)</option>
            <option value="ALL_MARKET" ${idState.scope_or_sector === "ALL_MARKET" ? "selected" : ""}>All imported cash equities</option>
            ${(filtersMeta.reference_lists||[]).filter(x=>x!=="COMP_LIST").map(x=>`<option value="${escapeHtml(x)}" ${idState.scope_or_sector===x?"selected":""}>Imported list: ${escapeHtml(x)}</option>`).join("")}${sectorOptions}
          </select>
        </div>
        <div class="filter-group">
          <label>Custom Ticker/Sector:</label>
          <input type="text" id="ideasQueryInput" placeholder="e.g. OGDC, Cement, Banking..." value="${idState.query}" style="width:165px;" oninput="scheduleIdeas139()" onkeydown="if(event.key==='Enter'){clearTimeout(ideasTimer139);runTradingIdeasGenerator()}" />
        </div>
        <div class="filter-group">
          <label>Setup Direction:</label>
          <select id="ideasDirSelect" onchange="runTradingIdeasGenerator()">
            <option value="ALL" ${idState.direction === "ALL" ? "selected" : ""}>All directions</option>
            <option value="LONG" ${idState.direction === "LONG" ? "selected" : ""}>Long / Buy Setups Only</option>
            <option value="SHORT" ${idState.direction === "SHORT" ? "selected" : ""}>Futures short candidates — verify contract</option>
          </select>
        </div>
        <button class="btn btn-primary" onclick="runTradingIdeasGenerator()">⚡ Scan for Qualified Setups</button>
      </div>

      <p class="score-disclaimer">${escapeHtml(ideasRes.screening_note || "Scores rank deterministic rules, not a probability of profit. Historical data only; no order is placed.")}</p>${ideasRes.setups.length === 0 ? '<p class="card">No safe new-trade setup passed the current checks. Wait rather than forcing a buy or short. See each stock’s reason below.</p>' : ""}
      <div class="setup-grid">
        ${ideasRes.setups.map((st) => {
          const isLong = st.direction.includes("BUY");
          return `
            <div class="setup-card">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <span class="badge ${isLong ? "badge-green" : "badge-red"}">#${st.rank} • ${st.direction}</span>
                  <b style="font-size:15px;margin-left:6px;cursor:pointer;color:var(--text-main);text-decoration:underline;" onclick="triggerAnalystForTicker('${st.symbol}')" title="Click to analyze ${st.symbol} in Card 2">${st.display_label}</b>
                  <span style="font-size:11px;color:var(--text-muted);margin-left:4px;">(${escapeHtml(st.sector)})</span>
                </div>
                <div style="text-align:right;">
                  <span class="badge badge-blue">Ranking points: ${st.setup_score}/100 — not a win %</span>
                </div>
              </div>

              <div class="conviction-bar-bg">
                <div class="conviction-bar-fill" style="width:${st.setup_score}%"></div>
              </div>

              <div class="setup-price-grid">
                <div class="setup-price-cell"><span>Reference entry (PKR)</span><b style="color:var(--accent-blue);">${fmtNum(st.entry_price)}</b></div>
                <div class="setup-price-cell"><span>First take-profit price</span><b class="pos">${fmtNum(st.target_1)}</b></div>
                <div class="setup-price-cell"><span>Second reference target</span><b class="pos">${fmtNum(st.target_2)}</b></div>
                <div class="setup-price-cell"><span>Stop-loss / loss limit</span><b class="neg">${fmtNum(st.stop_loss)}</b></div>
                <div class="setup-price-cell"><span>Potential gain / loss (first target)</span><b>${st.risk_reward_t1}</b></div>
              </div>

              <p><b>When:</b> Next trading day’s opening price only, between ${fmtNum(st.entry_price*.9975)} and ${fmtNum(st.entry_price*1.0025)} PKR. Skip an opening price outside that range; do not chase a later intraday entry.</p><p>${isLong?'Buy only if the price and cost checks still pass. Exit if price falls to the loss limit, or take profit at the first target.':'Short only with confirmed broker permission. Buy back at the loss limit if price rises, or take profit at the first target if price falls.'} Recheck that the possible gain is at least 1.5 times the possible loss and stays positive after costs.</p>
              <details><summary>Detailed indicators (optional)</summary><div style="display:flex;gap:6px;flex-wrap:wrap;margin:6px 0;">
                <span class="badge badge-blue" title="Wilder RSI(14)">RSI ${st.rsi14}</span>
                <span class="badge badge-blue" title="Average Directional Index — trend strength">ADX ${st.adx14}</span>
                <span class="badge ${st.trend_state.startsWith("Bullish") ? "badge-green" : (st.trend_state.startsWith("Bearish") ? "badge-red" : "badge-blue")}" title="EMA 9 / 21 / 50 alignment">${st.trend_state}</span>
                <span class="badge ${st.momentum_state.startsWith("Rising") ? "badge-green" : "badge-red"}" title="MACD histogram momentum">${st.momentum_state}</span>
                <span class="badge badge-blue" title="Session volume vs 20-day average">Vol ${st.volume_ratio}× avg</span>
              </div></details>
              <div style="font-size:11.4px;color:var(--warn-amber);background:rgba(251,191,36,0.07);border:1px solid rgba(251,191,36,0.3);border-radius:6px;padding:6px 9px;margin-bottom:8px;"><b>⚠ Do not enter / exit warning:</b> ${st.invalidation}</div>

              <details class="setup-details"><summary>View rationale &amp; background</summary><div style="font-size:12px;color:var(--text-main);">
                <b style="color:var(--accent-blue);">Technical rationale</b>
                <ul style="padding-left:16px;margin-top:3px;">
                  ${st.technical_why.map((line) => `<li>${line}</li>`).join("")}
                </ul>
              </div>

              <div style="font-size:11.6px;color:var(--text-main);">
                <b style="color:var(--pos-green);">Background &amp; liquidity (verify independently)</b>
                <ul style="padding-left:16px;margin-top:3px;">
                  ${st.fundamental_why.map((line) => `<li>${escapeHtml(line)}</li>`).join("")}
                </ul>
              </div></details>
            </div>
          `;
        }).join("")}
      </div>
    </div>
  `;
}

function buildDetailedAnalystCardHtml(analystRes) {
  if (analystRes.status === "BLOCKED" || analystRes.status === "NO_DATA") return `<section class="card notice" id="automatedAnalystCard"><h3>Analysis unavailable</h3><p>${escapeHtml(analystRes.message)}</p></section>`;
  const anState = state.analyst;
  const lat = analystRes.latest || {};
  const sig = lat.signal || {};
  const tl = analystRes.trend_line || {};
  const ws = analystRes.weekly_summary || {};
  const dp = (lat.daily_pivots || {}).classic || {};
  const wp = (lat.weekly_pivots || {}).pivots || {};

  return `
    <div class="card card-hero" id="automatedAnalystCard">
      <div class="card-header">
        <div>
          <div class="card-title">
            <span class="badge badge-green">CARD 2</span>
            2. Automated Technical Analyst — Daily &amp; Weekly Step-by-Step Breakdown
          </div>
          <div class="card-subtitle">Multi-timeframe Daily + Weekly chart analysis, Linear Regression Trend Lines, Support/Resistance, Moving Averages &amp; Momentum</div>
        </div>
        <div style="display:flex;gap:8px;align-items:center;">
          <span class="badge badge-green" title="Computed directly from daily &amp; weekly OHLCV, Wilder RSI, MACD, Bollinger, EMA stack, ADX and pivot data — no external AI/prompts involved.">Pure Data &amp; Analysis</span>
          <button class="btn btn-primary" onclick="openTickerDeepDive('${analystRes.symbol}')">📈 Open Interactive Chart →</button>
        </div>
      </div>

      <div class="filter-bar" style="margin-bottom:14px;">
        <div class="filter-group">
          <label>Ticker Symbol:</label>
          <input type="text" id="analystTickerInput" value="${anState.symbol}" style="width:160px;font-weight:700;" oninput="scheduleAnalyst139()" onkeydown="if(event.key==='Enter'){clearTimeout(analystTimer);runAutomatedAnalyst()}" />
        </div>
        <div class="filter-group" style="flex-wrap:wrap;">
          <label title="Automatically ranks your most-searched symbols first!">Quick Select (Most Searched):</label>
          ${buildQuickSelectBarHtml(anState.symbol, "triggerAnalystForTicker")}
        </div>
        <div class="filter-group">
          <label>Action Mode:</label>
          <select id="analystActionSelect" onchange="runAutomatedAnalyst()">
            <option value="Evaluate Buy / Hold / Sell" ${anState.action === "Evaluate Buy / Hold / Sell" ? "selected" : ""}>Evaluate Buy / Hold / Sell</option>
            <option value="Evaluate Long Entry Setup" ${anState.action === "Evaluate Long Entry Setup" ? "selected" : ""}>Evaluate Long Entry Setup</option>
            <option value="Evaluate Short / Take-Profit" ${anState.action === "Evaluate Short / Take-Profit" ? "selected" : ""}>Evaluate Short / Take-Profit</option>
          </select>
        </div>
        <button class="btn btn-primary" onclick="runAutomatedAnalyst()">Refresh analysis</button>
      </div>

      ${typeof previousSymbolLine1339==='function'?previousSymbolLine1339(anState.symbol):''}
      <div class="grid-4" style="margin-bottom:14px;">
        <div class="kpi-box">
          <div class="kpi-label">${escapeHtml(analystRes.display_label)} (${escapeHtml(analystRes.sector)})</div>
          <div class="kpi-value">${fmtNum(lat.close)} PKR</div>
          <div class="kpi-sub ${pnlClass(lat.change_pct)}">Daily Chg: ${fmtPct(lat.change_pct, false)} • Completed 4W Chg: ${fmtPct(ws.change_4w_pct, false)}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">20D Trend Line &amp; Channel</div>
          <div class="kpi-value ${pnlClass(tl.slope_pkr_per_day)}" style="font-size:16px;">Slope: ${tl.slope_pkr_per_day > 0 ? "+" : ""}${tl.slope_pkr_per_day} PKR/d</div>
          <div class="kpi-sub">Channel: ${fmtNum(tl.lower_channel_support)} – ${fmtNum(tl.upper_channel_resistance)} PKR</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Daily &amp; Weekly Pivots</div>
          <div class="kpi-value" style="font-size:16px;">D-P: ${fmtNum(dp.P)} | W-P: ${fmtNum(wp.P)}</div>
          <div class="kpi-sub">S1: ${fmtNum(dp.S1)} | R1: ${fmtNum(dp.R1)} | R2: ${fmtNum(dp.R2)}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Opening-Trade Decision / Raw Signal</div>
          <div class="kpi-value ${sig.score > 0 ? "pos" : (sig.score < 0 ? "neg" : "")}">${sig.trade_plan?.status === "VALID" ? sig.combined_signal : "NO OPENING TRADE"} (${sig.score > 0 ? "+" : ""}${sig.score}/9)</div>
          <div class="kpi-sub">Raw signal: ${escapeHtml(sig.combined_signal)} • ${escapeHtml(sig.trade_plan?.reason || sig.invalidation || "")}<br>Entry: ${fmtNum(sig.entry_reference)} | SL: ${fmtNum(sig.stop_loss_reference)} | Target: ${fmtNum(sig.target_reference)}</div>
        </div>
      </div>

      ${(() => {
        const ss = analystRes.structure_snapshot || {};
        return `<div style="display:flex;gap:7px;flex-wrap:wrap;margin-bottom:14px;">
          ${[
            [ss.weekly_trend ? "Completed-week context: " + ss.weekly_trend : "", ss.weekly_trend && ss.weekly_trend.startsWith("BULLISH") ? "badge-green" : (ss.weekly_trend && ss.weekly_trend.startsWith("BEARISH") ? "badge-red" : "badge-blue")],
            [ss.price_vs_daily_pivot, ss.price_vs_daily_pivot && ss.price_vs_daily_pivot.startsWith("ABOVE") ? "badge-green" : "badge-red"],
            [ss.ma_alignment, ss.ma_alignment && parseInt(ss.ma_alignment) >= 5 ? "badge-green" : "badge-blue"],
            [ss.rsi_zone, "badge-blue"],
            [ss.adx_strength, "badge-blue"],
            [ss.macd_momentum, ss.macd_momentum && ss.macd_momentum.startsWith("Rising") ? "badge-green" : "badge-red"],
          ].filter(x => x[0]).map(([txt, cls]) => `<span class="badge ${cls}">${txt}</span>`).join("")}
        </div>`;
      })()}

      <div class="grid-2" style="margin-bottom:0;">
        <div class="step-list">
          ${(analystRes.step_by_step_analysis || []).map((st) => `
            <div class="step-item">
              <div class="step-item-hdr">
                <span>${st.step}</span>
                <span class="badge badge-blue">${st.verdict}</span>
              </div>
              <div style="font-size:12px;color:var(--text-main);">${st.detail}</div>
            </div>
          `).join("")}
        </div>

        <div style="display:flex;flex-direction:column;gap:12px;">
          ${(() => {
            const kl = analystRes.key_levels || {};
            const lvl = (name, v, role, tone) => v == null ? "" : `<tr><td>${name}</td><td class="num"><b>${fmtNum(v)}</b></td><td><span class="badge ${tone}">${role}</span></td></tr>`;
            return `<div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Key Levels Map (${analystRes.symbol})</th><th class="num">Price (PKR)</th><th>Role</th></tr></thead>
              <tbody>
                ${lvl("Upper Channel Resistance", kl.upper_channel, "Trend Limit", "badge-blue")}
                ${lvl("Swing High (20D)", kl.swing_high_20d, "Major Resistance", "badge-red")}
                ${lvl("Daily R3", kl.r3, "Resistance", "badge-red")}
                ${lvl("Daily R2", kl.r2, "Resistance", "badge-red")}
                ${lvl("Daily R1", kl.r1, "Resistance", "badge-red")}
                ${lvl("Regression Center (20D)", kl.regression_center, "Fair Value", "badge-blue")}
                ${lvl("Daily Pivot (P)", kl.daily_pivot, "Balance Point", "badge-blue")}
                ${lvl("Weekly Pivot (W-P)", kl.weekly_pivot, "Weekly Balance", "badge-blue")}
                ${lvl("Daily S1", kl.s1, "Support", "badge-green")}
                ${lvl("Daily S2", kl.s2, "Support", "badge-green")}
                ${lvl("Daily S3", kl.s3, "Support", "badge-green")}
                ${lvl("Swing Low (20D)", kl.swing_low_20d, "Major Support", "badge-green")}
                ${lvl("Lower Channel Support", kl.lower_channel, "Trend Limit", "badge-blue")}
              </tbody>
            </table>
          </div>`;
          })()}

          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr><th>Moving Average (Daily &amp; Weekly)</th><th class="num">Level (PKR)</th><th class="num">Dist %</th><th>Alignment Status</th></tr>
              </thead>
              <tbody>
                ${(analystRes.moving_averages_matrix || []).map((m) => `
                  <tr>
                    <td><b>${m.name}</b></td>
                    <td class="num">${fmtNum(m.value)}</td>
                    <td class="num ${pnlClass(m.distance_pct)}">${fmtPct(m.distance_pct, false)}</td>
                    <td><span class="badge ${m.status.includes("BULLISH") ? "badge-green" : "badge-red"}">${m.status}</span></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>

          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr><th>Week</th><th>Period</th><th class="num">Open</th><th class="num">High</th><th class="num">Low</th><th class="num">Close</th><th class="num">Volume</th></tr>
              </thead>
              <tbody>
                ${TableDisplay.newestFirst(ws.recent_weeks, w => w.end_date).slice(0, 5).map((w) => `
                  <tr>
                    <td><b>${w.week_key}</b></td>
                    <td>${fmtDate(w.start_date)} → ${fmtDate(w.end_date)}</td>
                    <td class="num">${fmtNum(w.open)}</td>
                    <td class="num">${fmtNum(w.high)}</td>
                    <td class="num">${fmtNum(w.low)}</td>
                    <td class="num"><b>${fmtNum(w.close)}</b></td>
                    <td class="num">${fmtInt(w.volume)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  `;
}

async function runTradingIdeasGenerator() {
  const scopeEl = document.getElementById("ideasScopeSelect");
  const queryEl = document.getElementById("ideasQueryInput");
  const dirEl = document.getElementById("ideasDirSelect");
  if (scopeEl) state.ideas.scope_or_sector = scopeEl.value;
  if (queryEl) {
    state.ideas.query = queryEl.value;
    if (queryEl.value.trim()) recordSymbolSearch(queryEl.value.trim());
  }
  if (dirEl) state.ideas.direction = dirEl.value;

  const qs = new URLSearchParams({
    scope_or_sector: state.ideas.scope_or_sector,
    direction: state.ideas.direction,
    query: state.ideas.query,
    limit: "5",
  });
  const [ideasRes, filtersMeta] = await Promise.all([
    apiGet(`/api/intelligence/trading-ideas?${qs.toString()}`, false),
    apiGet("/api/intelligence/filters"),
  ]);
  const cardEl = document.getElementById("tradingIdeasCard");
  if (cardEl) {
    cardEl.outerHTML = buildTradingIdeasCardHtml(ideasRes, filtersMeta);
  }
}

async function runAutomatedAnalyst(explicitSymbol = null) {
  const symEl = document.getElementById("analystTickerInput");
  const actEl = document.getElementById("analystActionSelect");

  if (explicitSymbol) {
    state.analyst.symbol = explicitSymbol.trim().toUpperCase();
    if (symEl) symEl.value = state.analyst.symbol;
  } else if (symEl && symEl.value.trim()) {
    state.analyst.symbol = symEl.value.trim().toUpperCase();
  }
  if (actEl) state.analyst.action = actEl.value;
  if (typeof resolveCurrentSymbol==='function') state.analyst.symbol=resolveCurrentSymbol(state.analyst.symbol);

  recordSymbolSearch(state.analyst.symbol);

  const res = await apiGet(
    `/api/intelligence/automated-analyst/${encodeURIComponent(state.analyst.symbol)}?action=${encodeURIComponent(state.analyst.action)}`,
    false
  );
  const cardEl = document.getElementById("automatedAnalystCard");
  if (cardEl) {
    cardEl.outerHTML = buildAutomatedAnalystCardHtml(res);
  }
}

async function triggerAnalystForTicker(sym) {
  const clean0 = (sym || "ATRL").trim().toUpperCase();
  const clean = typeof resolveCurrentSymbol==='function'?resolveCurrentSymbol(clean0):clean0;
  state.analyst.symbol = clean;
  recordSymbolSearch(clean);
  const cardEl = document.getElementById("automatedAnalystCard");
  if (cardEl) {
    await runAutomatedAnalyst(clean);
    if (state.currentView === "technical" && state.technical.subtab === "deep_dive") {
      state.technical.selectedSymbol = clean;
      await renderTechnicalView(document.getElementById("viewContainer"));
    }
  } else {
    openTickerDeepDive(clean);
  }
}

// ============================================================================
// 01. OVERVIEW DASHBOARD
// ============================================================================
/* Overview account card: the CURRENT MONTH's Net P&L (acc.mtd), not YTD.
   The month label comes from the account's own latest trading day, so the card
   rolls to the new month automatically when fresh data is imported. The MTD
   figure is the same summary the account detail page shows (same month
   boundaries, same commission treatment), so the two always agree. */
function overviewAccountCardHtml(acc,id,brokerRowsHtml){
 const month=acc.latest_trading_day?fmtMonthYear(acc.latest_trading_day):'';
 return `<section class="card account-card"><div class="account-card-top"><span class="eyebrow">ACCOUNT ${id}</span><button class="text-button" onclick="switchView('acc${id}')">Open account →</button></div><div class="metric-caption">Net P&amp;L${month?` — ${month}`:''}</div><div class="account-value ${pnlClass(acc.mtd.net_pnl)}">${fmtNum(acc.mtd.net_pnl)} <small>PKR</small></div>${brokerRowsHtml||''}<div class="account-footer"><span>Latest trading day <b>${fmtDate(acc.latest_trading_day)}</b></span></div><div class="account-note13160" role="status">${acc.has_commission_review ? 'Commission review required; totals may include unverified historical charges.' : ''}</div></section>`;
}
/* Combined card (v1.3.160, Muhammad): FIRST card, both accounts' total.
   Every figure is the sum of the two accounts from the same live sources
   (Overview MTD + latest Sherman broker statements); nothing baked.
   Broker rows use the Broker Statement tab definitions: net worth shown
   as the plus position, ledger = actual balance (statement Total with
   next-day DFC/UIN demand removed), hedge difference unsigned. */
function overviewBrokerTotals13159(records){
 const rows=(records||[]).filter(Boolean);
 if(!rows.length)return null;
 const sum=f=>rows.reduce((t,r)=>t+(f(r)||0),0);
 const demand=r=>((r.next_day)||[]).filter(v=>/(?:DFC|UIN)\s*DEMAN?D/i.test(v.narration||'')).reduce((t,v)=>t+(v.credit||0)-(v.debit||0),0);
 return {
  date:rows.map(r=>r.date).sort().slice(-1)[0],
  netWorth:sum(r=>r.net_worth==null?0:Math.abs(r.net_worth)),
  ledger:sum(r=>(r.ledger_total||0)+demand(r)),
  equity:sum(r=>r.holdings_total?r.holdings_total.mv:0),
  futures:sum(r=>r.futures_total?r.futures_total.out:0),
  withheld:sum(r=>r.withheld||0),
  demand:sum(demand)
 };
}
function overviewBrokerRowsHtml13159(t){
 if(!t)return '';
 const rs=v=>'Rs '+fmtNum(v);
 const ledger='Rs '+fmtNum(Math.abs(t.ledger))+(t.ledger<0?' Cr':t.ledger>0?' Dr':'');
 const row=(label,value,cls)=>`<div class="account-broker-row13159"><span>${label}</span><b class="${cls||''}">${value}</b></div>`;
 return `<div class="account-broker13159">${row('Net Worth',rs(t.netWorth),'pos')}${row('Ledger Balance',ledger,t.ledger<0?'pos':t.ledger>0?'neg':'')}${row('Total Equity Position',rs(t.equity))}${row('Futures Outstanding',rs(t.futures))}${row('Hedge Difference',rs(Math.abs(t.equity-t.futures)))}${row('Profit Withheld',rs(t.withheld))}${row('DFC Demand',rs(t.demand))}<div class="account-broker-date13159">Broker statement ${fmtDate(t.date)}</div></div>`;
}
function overviewCombinedCardHtml13159(a,b,brokerRowsHtml){
 const month=(a.latest_trading_day||b.latest_trading_day)?fmtMonthYear(a.latest_trading_day||b.latest_trading_day):'';
 const netPnl=(a.mtd.net_pnl||0)+(b.mtd.net_pnl||0);
 const latest=[a.latest_trading_day,b.latest_trading_day].filter(Boolean).sort().slice(-1)[0];
 return `<section class="card account-card account-combined13159"><div class="account-card-top"><span class="eyebrow">BOTH ACCOUNTS — TOTAL</span><span class="account-combined-ids13159">91404 + 91269</span></div><div class="metric-caption">Net P&amp;L${month?` — ${month}`:''}</div><div class="account-value ${pnlClass(netPnl)}">${fmtNum(netPnl)} <small>PKR</small></div>${brokerRowsHtml||''}<div class="account-footer"><span>Latest trading day <b>${fmtDate(latest)}</b></span></div><div class="account-note13160" role="status">${(a.has_commission_review||b.has_commission_review) ? 'Commission review required; totals may include unverified historical charges.' : ''}</div></section>`;
}
async function renderOverview(container) {
  const ticket = beginViewRender(container);
  const [data, status, broker] = await Promise.all([apiGet('/api/overview?brief=true'), apiGet('/api/system/status', false), apiGet('/api/broker-statements', false).catch(()=>null)]);
  const brokerLatest13159=id=>{const d=broker&&broker[id];if(!d||!d.dates||!d.dates.length)return null;return [...d.dates].sort((x,y)=>x.date.localeCompare(y.date)).slice(-1)[0];};
  const brokerRows13159=ids=>overviewBrokerRowsHtml13159(overviewBrokerTotals13159(ids.map(brokerLatest13159)));
  const sys = data.system, a = data.account_91404, b = data.account_91269;
  const cloud = status.cloud_sync;
  const source = status.dates.sources;
  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <section class="workspace-intro"><div><div class="eyebrow">PSX / TRADING WORKSPACE</div><h1>A clearer view of your market.</h1><p>Review your accounts, compare futures and keep imported data in one place.</p></div><div class="action-row"><a class="btn btn-secondary" href="/PSX-Dashboard-Comprehensive-Detail.pdf" target="_blank" rel="noopener noreferrer">Comprehensive Detail (PDF)</a><button class="btn btn-primary" onclick="switchView('import')">+ Import daily files</button></div></section>
    ${!status.dates.ok ? `<section class="notice card" role="alert"><h3>Date integrity needs attention</h3><p>${escapeHtml(status.dates.message)}</p><button class="btn btn-secondary" onclick="switchView('settings')">Review dates</button></section>` : ''}
    <div class="trust-strip"><span><b>Source</b> Imported end-of-day data</span><span><b>Cash as of</b> ${fmtDate(source.cash?.latest_date)}</span><span><b>Futures as of</b> ${fmtDate(source.futures?.latest_date)}</span><span><b>Cloud</b> ${escapeHtml(cloud.health)}</span></div>
    <div class="section-heading"><h2>Your accounts</h2><span>Current month within imported coverage · PKR · separate ledgers</span></div>
    <div class="grid-3 account-overview">
      ${overviewCombinedCardHtml13159(a,b,brokerRows13159(['91404','91269']))}
      ${[[a,'91404'],[b,'91269']].map(([acc,id])=>overviewAccountCardHtml(acc,id,brokerRows13159([id]))).join('')}
    </div>
    <div class="section-heading"><h2>Continue your analysis</h2><span>Detailed tools, without the clutter</span></div>
    <div class="workflow-grid">
      <section class="card workflow-card"><span class="eyebrow">01 / VOLUME</span><h3>Top 5 register</h3><p>${fmtInt(sys.top5.records)} ranked rows across ${fmtInt(sys.top5.tickers)} tickers. Latest ${fmtDate(sys.top5.max_date)}.</p><button class="btn btn-secondary" onclick="switchView('top5')">Explore volume →</button></section>
      <section class="card workflow-card"><span class="eyebrow">02 / FUTURES</span><h3>Compare cash &amp; futures</h3><p>Same-date basis and annualized spreads. Each worksheet keeps its own filters.</p><button class="btn btn-secondary" onclick="switchView('futures')">Compare futures →</button></section>
      <section class="card workflow-card"><span class="eyebrow">03 / TECHNICALS</span><h3>Research your next setup</h3><p>Core 36 watchlist, indicator history and rule-based scores—not win probabilities.</p><button class="btn btn-secondary" onclick="switchView('technical')">Open technicals →</button></section>
    </div>
    <section class="card utility-card"><div><h3>Keep your data dependable</h3><p>Integrity, reference reconciliation and cloud sync are separate checks. No blanket “100% reconciled” claim.</p></div><div class="action-row"><button class="btn btn-secondary" onclick="switchView('reconciliation')">Check data quality</button><button class="btn btn-secondary" onclick="switchView('settings')">Backups &amp; settings</button></div></section>
    <p class="workspace-note">Historical analysis only. This workspace does not supply live quotes or execute trades. Dates: 6 Sep 2019 · Times: Asia/Karachi.</p>`;
}

// ============================================================================
// 02. IMPORT AND UPDATE CENTER
// ============================================================================
// Emergency-only "Push Snapshot" button: hidden whenever auto-sync is healthy
// (every successful upload Commit pushes automatically). It reappears only if a
// push actually fails, or when GitHub sync is not configured yet (LOCAL mode).
function renderSyncButtons(cs) {
  if (['turso','postgres'].includes(cs.backend)) return `<span class="badge ${cs.health==='ACTIVE'?'badge-green':'badge-red'}">${escapeHtml(cs.health)}</span><button class="btn btn-secondary" onclick="reloadCloudData()">Refresh database views</button><a class="btn btn-secondary" href="https://console.aiven.io/" target="_blank" rel="noopener noreferrer">Database console</a>${cs.last_error?`<p class="neg">${escapeHtml(cs.last_error)}</p>`:''}`;
  return `<a class="btn btn-secondary" href="/api/cloud-sync/download-snapshot" download>Download current snapshot</a>
    <span class="badge ${cs.health==='ACTIVE'?'badge-green':'badge-amber'}">${escapeHtml(cs.health || 'UNKNOWN')}</span>
    ${cs.health!=='ACTIVE'?`<button class="btn btn-secondary" onclick="triggerCloudSyncNow()">Retry cloud save</button>`:''}
    ${cs.enabled?`<button class="btn btn-secondary" onclick="reloadCloudData()">Reload cloud data</button>`:''}
    ${cs.last_error?`<p class="neg">${escapeHtml(cs.last_error)}</p>`:''}
    ${cs.pending_local_changes?'<p class="neg">Local changes are not confirmed in the cloud. Download this snapshot before closing.</p>':''}`;
}

async function renderImportLegacy(container) {
  const ticket = beginViewRender(container);
  const hist = await apiGet("/api/imports/history", false);
  const cs = hist.cloud_sync || {};

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <div class="card card-hero">
      <div class="card-header">
        <div>
          <div class="card-title">Data storage &amp; cloud sync</div>
          <div class="card-subtitle">Status: <b class="${cs.health === "ACTIVE" ? "pos" : "warn"}">${cs.provider || "Local Mode"}</b>${cs.last_pull ? ` • Last pull: <span style="color:var(--text-muted);">${fmtDate(cs.last_pull)}</span>` : ""}${cs.last_push ? ` • Last verified cloud save: <span style="color:var(--text-muted);">${fmtDate(cs.last_push)}</span>` : ""}</div>
          ${cs.last_error ? `<div style="margin-top:6px;font-size:12px;color:var(--neg-red);background:rgba(244,63,94,0.08);border:1px solid rgba(244,63,94,0.35);border-radius:6px;padding:8px 10px;"><b>⚠ Sync Issue:</b> ${cs.last_error}</div>` : ""}
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          ${renderSyncButtons(cs)}
        </div>
      </div>
      <details class="secondary-note1312"><summary>Storage details</summary><div>
        <b>Where your uploaded data is saved:</b> ${['turso','postgres'].includes(cs.backend) ? 'Prices, account records, settings and audit records are committed directly to the remote database. Upload pieces and parsed staging are stored temporarily in the remote database so another Vercel worker can finish the import. Successful commit removes parsed staging; incomplete uploads expire after 24 hours and are swept during subsequent staging. Original source files are not permanently archived by this dashboard—keep your originals and independent backups. No full database is downloaded to Vercel or pushed to GitHub.' : 'Local SQLite mode: use an independent backup and verify the configured persistence provider.'}

      </div></details>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Manual File Upload &amp; Staging Center</div>
          <div class="card-subtitle">Supports single/multiple Ticker .TXT, TradeLog .TXT/.CSV/.XLSX, Cash/Futures OHLCV (2026.xlsx, 2026F.xlsx, INDEX.xlsx), Sherman broker statement .PDF, or .ZIP archives</div>
        </div>
      </div>

      <div class="dropzone" id="uploadDropzone"
        onclick="document.getElementById('fileUploadInput').click()"
        ondragenter="event.preventDefault();event.stopPropagation();this.classList.add('drag-active')"
        ondragover="event.preventDefault();event.stopPropagation();this.classList.add('drag-active')"
        ondragleave="event.preventDefault();event.stopPropagation();this.classList.remove('drag-active')"
        ondrop="event.preventDefault();event.stopPropagation();this.classList.remove('drag-active');handleStageFiles(event.dataTransfer.files)">
        <h3 style="margin-bottom:6px;color:var(--accent-blue);">Click to Select Files or Drag &amp; Drop Files Here</h3>
        <p style="color:var(--text-muted);font-size:12px;">
          Drag any <b>.txt, .csv, .xlsx, .xls, .zip, .pdf</b> file(s) directly onto this box, or click to browse • Files are staged and validated first before modifying your canonical database. Sherman “Client Detail” statement PDFs are parsed and validated here — a statement whose figures do not re-add is refused, never imported.
        </p>
        <input type="file" id="fileUploadInput" multiple accept=".txt,.csv,.xlsx,.xls,.zip,.pdf" style="display:none" onchange="handleStageFiles(this.files)" />
      </div>

      <div id="stagedPreviewArea"></div>
    </div>

    <div class="card">
      <div class="card-header">
        <div class="card-title">Import &amp; Update Audit History</div>
        <div class="card-subtitle">Complete transactional log of all historical migrations and incremental user imports</div>
        <div style="font-size:11.5px;color:var(--text-muted);margin-top:4px;">Delete removes a committed batch — and every row it inserted — but only within 48 hours of commit. It removes good rows too, so if only some rows are wrong, re-upload the corrected file instead: the trade-log sync keeps the good rows and removes just the missing ones.</div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th class="num">Batch ID</th>
              <th>Status</th>
              <th>File Name(s)</th>
              <th>Source Label</th>
              <th>Timestamp (PKT)</th>
              <th class="num">Files</th>
              <th class="num">Rows Read</th>
              <th class="num">New Records</th>
              <th class="num">Duplicates Ignored</th>
              <th class="num">Revisions</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${TableDisplay.newestFirst(hist.batches, b => b.committed_at || b.created_at).map((b) => `
              <tr>
                <td class="num">#${b.id} <span style="color:var(--text-muted);font-size:10.5px;">(${b.batch_uuid.slice(0, 8)})</span></td>
                <td><span class="badge ${b.status === "COMMITTED" ? "badge-green" : (b.status === "STAGED" ? "badge-amber" : "badge-red")}">${b.status}</span></td>
                <td style="max-width:230px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11px;" title="${(b.filenames || []).join(", ")}">
                  ${(b.filenames || []).slice(0, 2).join(", ") || "—"}${(b.filenames || []).length > 2 ? ` <span style="color:var(--accent-blue);">+${(b.filenames || []).length - 2} more</span>` : ""}
                </td>
                <td><b>${b.source_label}</b></td>
                <td>${fmtDate(b.committed_at || b.created_at || "")}</td>
                <td class="num">${b.files_count}</td>
                <td class="num">${fmtInt(b.rows_read)}</td>
                <td class="num pos">${fmtInt(b.new_records)}</td>
                <td class="num">${fmtInt(b.duplicates_ignored)}</td>
                <td class="num">${fmtInt(b.revisions_count)}</td>
                <td style="white-space:nowrap;">
                  ${b.status === "STAGED" ? `
                    ${b.staged_resumable ? `<button class="btn btn-success" style="padding:3px 8px;font-size:10.5px;" onclick="resumeStagedBatch('${b.batch_uuid}')" title="Commit this staged batch into the database">✓ Commit Now</button> ` : `<span style="color:var(--warn-amber);font-size:10.5px;" title="The temporary staging files for this batch no longer exist on the running server (cold restart). Please Discard and re-upload the file.">⚠ Expired</span> `}
                    <button class="btn btn-secondary" style="padding:3px 8px;font-size:10.5px;" onclick="discardStagedBatch('${b.batch_uuid}')" title="Remove this uncommitted staged entry from the audit list">✕ Discard</button>
                  ` : ""}
                  ${b.status === "COMMITTED" ? `<span style="color:var(--pos-green);font-size:10.5px;" title="Canonical data — protected">✓ Safe</span> <button class="btn btn-secondary" style="padding:3px 8px;font-size:10.5px;color:var(--neg-red);" onclick="deleteCommittedBatch('${b.batch_uuid}', ${b.id})" title="Delete this committed batch and every row it inserted (only within 48 hours of commit)">🗑 Delete</button>` : ""}
                  ${b.status === "DELETED" ? `<span style="color:var(--text-muted);font-size:10.5px;" title="Batch deleted — the rows it inserted were removed">Deleted</span>` : ""}
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

function fmtBytes(n) {
  if (!isFinite(n)) return "—";
  const units = ["B", "KB", "MB", "GB"];
  let v = n, i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i++; }
  return `${v.toFixed(v >= 10 || i === 0 ? 0 : 1)} ${units[i]}`;
}

function _newUploadId() {
  if (window.crypto && window.crypto.randomUUID) return window.crypto.randomUUID();
  return `u-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`.replace(/[^a-zA-Z0-9-]/g, "").padEnd(12, "x");
}

async function _uploadOneChunk(file, uid, idx, total) {
  const CHUNK = 3 * 1024 * 1024;
  const blob = file.slice(idx * CHUNK, (idx + 1) * CHUNK);
  const url = `/api/imports/upload-chunk?upload_id=${encodeURIComponent(uid)}&name=${encodeURIComponent(file.name)}&idx=${idx}&total=${total}`;
  const res = await fetch(url, { method: "POST", body: blob });
  if (!res.ok) {
    let detail = `Chunk upload failed (HTTP ${res.status})`;
    try { const ej = await res.json(); if (ej.detail) detail = ej.detail; } catch (_) {}
    let e = new Error(`Uploading "${file.name}" — ${detail}`);
    e.fatal = true;
    throw e;
  }
}

async function uploadFilesChunked(filesArr, previewEl) {
  const CHUNK = 3 * 1024 * 1024;
  const uploads = [];
  let totalChunks = 0;
  const filesInfo = filesArr.map((f) => {
    const plan = { file: f, uid: _newUploadId(), total: Math.max(1, Math.ceil(f.size / CHUNK)) };
    totalChunks += plan.total;
    uploads.push({ upload_id: plan.uid, name: f.name, total_chunks: plan.total });
    return plan;
  });
  let sent = 0;
  const MAX_ROUNDS = 3;
  for (let round = 0; round < MAX_ROUNDS; round++) {
    let missingOnly = null;
    if (round > 0) {
      // Ask the server which pieces it is still missing (covers instance switches).
      const chk = await fetch("/api/imports/stage-chunked", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ uploads }),
      });
      if (chk.ok) return await chk.json();
      if (chk.status === 409) {
        try {
          const ej = await chk.json();
          const det = ej.detail || {};
          missingOnly = {};
          for (const u of det.uploads || []) for (const ix of u.missing || []) missingOnly[`${u.upload_id}:${ix}`] = true;
        } catch (_) {}
      } else {
        let detail = `Staging failed (HTTP ${chk.status})`;
        try { const ej = await chk.json(); detail = typeof ej.detail === "string" ? ej.detail : JSON.stringify(ej.detail); } catch (_) {}
        throw new Error(detail);
      }
    }
    for (const plan of filesInfo) {
      for (let i = 0; i < plan.total; i++) {
        const key = `${plan.uid}:${i}`;
        if (missingOnly && !missingOnly[key]) continue;
        sent += 1;
        previewEl.innerHTML = `<div class="skeleton-card">Uploading <b>${plan.file.name}</b> piece ${i + 1}/${plan.total} (${sent} sent)...<div style="margin-top:6px;font-size:11px;color:var(--text-muted);">Large files are automatically split into safe ~3 MB pieces for Vercel to stay below the request size limit.</div></div>`;
        await _uploadOneChunk(plan.file, plan.uid, i, plan.total);
      }
    }
  }
  // Final assembly attempt
  const res = await fetch("/api/imports/stage-chunked", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ uploads }),
  });
  if (!res.ok) {
    let detail = `Staging failed (HTTP ${res.status})`;
    try { const ej = await res.json(); detail = typeof ej.detail === "string" ? ej.detail : JSON.stringify(ej.detail); } catch (_) {}
    throw new Error(detail);
  }
  return await res.json();
}

async function handleStageFiles(fileList) {
  if (!fileList || fileList.length === 0) return;
  const previewEl = document.getElementById("stagedPreviewArea");
  const filesArr = [...fileList];
  const totalBytes = filesArr.reduce((s, f) => s + f.size, 0);
  previewEl.innerHTML = `<div class="skeleton-card">Analyzing and staging ${filesArr.length} file(s) (${fmtBytes(totalBytes)})...</div>`;
  // Pause the 5-minute cloud refresh while an upload is in flight (v1.3.73):
  // a refresh mid-upload used to interrupt big chunked files.
  state.uploadInFlight = true;

  try {
    let manifest;
    // Vercel rejects any single request body over ~4.5 MB. Whenever any file is
    // near that limit, slice EVERY file into small pieces and upload chunk-by-chunk;
    // the server reassembles them and produces the exact same staged manifest.
    const needsChunking = filesArr.some((f) => f.size > 3 * 1024 * 1024);
    if (needsChunking) {
      manifest = await uploadFilesChunked(filesArr, previewEl);
    } else {
      const fd = new FormData();
      for (const f of filesArr) fd.append("files", f);
      const res = await fetch("/api/imports/stage", { method: "POST", body: fd });
      if (!res.ok) {
        let detail = `Staging failed (HTTP ${res.status} ${res.statusText || ""})`;
        try { const ej = await res.json(); if (ej.detail) detail = ej.detail; } catch (_) {}
        throw new Error(detail.trim());
      }
      manifest = await res.json();
    }
    state.stagedBatch = manifest;
    const skippedFiles = manifest.files.filter(f => !f.rows_accepted);
    const hasImportableRows = manifest.rows_accepted > 0;
    const errorIssues = (manifest.issues || []).filter(i => i.severity === 'ERROR');

    // Auto-commit (v1.3.73): a clean staging commits on its own — no asking.
    // Errors, any file with zero accepted rows, or a staging that would REMOVE
    // rows (trade-log sync) still stop here so the user can review the preview
    // instead of committing blind.
    if (hasImportableRows && errorIssues.length === 0 && skippedFiles.length === 0 && (manifest.rows_to_remove || 0) === 0) {
      previewEl.innerHTML = `<div class="skeleton-card">Staging clean — committing automatically…</div>`;
      await commitStagedBatch(manifest.batch_uuid);
      return;
    }

    previewEl.innerHTML = `
      <div class="card card-hero">
        <div class="card-header">
          <div>
            <div class="card-title" style="color:var(--accent-blue);">Staged Import Preview — ${!hasImportableRows ? 'No Importable Rows' : skippedFiles.length ? 'Review Skipped Files' : 'Ready to Commit'}</div>
            <div class="card-subtitle">Batch UUID: ${manifest.batch_uuid} • ${manifest.files_count} file(s) analyzed</div>
          </div>
          <button class="btn btn-success" ${hasImportableRows ? '' : 'disabled'} onclick="commitStagedBatch('${manifest.batch_uuid}')">
            ✓ Import and Update Canonical Database
          </button>
        </div>

        ${skippedFiles.length ? `<div class="notice" role="alert"><b>Not imported: ${skippedFiles.map(f => escapeHtml(f.filename)).join(', ')}</b><p>These files have zero accepted rows. They are not duplicates and will not be added by clicking Import. Review the format or parser issues below.</p></div>` : ''}
        ${manifest.files.filter(f => f.broker_statement).map(f => { const b = f.broker_statement; return `<div class="card"><div class="card-title">Broker statement — ${escapeHtml(b.account_name || b.account_id)} · ${fmtDate(b.statement_date)} · ${b.action}</div><p>Ledger Total (statement Total as printed): <b>Rs ${fmtNum(Math.abs(b.ledger_total))} ${escapeHtml(b.ledger_total_side)}</b> · Holdings: ${fmtInt(b.holdings_count)} symbols, ${fmtInt(b.holdings_qty)} shares · Futures: ${fmtInt(b.futures_count)} contracts · Net worth: ${fmtNum(b.net_worth)} · Profit withheld: ${fmtNum(b.withheld)} · Withdrawals: ${fmtInt(b.withdrawals_count)} (Rs ${fmtNum(b.withdrawals_total)})</p>${b.action === 'REVISION' ? '<p>Re-upload of an existing statement date — committing replaces the stored figures for that date.</p>' : b.action === 'DUPLICATE' ? '<p>Identical to the statement already on file — committing adds nothing.</p>' : ''}</div>`; }).join('')}
        ${(manifest.rows_to_remove || 0) > 0 ? `<div class="notice" role="alert"><b>Re-upload will remove ${fmtInt(manifest.rows_to_remove)} row(s) missing from this file.</b><p>The trade-log sync treats a re-uploaded file as the complete set for the days it covers: rows stored for those days but missing from this file are removed on commit. Check the per-file counts below before importing.</p></div>` : ''}

        <div class="grid-4">
          <div class="kpi-box"><div class="kpi-label">Rows Read</div><div class="kpi-value">${fmtInt(manifest.rows_read)}</div></div>
          <div class="kpi-box"><div class="kpi-label">New Canonical Records</div><div class="kpi-value pos">${fmtInt(manifest.new_records)}</div></div>
          <div class="kpi-box"><div class="kpi-label">Exact Duplicates Ignored</div><div class="kpi-value">${fmtInt(manifest.duplicates_ignored)}</div></div>
          <div class="kpi-box"><div class="kpi-label">Source Revisions Detected</div><div class="kpi-value">${fmtInt(manifest.revisions_count)}</div></div>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Filename</th>
                <th>Detected Schema</th>
                <th>Module</th>
                <th>Dates Detected</th>
                <th>Accounts</th>
                <th class="num">Rows Read</th>
                <th class="num">New</th>
                <th class="num">Duplicates</th>
                <th class="num">Revisions</th>
                <th class="num">To Remove</th>
              </tr>
            </thead>
            <tbody>
              ${manifest.files.map((f) => `
                <tr>
                  <td><b>${f.filename}</b></td>
                  <td><span class="badge ${f.rows_accepted ? 'badge-blue' : 'badge-amber'}">${f.file_type}${f.rows_accepted ? '' : ' — SKIPPED'}</span>
                    ${(f.issues || []).filter(i => i.issue_type === 'UNRECOGNIZED_SCHEMA' || i.severity === 'ERROR').map(i => `<div class="neg">${escapeHtml(i.message)}</div>`).join('')}</td>
                  <td>${f.module}</td>
                  <td>${(f.detected_dates || []).join(" → ") || "—"}</td>
                  <td>${(f.detected_accounts || []).join(", ") || "—"}</td>
                  <td class="num">${fmtInt(f.rows_read)}</td>
                  <td class="num pos">${fmtInt(f.new_records)}</td>
                  <td class="num">${fmtInt(f.duplicates_ignored)}</td>
                  <td class="num">${fmtInt(f.revisions_count)}</td>
                  <td class="num neg">${fmtInt(f.rows_to_remove || 0)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } catch (err) {
    previewEl.innerHTML = `<div class="card neg">Failed to stage files: ${err.message}</div>`;
  } finally {
    state.uploadInFlight = false;
  }
}

async function commitStagedBatch(batchUuid) {
  if (state.commitInFlight) return;
  state.commitInFlight = true;
  const buttons = [...document.querySelectorAll('button')].filter(b => (b.getAttribute('onclick') || '').includes('commitStagedBatch'));
  buttons.forEach(b => {b.disabled = true; b.dataset.originalLabel = b.textContent; b.textContent = 'Importing & verifying cloud save…';});
  const started = performance.now();
  try {
    const res = await fetch("/api/imports/commit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ batch_uuid: batchUuid, allow_revisions: true }),
    });
    if (!res.ok) {
      let detail = `Commit failed (HTTP ${res.status})`;
      try { const ej = await res.json(); if (ej.detail) detail = ej.detail; } catch (_) {}
      throw new Error(detail);
    }
    const committed = await res.json();
    state.stagedBatch = null;
    clearClientCache();
    const removedNote = (committed.rows_removed || 0) > 0 ? ` ${committed.rows_removed} stale row(s) removed by the re-uploaded trade log.` : '';
    let note;
    if (['turso','postgres'].includes(committed.cloud_sync?.backend) && committed.cloud_sync.saved) {
      note = 'Saved directly to the remote database. No GitHub snapshot upload is needed.';
    } else if (committed.cloud_sync && committed.cloud_sync.pushed) {
      note = ` & auto-pushed to GitHub (${committed.cloud_sync.commit_sha.slice(0, 7)})! Cloud save confirmed; already-open workers must reload cloud data before editing.`;
    } else if (committed.cloud_sync && committed.cloud_sync.error) {
      note = `.\n⚠ GitHub push FAILED: ${committed.cloud_sync.error}\nCloud save is NOT confirmed. Local data on Vercel is temporary. Download the snapshot now and retry after fixing the issue.`;
    } else if (committed.status === "ALREADY_COMMITTED") {
      note = `Batch already committed earlier — no records were added again.`;
    } else {
      note = `.\nCommitted and saved to the active database on this app instance.`;
    }
    showToast(
      `${committed.status === "ALREADY_COMMITTED" ? "Import already completed" : `Import & Update Complete: ${committed.new_records} new records added, ${committed.duplicates_ignored} duplicates safely skipped`}.${removedNote} ${committed.verified_date_repairs || 0} source-verified date repairs. ${note} (${((performance.now()-started)/1000).toFixed(1)}s)`, Boolean(committed.cloud_sync && !committed.cloud_sync.pushed && !committed.cloud_sync.saved)
    );
    await renderImportCenter(document.getElementById("viewContainer"));
  } catch (err) {
    showToast(`Commit error: ${err.message}`, true);
  } finally {
    state.commitInFlight = false;
    buttons.forEach(b => {b.disabled = false; b.textContent = b.dataset.originalLabel;});
  }
}

async function resumeStagedBatch(batchUuid) {
  await commitStagedBatch(batchUuid);
}

async function discardStagedBatch(batchUuid) {
  try {
    const res = await fetch("/api/imports/discard", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ batch_uuid: batchUuid, allow_revisions: true }),
    });
    if (!res.ok) {
      let detail = `Discard failed (HTTP ${res.status})`;
      try { const ej = await res.json(); if (ej.detail) detail = ej.detail; } catch (_) {}
      throw new Error(detail);
    }
    clearClientCache();
    state.stagedBatch = null;
    showToast(`Staged batch ${batchUuid.slice(0, 8)} discarded from the audit list (no data was added). You can safely re-upload the source files.`);
    await renderImportCenter(document.getElementById("viewContainer"));
  } catch (err) {
    showToast(`Discard error: ${err.message}`, true);
  }
}

async function deleteCommittedBatch(batchUuid, batchId) {
  // Step 1: preview — the server counts exactly what would be removed.
  let prev;
  try {
    const res = await fetch("/api/imports/delete-batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ batch_uuid: batchUuid, confirm: false }),
    });
    if (!res.ok) {
      let detail = `Delete check failed (HTTP ${res.status})`;
      try { const ej = await res.json(); if (ej.detail) detail = ej.detail; } catch (_) {}
      throw new Error(detail);
    }
    prev = await res.json();
  } catch (err) {
    showToast(`Delete error: ${err.message}`, true);
    return;
  }
  // Step 2: confirm with the exact counts in front of the user.
  const lines = Object.entries(prev.counts || {}).map(([t, n]) => `• ${t}: ${fmtInt(n)} row(s)`).join("\n");
  const ok = confirm(`Delete batch #${batchId}?\n\nThis permanently removes every row this batch inserted:\n${lines}\nTotal: ${fmtInt(prev.total_rows)} row(s).\n\n${prev.warning || ""}\n\nThis cannot be undone.`);
  if (!ok) return;
  // Step 3: execute.
  try {
    const res = await fetch("/api/imports/delete-batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ batch_uuid: batchUuid, confirm: true }),
    });
    if (!res.ok) {
      let detail = `Delete failed (HTTP ${res.status})`;
      try { const ej = await res.json(); if (ej.detail) detail = ej.detail; } catch (_) {}
      throw new Error(detail);
    }
    const deleted = await res.json();
    clearClientCache();
    showToast(`Batch #${batchId} deleted: ${fmtInt(deleted.deleted_total_rows)} row(s) removed (${Object.entries(deleted.deleted_rows || {}).map(([t, n]) => `${t} ${fmtInt(n)}`).join(", ")}).`);
    await renderImportCenter(document.getElementById("viewContainer"));
  } catch (err) {
    showToast(`Delete error: ${err.message}`, true);
  }
}

// ============================================================================
// 03. MODULE A: TOP 5 VOLUME & RATE REGISTER
// ============================================================================
async function renderTop5View(container) {
  const ticket = beginViewRender(container);
  const f = state.top5Filter;

  async function fetchRegisterPass() {
    const qs = new URLSearchParams();
    if (f.ticker && f.ticker !== "ALL") qs.set("ticker", f.ticker);
    if (f.start_date) qs.set("start_date", f.start_date);
    if (f.end_date_manual && f.end_date) qs.set("end_date", f.end_date);
    if (f.search) qs.set("search", f.search);
    return apiGet(`/api/top5/register?${qs.toString()}`, false);
  }

  // Always fetch FRESH data (never stale cache) — new imports appear instantly
  // when switching from the Import Center to this view, without a page refresh.
  let data = await fetchRegisterPass();
  const latestAvailable = data.latest_date;

  // The "To Date" filter auto-points to the newest date in the database
  // (e.g. if 19-Oct data was just imported, To Date instantly becomes 19-Oct),
  // unless the user deliberately pinned a custom end date.
  if (!f.end_date_manual && latestAvailable && f.end_date !== latestAvailable) {
    f.end_date = latestAvailable;
  }

  const trendTicker = f.ticker && f.ticker !== "ALL" ? f.ticker : "ATRL";
  const trendData = await apiGet(`/api/top5/trend/${trendTicker}`);
  const accumulated = await apiGet(`/api/top5/accumulated/${trendTicker}?start_date=2026-08-12`);

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <div class="filter-bar">
      <div class="filter-group">
        <label for="top5TickerSelect">Ticker:</label>
        <select id="top5TickerSelect" onchange="updateTop5Filter()">
          <option value="ALL" ${f.ticker === "ALL" ? "selected" : ""}>ALL 23 TICKERS</option>
          ${data.available_tickers.map((t) => `<option value="${t}" ${f.ticker === t ? "selected" : ""}>${t}</option>`).join("")}
        </select>
      </div>
      <div class="filter-group">
        <label>From Date:</label>
        <input type="date" id="top5StartInput" value="${f.start_date}" onchange="updateTop5Filter()" />
      </div>
      <div class="filter-group">
        <label>To Date:</label>
        <input type="date" id="top5EndInput" value="${f.end_date}" onchange="state.top5Filter.end_date_manual=true;updateTop5Filter()" />
        <span class="badge ${f.end_date_manual ? "badge-amber" : "badge-green"}" style="font-size:10px;" title="Latest date available in the database: ${latestAvailable}.${f.end_date_manual ? " You pinned a custom end date — click Reset to return to automatic latest-date tracking." : " Auto-tracking the latest available date."}">
          ${f.end_date_manual ? `Pinned (latest: ${fmtDate(latestAvailable)})` : `Auto → Latest: ${fmtDate(latestAvailable)}`}
        </span>
        ${f.end_date_manual ? `<button class="btn btn-secondary" style="padding:3px 8px;font-size:10.5px;" title="Return To Date to the latest available data (${latestAvailable})" onclick="resetTop5EndToLatest()">↺ Reset to Latest</button>` : ""}
      </div>
      <div class="filter-group">
        <label>Search:</label>
        <input type="text" id="top5SearchInput" placeholder="Ticker or date..." value="${f.search}" oninput="scheduleTop5Search(this.value)" />
      </div>
      <div style="margin-left:auto;display:flex;gap:8px;">
        <a class="btn btn-primary" href="/api/exports/generate/top5_xlsx" download>⬇ Export Top 5 Workbook (.xlsx)</a>
        <a class="btn btn-secondary" href="/api/exports/generate/csv_top5" download>CSV</a>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">${trendData.ticker} — Top 5 Volume &amp; Rank-1 Rate Trend (${trendData.trading_days} Trading Sessions)</div>
          <div class="card-subtitle">Chronological progression across imported trading dates • Latest available data: ${latestAvailable ? fmtDate(latestAvailable) : "N/A"}</div>
        </div>
      </div>
      ${renderTop5SvgChart(trendData.trend)}
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">${trendData.ticker} — Top 5 Volumes &amp; Accumulated Rates (12 Aug 2026 to date)</div>
          <div class="card-subtitle">Left: the five largest single top-5 volumes. Right: the same rate on different dates accumulated together — top 5 rates by total shares traded at that rate.</div>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:16px;">
        <div>
          <h4 style="margin:4px 0 8px;">Top 5 Single Volumes</h4>
          <table class="data-table"><thead><tr><th class="num">Rank</th><th class="num">Rate</th><th class="num">Volume</th><th>Date</th></tr></thead>
          <tbody>${(accumulated.top_singles||[]).map((r,i)=>`<tr><td class="num"><b>${i+1}</b></td><td class="num">${fmtNum(r.rate)}</td><td class="num">${fmtInt(r.volume)}</td><td>${fmtDate(r.trade_date)}</td></tr>`).join("") || '<tr><td colspan="4">No records from 12 Aug 2026.</td></tr>'}</tbody></table>
        </div>
        <div>
          <h4 style="margin:4px 0 8px;">Top 5 Accumulated Rates</h4>
          <table class="data-table"><thead><tr><th class="num">Rank</th><th class="num">Rate</th><th class="num">Accumulated Volume</th><th class="num">Days</th></tr></thead>
          <tbody>${(accumulated.top_accumulated||[]).map((r,i)=>`<tr><td class="num"><b>${i+1}</b></td><td class="num">${fmtNum(r.rate)}</td><td class="num">${fmtInt(r.total_volume)}</td><td class="num">${fmtInt(r.days)}</td></tr>`).join("") || '<tr><td colspan="4">No records from 12 Aug 2026.</td></tr>'}</tbody></table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Top 5 Volume &amp; Rate Register Blocks (${data.blocks_count} Ticker-Date Blocks • ${data.total_rows} ${plural1339(data.total_rows,'row')})</div>
          <div class="card-subtitle">Latest trading date first • Displayed dates: 6 Sep 2019 • Visible Columns: Rank, Rate, Volume, Trades (Sorted by Volume Descending)</div>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,350px),1fr));gap:14px;">
        ${TableDisplay.newestFirst(data.date_blocks, b => b.trade_date).slice(0, 60).map(renderTop5Block1344).join("")}
      </div>
    </div>
  `;
}

function renderTop5Block1344(blk) {
  return `<div class="top5-register-block1344" style="background:var(--bg-card-alt);border:1px solid var(--border-color);border-radius:8px;padding:12px;">
    <div style="font-weight:700;color:var(--accent-blue);margin-bottom:8px;font-size:13px;">${escapeHtml(blk.title)}</div>
    <table class="data-table"><thead><tr><th class="num">Rank</th><th class="num">Rate</th><th class="num">Volume</th><th class="num">Trades</th></tr></thead><tbody>
    ${blk.rows.map(r=>{const pct=blk.max_volume>0?Math.max(0,Math.min(92,Math.round((r.volume/blk.max_volume)*92))):0;return `<tr><td class="num"><b>${fmtInt(r.rank)}</b></td><td class="num">${fmtNum(r.rate)}</td><td class="num vol-bar-cell"><div class="vol-bar-fill" style="width:${pct}%"></div><span class="vol-bar-text">${fmtInt(r.volume)}</span></td><td class="num">${fmtInt(r.trades)}</td></tr>`}).join('')}
    </tbody></table></div>`;
}

function updateTop5Filter() {
  state.top5Filter.ticker = document.getElementById("top5TickerSelect").value;
  if (state.top5Filter.ticker && state.top5Filter.ticker !== "ALL") {
    recordSymbolSearch(state.top5Filter.ticker);
  }
  state.top5Filter.start_date = document.getElementById("top5StartInput").value;
  state.top5Filter.end_date = document.getElementById("top5EndInput").value;
  const srchEl = document.getElementById("top5SearchInput");
  if (srchEl) state.top5Filter.search = srchEl.value;
  renderTop5View(document.getElementById("viewContainer"));
}

function resetTop5EndToLatest() {
  state.top5Filter.end_date_manual = false;
  renderTop5View(document.getElementById("viewContainer"));
}

// Debounce free-text typing so the app NEVER auto-submits in the middle of a word.
// The table only refreshes after the user pauses, and keyboard focus is restored.
let top5SearchTimer = null;
function scheduleTop5Search(val) {
  state.top5Filter.search = val;
  clearTimeout(top5SearchTimer);
  top5SearchTimer = setTimeout(async () => {
    const typedValue = val;
    await renderTop5View(document.getElementById("viewContainer"));
    const el = document.getElementById("top5SearchInput");
    if (el && el.value === typedValue) {
      el.focus();
      el.setSelectionRange(el.value.length, el.value.length);
    }
  }, 700);
}

function renderTop5SvgChart(trend) {
  if (!trend || trend.length === 0) return `<p>No trend data available.</p>`;
  const w = 860, h = 190, padL = 55, padR = 55, padT = 20, padB = 30;
  const maxVol = Math.max(...trend.map((d) => d.top5_total_volume), 1);
  const rates = trend.map((d) => d.rank1_rate).filter((v) => v != null);
  const minRate = Math.min(...rates, 0) * 0.98;
  const maxRate = Math.max(...rates, 1) * 1.02;

  const plotW = w - padL - padR;
  const plotH = h - padT - padB;
  const stepX = trend.length > 1 ? plotW / (trend.length - 1) : plotW;

  const bars = trend.map((d, i) => {
    const x = padL + i * stepX;
    const bh = (d.top5_total_volume / maxVol) * plotH;
    const y = padT + plotH - bh;
    return `<rect class="top5-mark1329" tabindex="0" role="img" x="${x - 4}" y="${y}" width="8" height="${bh}" fill="rgba(56,189,248,0.35)" rx="2"><title>${escapeHtml(fmtDate(d.trade_date))}: Top 5 volume ${fmtInt(d.top5_total_volume)} ${plural1339(d.top5_total_volume,'share')} · Rank 1 rate ${fmtNum(d.rank1_rate)} PKR</title></rect>`;
  }).join("");

  const pts = trend.map((d, i) => {
    const x = padL + i * stepX;
    const y = padT + plotH - ((d.rank1_rate - minRate) / (maxRate - minRate || 1)) * plotH;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");

  return `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%;height:190px;background:#070c18;border-radius:7px;border:1px solid var(--border-color);">
      ${bars}
      <polyline fill="none" stroke="#03D815" stroke-width="2.2" points="${pts}" />
      <text x="${padL}" y="14" fill="#38bdf8" font-size="10">Bars: Top 5 Total Volume (Max ${fmtInt(maxVol)})</text>
      <text x="${w - 230}" y="14" fill="#03D815" font-size="10">Line: Rank 1 Rate (${fmtNum(minRate)} – ${fmtNum(maxRate)} PKR)</text>
      <text x="${padL}" y="${h - 8}" fill="#94a3b8" font-size="10">${fmtDate(trend[0].trade_date)}</text>
      <text x="${w - padR - 55}" y="${h - 8}" fill="#94a3b8" font-size="10">${fmtDate(trend[trend.length - 1].trade_date)}</text>
    </svg>
  `;
}

// ============================================================================
// 04 & 05. MODULE B: ACCOUNT 91404 & ACCOUNT 91269 PERFORMANCE
// ============================================================================

// Basis Change (v1.3.166; moved inside Broker Statement v1.3.168,
// before Daily History): Difference = futures close - ready close for
// the held contract. Answer column = today difference minus yesterday
// difference; Amount = answer x quantity. Difference kam (change < 0)
// green #03D815, zyada (change > 0) red #F63131. Table carries
// basis-change13167 so generic sign colouring cannot invert the rule.
async function basisChangeFill13168(accountId) {
  const slot = document.getElementById(`basisChange13168-${accountId}`);
  if (!slot) return;
  const bc = await apiGet(`/api/accounts/${accountId}/basis-change`, false).catch(() => null);
  const slotNow = document.getElementById(`basisChange13168-${accountId}`);
  if (!slotNow) return;
  if (!bc || !bc.rows || !bc.rows.length) {
    slotNow.innerHTML = `<section class="card"><div class="card-header"><div class="card-title">Basis Change — Ready-Future Difference Change</div></div><p class="muted">N/A — no holdings or market data available yet.</p></section>`;
    return;
  }
  const signed = v => v == null ? "N/A" : (v > 0 ? "+" : "") + fmtNum(v);
  const colour = v => v == null || v === 0 ? "" : (v < 0 ? "pos" : "neg");
  const rowsHtml = bc.rows.map(r => `<tr><td><b>${escapeHtml(r.symbol || "N/A")}</b></td><td class="num">${r.quantity == null ? "N/A" : fmtInt(r.quantity)}</td><td class="num ${colour(r.difference_change)}"><b>${signed(r.difference_change)}</b></td><td class="num ${colour(r.amount)}"><b>${signed(r.amount)}</b></td></tr>`).join("");
  slotNow.innerHTML = `<section class="card"><div class="card-header"><div class="card-title">Basis Change — Ready-Future Difference Change</div><span>${fmtDate(bc.today)} vs ${fmtDate(bc.yesterday)}</span></div><div class="table-wrap" tabindex="0" role="region" aria-label="Ready-future difference change"><table class="data-table basis-change13167"><thead><tr><th>Symbol</th><th class="num">Quantity</th><th class="num">Difference Change (Rs/share)</th><th class="num">Amount (Rs)</th></tr></thead><tbody>${rowsHtml}<tr class="total-row"><td><b>Total</b></td><td class="num"></td><td class="num"></td><td class="num ${colour(bc.total_amount)}"><b>${signed(bc.total_amount)}</b></td></tr></tbody></table></div><p class="muted">Difference = futures close − ready close (held contract). Difference Change = ${fmtDate(bc.today)} difference − ${fmtDate(bc.yesterday)} difference. Amount = Difference Change × Quantity. Green = difference decreased, red = difference increased. Holdings from Sherman statement ${fmtDate(bc.statement_date)}.</p></section>`;
}

async function renderAccountView(container, accountId) {
  const ticket = beginViewRender(container);
  const selDate = state.accDateManual[accountId] ? state.accSelectedDate[accountId] : null;
  const qs = selDate ? `?selected_date=${encodeURIComponent(selDate)}` : "";
  const rep = await apiGet(`/api/accounts/${accountId}${qs}`);
  const activeTab = (state.accTab[accountId] && state.accTab[accountId] !== "basis_change") ? state.accTab[accountId] : "broker_statement"; // v1.3.168: Basis Change tab removed, table moved into Broker Statement
  state.accSelectedDate[accountId] = rep.selected_date;

  const tDates = TableDisplay.newestFirst(rep.trading_dates || rep.available_dates);
  if (!tDates.length) {
    if (!currentViewRender(container, ticket)) return;
    container.innerHTML = `<section class="card"><h3>Account ${escapeHtml(accountId)}</h3><p>No trading records have been imported for this account yet. The other account remains separate.</p><p>Import your source files or restore a verified backup to begin.</p><button class="btn btn-primary" onclick="switchView('import')">Import account files</button></section>`;
    return;
  }
  const tabs = [
    ["broker_statement", "Broker Statement"],
    ["dashboard", "Dashboard"],
    ["daily_summary", `Daily Summary (${tDates.length}d)`],
    ["daily_detail", `Daily Detail (${fmtDate(rep.selected_date)})`],
    ["mtd_qtd_ytd", "MTD / QTD / YTD"],
    ["weekly_summary", "Weekly Summary"],
    ["monthly_yearly", "Monthly & Yearly Summary"],
    ["symbol_perf", `Symbol Performance (${rep.symbol_performance.length})`],
    ["trade_log", `Trade Log (${rep.trade_log.length})`],
    ["data_checks", "Data Checks & Audit"],
  ];

  let bodyHtml = "";
  if (activeTab === "dashboard") {
    const d = rep.dashboard;
    bodyHtml = `
      <div class="grid-4">
        <div class="kpi-box"><div class="kpi-label">YTD Buy Value (PKR)</div><div class="kpi-value">${fmtNum(d.ytd?.buy_value)}</div><div class="kpi-sub">Shares: ${fmtInt(d.ytd?.buy_qty)}</div></div>
        <div class="kpi-box"><div class="kpi-label">YTD Sell Value (PKR)</div><div class="kpi-value">${fmtNum(d.ytd?.sell_value)}</div><div class="kpi-sub">Shares: ${fmtInt(d.ytd?.sell_qty)}</div></div>
        <div class="kpi-box"><div class="kpi-label">YTD Total Charges (Comm + SST)</div><div class="kpi-value">${fmtNum(d.ytd?.total_charges)}</div><div class="kpi-sub">Comm: ${fmtNum(d.ytd?.commission_amount)} | SST: ${fmtNum(d.ytd?.sst_amount)}</div></div>
        <div class="kpi-box"><div class="kpi-label">YTD Net P&amp;L (PKR)</div><div class="kpi-value ${pnlClass(d.ytd?.net_pnl)}">${fmtNum(d.ytd?.net_pnl)}</div><div class="kpi-sub">Return on Buy: ${fmtPct(d.ytd?.return_on_buy)}</div></div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header"><div class="card-title">Latest Trading Day (${d.latest_trading_day})</div></div>
          <table class="data-table">
            <tbody>
              <tr><td><b>Buy Value (PKR)</b></td><td class="num">${fmtNum(d.latest_day?.buy_value)}</td></tr>
              <tr><td><b>Sell Value (PKR)</b></td><td class="num">${fmtNum(d.latest_day?.sell_value)}</td></tr>
              <tr><td><b>Gross P&amp;L (PKR)</b></td><td class="num ${pnlClass(d.latest_day?.gross_pnl)}">${fmtNum(d.latest_day?.gross_pnl)}</td></tr>
              <tr><td><b>Commission (PKR)</b></td><td class="num">${fmtNum(d.latest_day?.commission_amount)}</td></tr>
              <tr><td><b>SST (PKR)</b></td><td class="num">${fmtNum(d.latest_day?.sst_amount)}</td></tr>
              <tr><td><b>Total Charges (PKR)</b></td><td class="num">${fmtNum(d.latest_day?.total_charges)}</td></tr>
              <tr><td><b>Net P&amp;L (PKR)</b></td><td class="num ${pnlClass(d.latest_day?.net_pnl)}">${fmtNum(d.latest_day?.net_pnl)}</td></tr>
              <tr><td><b>Return on Buy</b></td><td class="num ${pnlClass(d.latest_day?.return_on_buy)}">${fmtPct(d.latest_day?.return_on_buy)}</td></tr>
            </tbody>
          </table>
        </div>

        <div class="card">
          <div class="card-header"><div class="card-title">MTD / QTD / YTD &amp; Best/Worst Symbols</div></div>
          <table class="data-table" style="margin-bottom:14px;">
            <thead><tr><th>Period</th><th class="num">Gross P&amp;L</th><th class="num">Total Charges</th><th class="num">Net P&amp;L (PKR)</th><th class="num">Return on Buy</th></tr></thead>
            <tbody>
              <tr><td><b>MTD</b></td><td class="num">${fmtNum(d.mtd?.gross_pnl)}</td><td class="num">${fmtNum(d.mtd?.total_charges)}</td><td class="num ${pnlClass(d.mtd?.net_pnl)}">${fmtNum(d.mtd?.net_pnl)}</td><td class="num">${fmtPct(d.mtd?.return_on_buy)}</td></tr>
              <tr><td><b>QTD</b></td><td class="num">${fmtNum(d.qtd?.gross_pnl)}</td><td class="num">${fmtNum(d.qtd?.total_charges)}</td><td class="num ${pnlClass(d.qtd?.net_pnl)}">${fmtNum(d.qtd?.net_pnl)}</td><td class="num">${fmtPct(d.qtd?.return_on_buy)}</td></tr>
              <tr><td><b>YTD</b></td><td class="num">${fmtNum(d.ytd?.gross_pnl)}</td><td class="num">${fmtNum(d.ytd?.total_charges)}</td><td class="num ${pnlClass(d.ytd?.net_pnl)}">${fmtNum(d.ytd?.net_pnl)}</td><td class="num">${fmtPct(d.ytd?.return_on_buy)}</td></tr>
            </tbody>
          </table>
          <div style="display:flex;gap:12px;">
            <div class="kpi-box" style="flex:1;"><div class="kpi-label">Best Symbol (All Dates)</div><div class="kpi-value pos">${d.best_symbol?.symbol}</div><div class="kpi-sub">Net P&amp;L: +${fmtNum(d.best_symbol?.net_pnl)} PKR</div></div>
            <div class="kpi-box" style="flex:1;"><div class="kpi-label">Worst Symbol (All Dates)</div><div class="kpi-value neg">${d.worst_symbol?.symbol}</div><div class="kpi-sub">Net P&amp;L: ${fmtNum(d.worst_symbol?.net_pnl)} PKR</div></div>
          </div>
        </div>
      </div>

      <div class="grid-4">
        <div class="kpi-box"><div class="kpi-label">Total Traded Turnover (Buy+Sell, PKR)</div><div class="kpi-value">${fmtNum(d.total_traded_turnover_pkr)}</div><div class="kpi-sub">All imported YTD data</div></div>
        <div class="kpi-box"><div class="kpi-label">Symbols Traded</div><div class="kpi-value">${d.symbols_count ?? "—"}</div><div class="kpi-sub">Unique symbols in account history</div></div>
        <div class="kpi-box"><div class="kpi-label">Trading Days</div><div class="kpi-value">${d.trading_days_count ?? "—"}</div><div class="kpi-sub">Sessions with ≥1 execution</div></div>
        <div class="kpi-box"><div class="kpi-label">Total Shares Traded (Buy+Sell)</div><div class="kpi-value">${fmtInt(d.total_traded_shares)}</div><div class="kpi-sub">Gross two-way volume</div></div>
      </div>
    `;
  } else if (activeTab === "daily_summary") {
    const rows = TableDisplay.newestFirst(rep.daily_summary.rows, r => r.trade_date);
    const tot = rep.daily_summary.total;
    bodyHtml = `
      <div class="card">
        <div class="card-header"><div class="card-title">Daily Summary — Account ${accountId} (One Row per Trading Date)</div></div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Date</th><th>Symbols Traded</th><th class="num">Buy Qty</th><th class="num">Sell Qty</th><th class="num">Net Qty</th>
                <th class="num">Buy Value (PKR)</th><th class="num">Sell Value (PKR)</th>
                <th class="num">Avg Buy</th><th class="num">Avg Sell</th>
                <th class="num">Gross P&amp;L</th><th class="num">Commission</th><th class="num">SST</th>
                <th class="num">Total Charges</th><th class="num">Net P&amp;L (PKR)</th><th class="num">Return on Buy</th>
              </tr>
            </thead>
            <tbody>
              ${rows.map((r) => `
                <tr style="cursor:pointer" title="Click to open the full Daily Trade Summary for ${r.trade_date}" onclick="openAccountDateDetail('${accountId}', '${r.trade_date}')">
                  <td><b>${fmtDate(r.trade_date)}</b></td>
                  <td style="max-width:190px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${r.symbols_str || ""}"><b>${r.symbols_count || 0}</b> <span style="color:var(--text-muted);font-size:10.5px;">${r.symbols_str || "—"}</span></td>
                  <td class="num">${fmtInt(r.buy_qty)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td>
                  <td class="num">${fmtInt(r.net_qty)}</td>
                  <td class="num">${fmtNum(r.buy_value)}</td>
                  <td class="num">${fmtNum(r.sell_value)}</td>
                  <td class="num">${fmtNum(r.avg_buy_price)}</td>
                  <td class="num">${fmtNum(r.avg_sell_price)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td class="num">${fmtNum(r.commission_amount)}</td>
                  <td class="num">${fmtNum(r.sst_amount)}</td>
                  <td class="num">${fmtNum(r.total_charges)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                </tr>
              `).join("")}
              ${tot ? `
                <tr class="total-row">
                  <td>TOTAL</td>
                  <td style="color:var(--text-muted);font-size:10.5px;" title="${tot.symbols_str || ""}">${tot.symbols_count || 0} ${plural1339(tot.symbols_count || 0,'symbol')}</td>
                  <td class="num">${fmtInt(tot.buy_qty)}</td>
                  <td class="num">${fmtInt(tot.sell_qty)}</td>
                  <td class="num">${fmtInt(tot.net_qty)}</td>
                  <td class="num">${fmtNum(tot.buy_value)}</td>
                  <td class="num">${fmtNum(tot.sell_value)}</td>
                  <td class="num">${fmtNum(tot.avg_buy_price)}</td>
                  <td class="num">${fmtNum(tot.avg_sell_price)}</td>
                  <td class="num ${pnlClass(tot.gross_pnl)}">${fmtNum(tot.gross_pnl)}</td>
                  <td class="num">${fmtNum(tot.commission_amount)}</td>
                  <td class="num">${fmtNum(tot.sst_amount)}</td>
                  <td class="num">${fmtNum(tot.total_charges)}</td>
                  <td class="num ${pnlClass(tot.net_pnl)}">${fmtNum(tot.net_pnl)}</td>
                  <td class="num ${pnlClass(tot.return_on_buy)}">${fmtPct(tot.return_on_buy)}</td>
                </tr>
              ` : ""}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (activeTab === "daily_detail") {
    const det = rep.selected_date_detail || rep.daily_detail;
    const s = det.summary || {};
    bodyHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Daily Trade Summary — ${fmtDate(det.trade_date)} (Account ${accountId})</div>
            <div class="card-subtitle">Symbol-by-symbol weighted averages, Slab 1 / Slab 2 commission, SST, and Net P&amp;L</div>
          </div>
          <div class="filter-group">
            <label>Select Trading Date:</label>
            <input type="date" value="${det.trade_date}" min="${[...tDates].sort()[0]}" max="${[...tDates].sort().at(-1)}" onchange="accountCalendar1311('${accountId}',this.value,${escapeHtml(JSON.stringify(tDates))})"/>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Symbol</th><th class="num">Buy Qty</th><th class="num">Buy Value</th><th class="num">Avg Buy</th>
                <th class="num">Sell Qty</th><th class="num">Sell Value</th><th class="num">Avg Sell</th>
                <th class="num">Price Diff</th><th class="num">Net Qty</th><th class="num">Gross P&amp;L</th>
                <th>Commission Slab</th><th class="num">Commission</th><th class="num">SST</th>
                <th class="num">Total Charges</th><th class="num">Net P&amp;L</th><th class="num">Return on Buy</th>
              </tr>
            </thead>
            <tbody>
              ${det.symbols.map((r) => `
                <tr>
                  <td><b>${r.symbol}</b></td>
                  <td class="num">${fmtInt(r.buy_qty)}</td>
                  <td class="num">${fmtNum(r.buy_value)}</td>
                  <td class="num">${fmtNum(r.avg_buy_price)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td>
                  <td class="num">${fmtNum(r.sell_value)}</td>
                  <td class="num">${fmtNum(r.avg_sell_price)}</td>
                  <td class="num ${pnlClass(r.price_diff)}">${fmtNum(r.price_diff)}</td>
                  <td class="num">${fmtInt(r.net_qty)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td><span class="badge badge-blue">${r.commission_slab_label}</span></td>
                  <td class="num">${fmtNum(r.commission_amount, 4)}</td>
                  <td class="num">${fmtNum(r.sst_amount, 4)}</td>
                  <td class="num">${fmtNum(r.total_charges, 4)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                </tr>
              `).join("")}
              <tr class="total-row">
                <td>TOTAL</td>
                <td class="num">${fmtInt(s.buy_qty)}</td>
                <td class="num">${fmtNum(s.buy_value)}</td>
                <td class="num">${fmtNum(s.avg_buy_price)}</td>
                <td class="num">${fmtInt(s.sell_qty)}</td>
                <td class="num">${fmtNum(s.sell_value)}</td>
                <td class="num">${fmtNum(s.avg_sell_price)}</td>
                <td class="num ${pnlClass(s.price_diff)}">${fmtNum(s.price_diff)}</td>
                <td class="num">${fmtInt(s.net_qty)}</td>
                <td class="num ${pnlClass(s.gross_pnl)}">${fmtNum(s.gross_pnl)}</td>
                <td>—</td>
                <td class="num">${fmtNum(s.commission_amount, 4)}</td>
                <td class="num">${fmtNum(s.sst_amount, 4)}</td>
                <td class="num">${fmtNum(s.total_charges, 4)}</td>
                <td class="num ${pnlClass(s.net_pnl)}">${fmtNum(s.net_pnl)}</td>
                <td class="num ${pnlClass(s.return_on_buy)}">${fmtPct(s.return_on_buy)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (activeTab === "mtd_qtd_ytd") {
    const blocks = [
      ["MTD Summary (Month-to-Date)", rep.mtd_summary],
      ["QTD Summary (Quarter-to-Date)", rep.qtd_summary],
      ["YTD Summary (Year-to-Date)", rep.ytd_summary],
    ];
    bodyHtml = `${blocks.map(([title, b]) => `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">${title}</div>
            <div class="card-subtitle">Period Start (calendar): ${b.start} • Period End (latest trade): ${b.end} • First Trading Day in Period: ${b.first_trading_day} • Trading Days: ${b.trading_days}</div>
          </div>
        </div>
        <div class="grid-4" style="margin-bottom:12px;">
          <div class="kpi-box"><div class="kpi-label">Buy Quantity / Value</div><div class="kpi-value">${fmtInt(b.buy_qty)}</div><div class="kpi-sub">${fmtNum(b.buy_value)} PKR • Avg ${fmtNum(b.avg_buy_price)}</div></div>
          <div class="kpi-box"><div class="kpi-label">Sell Quantity / Value</div><div class="kpi-value">${fmtInt(b.sell_qty)}</div><div class="kpi-sub">${fmtNum(b.sell_value)} PKR • Avg ${fmtNum(b.avg_sell_price)}</div></div>
          <div class="kpi-box"><div class="kpi-label">Total Charges (Comm + 13% SST)</div><div class="kpi-value">${fmtNum(b.total_charges)}</div><div class="kpi-sub">Comm ${fmtNum(b.commission_amount)} + SST ${fmtNum(b.sst_amount)} PKR</div></div>
          <div class="kpi-box"><div class="kpi-label">Net P&amp;L (After All Charges)</div><div class="kpi-value ${pnlClass(b.net_pnl)}">${fmtNum(b.net_pnl)}</div><div class="kpi-sub">Gross ${fmtNum(b.gross_pnl)} • Return on Buy: ${fmtPct(b.return_on_buy)}</div></div>
        </div>
        <div class="table-wrap" style="max-height:340px;overflow-y:auto;">
          <table class="data-table">
            <thead>
              <tr>
                <th>Date</th><th>Symbols</th><th class="num">Buy Qty</th><th class="num">Sell Qty</th><th class="num">Net Qty</th>
                <th class="num">Buy Value (PKR)</th><th class="num">Sell Value (PKR)</th>
                <th class="num">Gross P&amp;L (PKR)</th><th class="num">Commission</th><th class="num">SST</th>
                <th class="num">Total Charges</th><th class="num">Net P&amp;L (PKR)</th><th class="num">Return on Buy</th>
              </tr>
            </thead>
            <tbody>
              ${TableDisplay.newestFirst(b.daily_rows, r => r.trade_date).map((r) => `
                <tr>
                  <td><b>${fmtDate(r.trade_date)}</b></td>
                  <td style="max-width:170px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${r.symbols_str || ""}"><b>${r.symbols_count || 0}</b> <span style="color:var(--text-muted);font-size:10.5px;">${r.symbols_str || "—"}</span></td>
                  <td class="num">${fmtInt(r.buy_qty)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td>
                  <td class="num">${fmtInt(r.net_qty)}</td>
                  <td class="num">${fmtNum(r.buy_value)}</td>
                  <td class="num">${fmtNum(r.sell_value)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td class="num">${fmtNum(r.commission_amount)}</td>
                  <td class="num">${fmtNum(r.sst_amount)}</td>
                  <td class="num">${fmtNum(r.total_charges)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                </tr>
              `).join("")}
              <tr class="total-row">
                <td>TOTAL</td>
                <td style="color:var(--text-muted);font-size:10.5px;">${b.symbols_count || 0} ${plural1339(b.symbols_count || 0,'symbol')}</td>
                <td class="num">${fmtInt(b.buy_qty)}</td>
                <td class="num">${fmtInt(b.sell_qty)}</td>
                <td class="num">${fmtInt(b.net_qty)}</td>
                <td class="num">${fmtNum(b.buy_value)}</td>
                <td class="num">${fmtNum(b.sell_value)}</td>
                <td class="num ${pnlClass(b.gross_pnl)}">${fmtNum(b.gross_pnl)}</td>
                <td class="num">${fmtNum(b.commission_amount)}</td>
                <td class="num">${fmtNum(b.sst_amount)}</td>
                <td class="num">${fmtNum(b.total_charges)}</td>
                <td class="num ${pnlClass(b.net_pnl)}">${fmtNum(b.net_pnl)}</td>
                <td class="num ${pnlClass(b.return_on_buy)}">${fmtPct(b.return_on_buy)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    `).join("")}`;
  } else if (activeTab === "weekly_summary") {
    const mTot = rep.weekly_summary.total;
    bodyHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Weekly Summary — Week-Wise Performance (Account ${accountId})</div>
            <div class="card-subtitle">Monday–Sunday (ISO weeks) • Latest week first • Partial weeks use imported records only</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Week / Calendar range</th><th class="num">Days</th><th class="num">Buy Qty</th><th class="num">Buy Value (PKR)</th><th class="num">Avg Buy</th><th class="num">Sell Qty</th><th class="num">Sell Value (PKR)</th><th class="num">Avg Sell</th><th class="num">Price Diff (S−B)</th><th class="num">Net Qty</th><th class="num">Gross P&amp;L</th><th>Commission Slab</th><th class="num">Commission</th><th class="num">SST</th><th class="num">Total Charges</th><th class="num">Net P&amp;L</th><th class="num">Return on Buy</th></tr>
            </thead>
            <tbody>
              ${TableDisplay.newestFirst(rep.weekly_summary.rows, r => r.week_start).map((r) => `
                <tr>
                  <td><b>${escapeHtml(r.week_label)}</b><br>${fmtDate(r.week_start)} – ${fmtDate(r.week_end)}<br><small>Records: ${fmtDate(r.first_date)} – ${fmtDate(r.last_date)}</small></td><td class="num">${r.trading_days}</td>
                  <td class="num">${fmtInt(r.buy_qty)}</td><td class="num">${fmtNum(r.buy_value)}</td><td class="num">${fmtNum(r.avg_buy_price)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td><td class="num">${fmtNum(r.sell_value)}</td><td class="num">${fmtNum(r.avg_sell_price)}</td>
                  <td class="num ${pnlClass(r.price_diff)}">${fmtNum(r.price_diff)}</td><td class="num">${fmtInt(r.net_qty)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td><span class="badge badge-blue">${r.commission_slab_label}</span></td>
                  <td class="num">${fmtNum(r.commission_amount)}</td><td class="num">${fmtNum(r.sst_amount)}</td>
                  <td class="num">${fmtNum(r.total_charges)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                </tr>
              `).join("")}
              ${mTot ? `
                <tr class="total-row">
                  <td>TOTAL</td><td class="num">${mTot.trading_days}</td>
                  <td class="num">${fmtInt(mTot.buy_qty)}</td><td class="num">${fmtNum(mTot.buy_value)}</td><td class="num">${fmtNum(mTot.avg_buy_price)}</td>
                  <td class="num">${fmtInt(mTot.sell_qty)}</td><td class="num">${fmtNum(mTot.sell_value)}</td><td class="num">${fmtNum(mTot.avg_sell_price)}</td>
                  <td class="num ${pnlClass(mTot.price_diff)}">${fmtNum(mTot.price_diff)}</td><td class="num">${fmtInt(mTot.net_qty)}</td>
                  <td class="num ${pnlClass(mTot.gross_pnl)}">${fmtNum(mTot.gross_pnl)}</td><td>—</td>
                  <td class="num">${fmtNum(mTot.commission_amount)}</td><td class="num">${fmtNum(mTot.sst_amount)}</td>
                  <td class="num">${fmtNum(mTot.total_charges)}</td>
                  <td class="num ${pnlClass(mTot.net_pnl)}">${fmtNum(mTot.net_pnl)}</td>
                  <td class="num ${pnlClass(mTot.return_on_buy)}">${fmtPct(mTot.return_on_buy)}</td>
                </tr>` : ""}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (activeTab === "monthly_yearly") {
    const mTot = rep.monthly_summary.total;
    const yTot = rep.yearly_summary.total;
    bodyHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Monthly Summary — Month-Wise Performance (Account ${accountId})</div>
            <div class="card-subtitle">One row per calendar month with trading data • Latest month first • Totals unchanged</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Month</th><th class="num">Days</th><th class="num">Buy Qty</th><th class="num">Buy Value (PKR)</th><th class="num">Avg Buy</th><th class="num">Sell Qty</th><th class="num">Sell Value (PKR)</th><th class="num">Avg Sell</th><th class="num">Price Diff (S−B)</th><th class="num">Net Qty</th><th class="num">Gross P&amp;L</th><th>Commission Slab</th><th class="num">Commission</th><th class="num">SST</th><th class="num">Total Charges</th><th class="num">Net P&amp;L</th><th class="num">Return on Buy</th></tr>
            </thead>
            <tbody>
              ${TableDisplay.newestFirst(rep.monthly_summary.rows, r => r.month).map((r) => `
                <tr>
                  <td><b>${r.month}</b></td><td class="num">${r.trading_days}</td>
                  <td class="num">${fmtInt(r.buy_qty)}</td><td class="num">${fmtNum(r.buy_value)}</td><td class="num">${fmtNum(r.avg_buy_price)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td><td class="num">${fmtNum(r.sell_value)}</td><td class="num">${fmtNum(r.avg_sell_price)}</td>
                  <td class="num ${pnlClass(r.price_diff)}">${fmtNum(r.price_diff)}</td><td class="num">${fmtInt(r.net_qty)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td><span class="badge badge-blue">${r.commission_slab_label}</span></td>
                  <td class="num">${fmtNum(r.commission_amount)}</td><td class="num">${fmtNum(r.sst_amount)}</td>
                  <td class="num">${fmtNum(r.total_charges)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                </tr>
              `).join("")}
              ${mTot ? `
                <tr class="total-row">
                  <td>TOTAL</td><td class="num">${mTot.trading_days}</td>
                  <td class="num">${fmtInt(mTot.buy_qty)}</td><td class="num">${fmtNum(mTot.buy_value)}</td><td class="num">${fmtNum(mTot.avg_buy_price)}</td>
                  <td class="num">${fmtInt(mTot.sell_qty)}</td><td class="num">${fmtNum(mTot.sell_value)}</td><td class="num">${fmtNum(mTot.avg_sell_price)}</td>
                  <td class="num ${pnlClass(mTot.price_diff)}">${fmtNum(mTot.price_diff)}</td><td class="num">${fmtInt(mTot.net_qty)}</td>
                  <td class="num ${pnlClass(mTot.gross_pnl)}">${fmtNum(mTot.gross_pnl)}</td><td>—</td>
                  <td class="num">${fmtNum(mTot.commission_amount)}</td><td class="num">${fmtNum(mTot.sst_amount)}</td>
                  <td class="num">${fmtNum(mTot.total_charges)}</td>
                  <td class="num ${pnlClass(mTot.net_pnl)}">${fmtNum(mTot.net_pnl)}</td>
                  <td class="num ${pnlClass(mTot.return_on_buy)}">${fmtPct(mTot.return_on_buy)}</td>
                </tr>` : ""}
            </tbody>
          </table>
        </div>
      </div>
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Yearly Summary — Year-Wise Performance (Account ${accountId})</div>
            <div class="card-subtitle">Latest year first • Weighted averages from totals; Return on Buy = Net P&amp;L ÷ Buy Value, never averaged</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th>Year</th><th class="num">Days</th><th class="num">Buy Qty</th><th class="num">Buy Value (PKR)</th><th class="num">Avg Buy</th><th class="num">Sell Qty</th><th class="num">Sell Value (PKR)</th><th class="num">Avg Sell</th><th class="num">Price Diff (S−B)</th><th class="num">Net Qty</th><th class="num">Gross P&amp;L</th><th>Commission Slab</th><th class="num">Commission</th><th class="num">SST</th><th class="num">Total Charges</th><th class="num">Net P&amp;L</th><th class="num">Return on Buy</th></tr>
            </thead>
            <tbody>
              ${TableDisplay.newestFirst(rep.yearly_summary.rows, r => r.year).map((r) => `
                <tr>
                  <td><b>${r.year}</b></td><td class="num">${r.trading_days}</td>
                  <td class="num">${fmtInt(r.buy_qty)}</td><td class="num">${fmtNum(r.buy_value)}</td><td class="num">${fmtNum(r.avg_buy_price)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td><td class="num">${fmtNum(r.sell_value)}</td><td class="num">${fmtNum(r.avg_sell_price)}</td>
                  <td class="num ${pnlClass(r.price_diff)}">${fmtNum(r.price_diff)}</td><td class="num">${fmtInt(r.net_qty)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td><span class="badge badge-blue">${r.commission_slab_label}</span></td>
                  <td class="num">${fmtNum(r.commission_amount)}</td><td class="num">${fmtNum(r.sst_amount)}</td>
                  <td class="num">${fmtNum(r.total_charges)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                </tr>
              `).join("")}
              ${yTot ? `
                <tr class="total-row">
                  <td>TOTAL</td><td class="num">${yTot.trading_days}</td>
                  <td class="num">${fmtInt(yTot.buy_qty)}</td><td class="num">${fmtNum(yTot.buy_value)}</td><td class="num">${fmtNum(yTot.avg_buy_price)}</td>
                  <td class="num">${fmtInt(yTot.sell_qty)}</td><td class="num">${fmtNum(yTot.sell_value)}</td><td class="num">${fmtNum(yTot.avg_sell_price)}</td>
                  <td class="num ${pnlClass(yTot.price_diff)}">${fmtNum(yTot.price_diff)}</td><td class="num">${fmtInt(yTot.net_qty)}</td>
                  <td class="num ${pnlClass(yTot.gross_pnl)}">${fmtNum(yTot.gross_pnl)}</td><td>—</td>
                  <td class="num">${fmtNum(yTot.commission_amount)}</td><td class="num">${fmtNum(yTot.sst_amount)}</td>
                  <td class="num">${fmtNum(yTot.total_charges)}</td>
                  <td class="num ${pnlClass(yTot.net_pnl)}">${fmtNum(yTot.net_pnl)}</td>
                  <td class="num ${pnlClass(yTot.return_on_buy)}">${fmtPct(yTot.return_on_buy)}</td>
                </tr>` : ""}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (activeTab === "symbol_perf") {
    const sTot = rep.symbol_performance_total;
    bodyHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Symbol Performance — All Trading Dates (Ranked by Net P&amp;L Descending)</div>
            <div class="card-subtitle">Hover over any row's Dates column to see every exact trading date for that symbol</div>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr><th class="num">Rank</th><th>Symbol</th><th>Trading Dates (First → Last)</th><th class="num">Days</th><th class="num">Buy Qty</th><th class="num">Sell Qty</th><th class="num">Buy Value (PKR)</th><th class="num">Sell Value (PKR)</th><th class="num">Gross P&amp;L</th><th class="num">Commission</th><th class="num">SST</th><th class="num">Total Charges</th><th class="num">Net P&amp;L (PKR)</th><th class="num">Return on Buy</th><th></th></tr>
            </thead>
            <tbody>
              ${rep.symbol_performance.map((r, i) => `
                <tr title="All dates: ${r.dates_str || ''}">
                  <td class="num">#${i + 1}</td>
                  <td><b>${r.symbol}</b></td>
                  <td style="font-size:11px;"><b>${fmtDate(r.first_date)}</b> → <b>${fmtDate(r.last_date)}</b></td>
                  <td class="num">${r.trading_days}</td>
                  <td class="num">${fmtInt(r.buy_qty)}</td>
                  <td class="num">${fmtInt(r.sell_qty)}</td>
                  <td class="num">${fmtNum(r.buy_value)}</td>
                  <td class="num">${fmtNum(r.sell_value)}</td>
                  <td class="num ${pnlClass(r.gross_pnl)}">${fmtNum(r.gross_pnl)}</td>
                  <td class="num">${fmtNum(r.commission_amount)}</td>
                  <td class="num">${fmtNum(r.sst_amount)}</td>
                  <td class="num">${fmtNum(r.total_charges)}</td>
                  <td class="num ${pnlClass(r.net_pnl)}">${fmtNum(r.net_pnl)}</td>
                  <td class="num ${pnlClass(r.return_on_buy)}">${fmtPct(r.return_on_buy)}</td>
                  <td style="color:${r.note && r.note.includes("Best") ? "var(--pos-green)" : "var(--neg-red)"};font-weight:700;font-size:11px;white-space:nowrap;">${r.note || ""}</td>
                </tr>
              `).join("")}
              ${sTot ? `
                <tr class="total-row">
                  <td class="num">—</td>
                  <td><b>TOTAL</b></td>
                  <td style="font-size:11px;">${fmtDate(sTot.first_date) || "—"} → ${fmtDate(sTot.last_date) || "—"}</td>
                  <td class="num">${sTot.trading_days}</td>
                  <td class="num">${fmtInt(sTot.buy_qty)}</td>
                  <td class="num">${fmtInt(sTot.sell_qty)}</td>
                  <td class="num">${fmtNum(sTot.buy_value)}</td>
                  <td class="num">${fmtNum(sTot.sell_value)}</td>
                  <td class="num ${pnlClass(sTot.gross_pnl)}">${fmtNum(sTot.gross_pnl)}</td>
                  <td class="num">${fmtNum(sTot.commission_amount)}</td>
                  <td class="num">${fmtNum(sTot.sst_amount)}</td>
                  <td class="num">${fmtNum(sTot.total_charges)}</td>
                  <td class="num ${pnlClass(sTot.net_pnl)}">${fmtNum(sTot.net_pnl)}</td>
                  <td class="num ${pnlClass(sTot.return_on_buy)}">${fmtPct(sTot.return_on_buy)}</td>
                  <td></td>
                </tr>` : ""}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (activeTab === "trade_log") {
    bodyHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Master Execution Trade Log — Account ${accountId}</div>
            <div class="card-subtitle">Execution-level deduplication by Account + Execution ID; Short Sell normalized to SELL while preserving Original Side</div>
          </div>
        </div>
        ${rep.trade_log.length === 0 ? `<p style="color:var(--text-muted);">Historical dates for Account ${accountId} were migrated from the legacy summary workbook. Upload new raw TradeLog .TXT/.CSV files in the Import Center to populate execution-level rows.</p>` : `
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr><th>Date</th><th>Time</th><th>Symbol</th><th>Market</th><th>Raw Type</th><th>Normalized</th><th class="num">Order ID</th><th class="num">Execution ID</th><th class="num">Qty</th><th class="num">Price</th><th class="num">Value</th><th>Slab</th><th class="num">Comm</th><th class="num">SST</th></tr>
              </thead>
              <tbody>
                ${TableDisplay.newestFirst(rep.trade_log, ex => `${ex.trade_date}T${/^\d{2}:\d{2}(?::\d{2})?$/.test(ex.trade_time || "") ? ex.trade_time : "00:00:00"}`).map((ex) => `
                  <tr>
                    <td>${fmtDate(ex.trade_date)}</td><td>${ex.trade_time}</td><td><b>${ex.symbol}</b></td><td>${ex.market_type}</td>
                    <td>${ex.raw_side}</td>
                    <td><span class="badge ${ex.normalized_side === "BUY" ? "badge-green" : "badge-red"}">${ex.normalized_side}</span></td>
                    <td class="num">${ex.order_id}</td><td class="num">${ex.execution_id}</td>
                    <td class="num">${fmtInt(ex.quantity)}</td><td class="num">${fmtNum(ex.price)}</td><td class="num">${fmtNum(ex.trade_value)}</td>
                    <td>${ex.commission_slab}</td><td class="num">${fmtNum(ex.commission_amount, 4)}</td><td class="num">${fmtNum(ex.sst_amount, 4)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        `}
      </div>
    `;
  } else if (activeTab === "data_checks") {
    const rec = rep.data_checks.reconciliation;
    const unverified = rep.data_checks.commission_unverified || [];
    const commissionIssues = rep.data_checks.commission_review_issues || [];
    bodyHtml = `
      ${(unverified.length || commissionIssues.length) ? `<div class="card"><div class="card-title">Commission records requiring review</div><p>${unverified.length} legacy sell summaries lack verified execution-level charges. Their original values were retained. Additional execution repair issues: ${commissionIssues.length}.</p>${unverified.length ? `<p>${unverified.map(r => `${escapeHtml(r.symbol)} · ${fmtDate(r.date)}`).join(' | ')}</p>` : ''}${commissionIssues.map(r => `<p>${escapeHtml(r.symbol || '')} · ${fmtDate(r.trade_date || '')} · ${escapeHtml(r.message || '')}</p>`).join('')}</div>` : ''}
      <div class="card">
        <div class="card-header"><div class="card-title">Internal Reconciliation &amp; Data Integrity Checks — Account ${accountId}</div></div>
        <div class="grid-4">
          <div class="kpi-box"><div class="kpi-label">Reconciliation Status</div><div class="kpi-value pos">${rec.passed ? "TOTALS AGREE" : "CHECK"}</div></div>
          <div class="kpi-box"><div class="kpi-label">Daily vs Symbol Net P&amp;L Diff</div><div class="kpi-value">${rec.daily_vs_symbol_net_pnl_diff}</div></div>
          <div class="kpi-box"><div class="kpi-label">Monthly vs Daily Net P&amp;L Diff</div><div class="kpi-value">${rec.monthly_vs_daily_net_pnl_diff}</div></div>
          <div class="kpi-box"><div class="kpi-label">Open / Unmatched Net Qty Rows</div><div class="kpi-value">${rec.unmatched_count}</div></div>
        </div>
      </div>
    `;
  } else if (activeTab === "broker_statement") {
    bodyHtml = renderBrokerStatement1382(accountId);
    if (typeof brokerStmtRefresh1385 === "function") brokerStmtRefresh1385(accountId);
    // v1.3.168: Basis Change table lives inside Broker Statement,
    // before Daily History; filled async into its placeholder.
    setTimeout(() => basisChangeFill13168(accountId), 0);
  }

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:10px;">
      <div class="subtabs" style="margin-bottom:0;border-bottom:none;">
        ${tabs.map(([k, lbl]) => `
          <button class="subtab-btn ${activeTab === k ? "active" : ""}" onclick="switchAccountSubtab('${accountId}', '${k}')">${lbl}</button>
        `).join("")}
      </div>
      <div style="display:flex;gap:8px;">
        <a class="btn btn-primary" href="/api/exports/generate/account_${accountId}_xlsx" download>⬇ Export Account ${accountId} (.xlsx)</a>
        <a class="btn btn-secondary" href="/api/exports/generate/csv_${accountId}" download>CSV</a>
      </div>
    </div>
    <div class="filter-bar"><span class="badge ${state.accDateManual[accountId] ? 'badge-amber' : 'badge-green'}">${state.accDateManual[accountId] ? 'Pinned: '+fmtDate(rep.selected_date)+' · Latest:' : 'Auto → Latest:'} ${fmtDate(tDates[0])}</span>${state.accDateManual[accountId] ? `<button class="btn btn-secondary" onclick="clearCalendarNotice1311();state.accDateManual['${accountId}']=false;renderAccountView(document.getElementById('viewContainer'),'${accountId}')">Reset to Latest</button>` : ''}</div>
    ${bodyHtml}
  `;
}

function switchAccountSubtab(accountId, tabKey) {
  state.accTab[accountId] = tabKey;
  renderAccountView(document.getElementById("viewContainer"), accountId);
}

function openAccountDateDetail(accountId, tradeDate) {
  state.accSelectedDate[accountId] = tradeDate;
  state.accDateManual[accountId] = true;
  state.accTab[accountId] = "daily_detail";
  renderAccountView(document.getElementById("viewContainer"), accountId);
}

// ============================================================================
// 06. MODULE C: FUTURES COMPARISON & ANNUALIZED ANALYSIS
// Separate per-sheet filter bars matching Futures_Analysis (6).xlsx
// ============================================================================

function futuresTabs1324(active){
 const tabs=[['monthly_comparison','Monthly Comparison'],['month_filter','Month Filter'],['symbol_filter','Symbol Filter'],['annualized_comparison','Annualized Comparison'],['date_filter','Date Filter'],['future_symbol_summary','Future Symbol Summary'],['date_summary','Date Summary'],['last_data','Last Data']];
 return `<div class="subtabs" role="group" aria-label="Futures analysis tabs">${tabs.map(([key,label])=>`<button class="subtab-btn ${active===key?'active':''}" aria-pressed="${active===key}" onclick="switchFuturesTab1324('${key}')">${label}</button>`).join('')}</div>`;
}
function switchFuturesTab1324(tab){clearCalendarNotice1311();state.futures.subtab=tab;return renderFuturesView(document.getElementById('viewContainer'));}
function lastFuturesData1324(report){
 const text=escapeHtml;
 const price=v=>fmtNum(v),pct=v=>fmtPct(v,false),hiLo=v=>(v==null||v===0||v==='N/A')?'N/A':fmtNum(v);
 const cells=report.rows.map(r=>`<tr><td><b>${text(r.symbol)}</b></td><td><span class="badge badge-blue" title="${text(r.contract_symbol)}">${text(r.contract)}</span><small class="last-contract-date1324" title="${r.rule_date?'Last Fri '+fmtDate(r.rule_date):'Rule date unavailable'}">${r.rule_date?fmtDate(r.rule_date):'N/A'}</small></td><td class="num">${price(r.current_value)}</td><td class="num">${fmtInt(r.current_volume)}</td><td class="num">${price(r.future_value)}</td><td class="num">${fmtInt(r.future_volume)}</td><td class="num">${r.future_vs_ready_pct==null?'N/A':fmtPct(r.future_vs_ready_pct,false)}</td><td class="num pos">${hiLo(r.high)}</td><td class="num neg">${hiLo(r.low)}</td><td class="num ${pnlClass(r.difference)}">${price(r.difference)}</td><td class="num ${pnlClass(r.difference_pct)}">${pct(r.difference_pct)}</td><td class="num last-days1324" title="${text(r.rule_date?`${r.days_status==='EXPIRED'?'Passed rule date. ':''}Calendar days from ${fmtDate(r.trade_date)} to ${fmtDate(r.rule_date)}${r.year_inferred?' · Year inferred from data month':''}`:'Unrecognized contract month/year')}">${fmtInt(r.days)}</td><td class="num ${pnlClass(r.annualized_pct)}" title="${r.annualized_pct==null?'Unavailable: a positive cash close and positive Days with a known rule date are required.':'Difference % × 365 ÷ Days'}">${pct(r.annualized_pct)}</td></tr>`).join('');
 return `<div class="last-data-summary1324"><section class="card"><span class="eyebrow">Latest imported futures data</span><strong class="last-data-date1324">${report.latest_date?fmtDate(report.latest_date):'N/A'}</strong><span class="badge ${report.latest_date?'badge-green':'badge-amber'}">${report.latest_date?'Auto · latest available':'Awaiting import'}</span></section><section class="card"><span class="eyebrow">Contracts on this date</span><strong>${fmtInt(report.rows_count)}</strong><span>Symbol A–Z · each contract retained</span></section><section class="card"><span class="eyebrow">Same-date cash matches</span><strong>${fmtInt(report.same_date_spot_count)} / ${fmtInt(report.rows_count)}</strong><span>No earlier or later cash price substituted</span></section></div><section class="card"><div class="card-header"><div><h3 class="card-title">Last Data — Futures Comparison</h3><p class="card-subtitle">Prices in PKR · Volume = cash volume · High/Low = futures prices. Days count calendar days from the displayed data date to each contract expiry (last Friday; 25 Dec → 24 Dec).</p></div><button class="btn btn-secondary" onclick="renderFuturesView(document.getElementById('viewContainer'))">Refresh latest</button></div>${!report.latest_date?'<p class="last-data-note1324">No imported futures data yet. Import your authentic futures file to populate this view.</p>':''}<div class="table-wrap futures-fit13158" tabindex="0" role="region" aria-label="Latest futures comparison"><table class="data-table futures-last13158"><colgroup><col style="width:7%"><col style="width:8.5%"><col style="width:8%"><col style="width:10%"><col style="width:8%"><col style="width:10%"><col style="width:8%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:7%"><col style="width:6.5%"><col style="width:5%"><col style="width:7%"></colgroup><thead><tr>${[['Symbol','Symbol'],['Contract','Contract/Month'],['Current','Current Value'],['Ready Vol','Ready Volume'],['Future','Future Value'],['Future Vol','Future Volume'],['F/R Vol %','Future vs Ready Volume (%)'],['High','High'],['Low','Low'],['Diff','Difference'],['Diff %','Difference %'],['Days','Days'],['Annual. %','Annualized %']].map(([label,full],i)=>`<th${i>1?' class="num"':''} title="${full}">${label}</th>`).join('')}</tr></thead><tbody>${cells||'<tr><td colspan="13">No futures records available.</td></tr>'}</tbody></table></div><p class="last-data-note1324">Annualized % = Difference % × 365 ÷ Days. Zero/expired Days or unknown rule dates are not annualized.${report.year_inferred_count?' Yearless months use the next occurrence from the data date, including the current month.':''}${report.missing_same_date_spot_count?' Missing cash matches remain unavailable.':''}</p></section>`;
}

async function renderFuturesView(container) {
  const ticket = beginViewRender(container);
  const f = state.futures;
  if(f.subtab==='rolling_window')f.subtab='last_data';
  container.setAttribute('aria-busy','true');
  if(container.dataset.futuresTab!==f.subtab){container.dataset.futuresTab=f.subtab;container.innerHTML=futuresTabs1324(f.subtab)+(typeof skeleton139==='function'?skeleton139('Loading futures data…'):'<section class="card loading" role="status">Loading futures data…</section>');}
  try {
  if(f.subtab==='last_data'){
    // Always request the current snapshot; one small report, no metadata waterfall.
    const report=await apiGet('/api/futures/last-data',false);
    if(currentViewRender(container,ticket)){container.innerHTML=futuresTabs1324('last_data')+lastFuturesData1324(report);enhanceWorkspace();}
    return;
  }

  const meta = await apiGet(`/api/futures/metadata?apply_rolling=${f.apply_rolling}`);
  if(!currentViewRender(container,ticket))return;
  f.meta = meta;
  const availDates = TableDisplay.newestFirst(meta.dates || meta.retained_dates);
  const latestDate = meta.latest_date || "";
  const earliestDate = availDates.length ? availDates.at(-1) : latestDate;
  for (const tab of ['monthly_comparison','month_filter','annualized_comparison','date_filter','date_summary']) {
    if (!f[tab].date_manual) f[tab].selected_date = latestDate;
  }

  let filterBarHtml = "";
  let contentHtml = "";

  const exportBtnHtml = `
    <div style="margin-left:auto;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-end;gap:8px;">
      <span class="date-readout" title="A NOV contract can trade in October. Contract expiry month is not the trading date.">Contract month ≠ trading date</span> <a class="btn btn-primary" href="${futuresExportUrl()}" download>⬇ Export 8-Sheet Futures_Analysis.xlsx</a>
    </div>
  `;

  // Match the workbook ListDates dropdown, with explicit day–month–year display.
  const dateCtrl = (tabKey, st) => {
    const val = st.selected_date;
    const isAll = !/^\d{4}-\d{2}-\d{2}$/.test(val || "");
    const shown = isAll ? latestDate : val;
    return `
      <div class="filter-group" title="Worksheet date filter — select an imported trading date, matching the Excel ListDates dropdown. Dates are displayed as 6 Sep 2019; no browser-locale month/day ambiguity.">
        <label>Selected Date:</label>
        <span class="date-readout">${isAll ? "All dates" : fmtDate(shown)}</span>
        <input type="date" aria-label="Selected date for this worksheet" value="${shown}" min="${[...availDates].sort()[0]}" max="${[...availDates].sort().at(-1)}" ${isAll ? "disabled" : ""} onchange="futuresCalendar1311('${tabKey}',this.value,${escapeHtml(JSON.stringify(availDates))})"/>
        <span class="badge ${st.date_manual ? 'badge-amber' : 'badge-green'}">${isAll ? 'All retained dates · Latest:' : (st.date_manual ? 'Pinned · Latest:' : 'Auto → Latest:')} ${fmtDate(latestDate)}</span>
        ${st.date_manual ? `<button class="btn btn-secondary" onclick="clearCalendarNotice1311();state.futures.${tabKey}.date_manual=false;state.futures.${tabKey}.selected_date=null;renderFuturesView(document.getElementById('viewContainer'))">Reset to Latest</button>` : ''}
      </div>
      <div class="filter-group">
        <label style="display:flex;align-items:center;gap:6px;font-size:12px;cursor:pointer;" title="The Excel sheets show the single selected date; tick this only if you want the full 2-month retained window returned instead.">
          <input type="checkbox" ${isAll ? "checked" : ""} onchange="clearCalendarNotice1311();state.futures.${tabKey}.date_manual=this.checked;state.futures.${tabKey}.selected_date=this.checked?'ALL':'${latestDate}';renderFuturesView(document.getElementById('viewContainer'))" />
          All retained 2-month dates
        </label>
      </div>
    `;
  };
  const resolvedNote = (res) => res.date_was_resolved && res.requested_date
    ? ` <span class="badge" style="background:#f59e0b;color:#111827;" title="${res.requested_date} is not a trading day in the active window">Picked ${fmtDate(res.requested_date)} → showing nearest trading day ${fmtDate(res.selected_date)}</span>`
    : "";

  if (f.subtab === "monthly_comparison") {
    const st = f.monthly_comparison;
    const qs = new URLSearchParams({
      view_mode: "monthly_comparison",
      selected_date: st.selected_date,
      apply_rolling: String(f.apply_rolling),
    });
    const comp = await apiGet(`/api/futures/comparison?${qs.toString()}`);

    filterBarHtml = `
      <div class="filter-bar">
        ${dateCtrl("monthly_comparison", st)}
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = renderFuturesComparisonTableCard(
      "MONTHLY COMPARISON — FUTURES vs CURRENT",
      `Selected Date: ${fmtDate(comp.selected_date)}${resolvedNote(comp)} (${comp.rows_count} ${plural1339(comp.rows_count,'Row')}) • Latest trading date first; Annualized % ascending within each date • Days auto to contract expiry (last Friday; 25 Dec → 24 Dec)`,
      comp.rows
    );
  } else if (f.subtab === "month_filter") {
    const st = f.month_filter;
    const qs = new URLSearchParams({
      view_mode: "month_filter",
      selected_date: st.selected_date,
      contract_month: st.contract_month,
      apply_rolling: String(f.apply_rolling),
    });
    const comp = await apiGet(`/api/futures/comparison?${qs.toString()}`);

    filterBarHtml = `
      <div class="filter-bar">
        ${dateCtrl("month_filter", st)}
        <div class="filter-group" title="Same as this sheet's 'Month/Contract:' filter cell in Excel (e.g. OCT).">
          <label>Month/Contract:</label>
          <select onchange="state.futures.month_filter.contract_month=this.value;renderFuturesView(document.getElementById('viewContainer'))">
            <option value="ALL" ${st.contract_month === "ALL" ? "selected" : ""}>ALL CONTRACTS</option>
            ${(meta.contracts || []).map((c) => `<option value="${c}" ${c === st.contract_month ? "selected" : ""}>${c}</option>`).join("")}
          </select>
        </div>
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = renderFuturesComparisonTableCard(
      "MONTH / CONTRACT FILTER",
      `Selected Date: ${fmtDate(comp.selected_date)}${resolvedNote(comp)} • Month/Contract: ${st.contract_month} (${comp.rows_count} ${plural1339(comp.rows_count,'Row')}) • Latest trading date first; Annualized % ascending within each date • Days auto to contract expiry (last Friday; 25 Dec → 24 Dec)`,
      comp.rows
    );
  } else if (f.subtab === "symbol_filter") {
    const st = f.symbol_filter;
    st.selected_date = "ALL";
    const qs = new URLSearchParams({
      view_mode: "symbol_filter",
      selected_date: "ALL",
      contract_month: st.contract_month,
      base_symbol: st.base_symbol,
      apply_rolling: String(f.apply_rolling),
    });
    const comp = await apiGet(`/api/futures/comparison?${qs.toString()}`);

    filterBarHtml = `
      <div class="filter-bar">
        <div class="filter-group" title="Same as this sheet's 'Month/Contract:' filter cell in Excel (e.g. OCTB).">
          <label>Month/Contract:</label>
          <select onchange="state.futures.symbol_filter.contract_month=this.value;renderFuturesView(document.getElementById('viewContainer'))">
            <option value="ALL" ${st.contract_month === "ALL" ? "selected" : ""}>ALL CONTRACTS</option>
            ${(meta.contracts || []).map((c) => `<option value="${c}" ${c === st.contract_month ? "selected" : ""}>${c}</option>`).join("")}
          </select>
        </div>
        <div class="filter-group" title="Same as this sheet's 'Symbol:' filter cell in Excel (e.g. OGDC).">
          <label>Symbol:</label>
          <select onchange="state.futures.symbol_filter.base_symbol=this.value;recordSymbolSearch(this.value);renderFuturesView(document.getElementById('viewContainer'))">
            <option value="ALL" ${st.base_symbol === "ALL" ? "selected" : ""}>ALL SYMBOLS</option>
            ${(meta.base_symbols || []).map((s2) => `<option value="${s2}" ${s2 === st.base_symbol ? "selected" : ""}>${s2}</option>`).join("")}
          </select>
        </div>
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = renderFuturesComparisonTableCard(
      "SYMBOL FILTER — ALL DATES FOR SELECTED CONTRACT & SYMBOL",
      `Month/Contract: ${st.contract_month} • Symbol: ${st.base_symbol} • Days auto to contract expiry (last Friday; 25 Dec → 24 Dec) (${comp.rows_count} Date rows, Latest Trading Date First)`,
      comp.rows
    );
  } else if (f.subtab === "annualized_comparison") {
    const st = f.annualized_comparison;
    const qs = new URLSearchParams({
      view_mode: "annualized_comparison",
      selected_date: st.selected_date,
      apply_rolling: String(f.apply_rolling),
    });
    const comp = await apiGet(`/api/futures/comparison?${qs.toString()}`);

    filterBarHtml = `
      <div class="filter-bar">
        ${dateCtrl("annualized_comparison", st)}
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = renderFuturesComparisonTableCard(
      "ANNUALIZED COMPARISON — ALL SYMBOLS & CONTRACTS",
      `Selected Date: ${fmtDate(comp.selected_date)}${resolvedNote(comp)} (${comp.rows_count} ${plural1339(comp.rows_count,'Row')}) • Latest trading date first; Annualized % ascending within each date • Days auto to contract expiry (last Friday; 25 Dec → 24 Dec)`,
      comp.rows
    );
  } else if (f.subtab === "date_filter") {
    const st = f.date_filter;
    const qs = new URLSearchParams({
      view_mode: "date_filter",
      selected_date: st.selected_date,
      apply_rolling: String(f.apply_rolling),
    });
    const comp = await apiGet(`/api/futures/comparison?${qs.toString()}`);

    filterBarHtml = `
      <div class="filter-bar">
        ${dateCtrl("date_filter", st)}
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = renderFuturesComparisonTableCard(
      "DATE FILTER — FULL DAY COMPARISON",
      `Selected Date: ${fmtDate(comp.selected_date)}${resolvedNote(comp)} (${comp.rows_count} ${plural1339(comp.rows_count,'Row')}) • Latest trading date first; Annualized % ascending within each date • Days auto to contract expiry (last Friday; 25 Dec → 24 Dec)`,
      comp.rows
    );
  } else if (f.subtab === "future_symbol_summary") {
    const st = f.future_symbol_summary;
    const res = await apiGet(`/api/futures/symbol-summary?contract_symbol=${encodeURIComponent(st.contract_symbol)}&apply_rolling=${f.apply_rolling}`);

    filterBarHtml = `
      <div class="filter-bar">
        <div class="filter-group" title="Same as this sheet's 'Symbol / Item:' filter cell in Excel (e.g. AGHA-OCT).">
          <label>Symbol / Item:</label>
          <select onchange="state.futures.future_symbol_summary.contract_symbol=this.value;renderFuturesView(document.getElementById('viewContainer'))">
            <option value="ALL" ${st.contract_symbol === "ALL" ? "selected" : ""}>ALL CONTRACT SYMBOLS</option>
            ${(meta.contract_symbols || []).map((cs) => `<option value="${cs}" ${cs === st.contract_symbol ? "selected" : ""}>${cs}</option>`).join("")}
          </select>
        </div>
        <div class="filter-group">
          <label>Date Window:</label>
          <select onchange="state.futures.apply_rolling=(this.value==='true');renderFuturesView(document.getElementById('viewContainer'))">
            <option value="true" ${f.apply_rolling ? "selected" : ""}>Active rolling window (latest imported dates)</option>
            <option value="false" ${!f.apply_rolling ? "selected" : ""}>All imported dates</option>
          </select>
        </div>
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">FUTURE SYMBOL SUMMARY — ALL RETAINED DATES</div>
            <div class="card-subtitle">Symbol / Item: <b>${res.selected_contract_symbol}</b> (${res.rows_count} Trading Days) • Latest trading date first • Change = CLOSE − PR_CL</div>
          </div>
        </div>
        <div class="table-wrap futures-fit13158">
          <table class="data-table futures-summary13158">
            <colgroup><col style="width:10.5%"><col style="width:8.5%"><col style="width:8.5%"><col style="width:8.5%"><col style="width:8.5%"><col style="width:8.5%"><col style="width:8.5%"><col style="width:12%"><col style="width:12%"><col style="width:8%"><col style="width:6.5%"></colgroup>
            <thead>
              <tr><th>DATE</th><th class="num">PR_CL</th><th class="num">OPEN</th><th class="num">High</th><th class="num">LOW</th><th class="num">AVG</th><th class="num">CLOSE</th><th class="num" title="Ready Volume">Ready Vol</th><th class="num" title="Future Volume">Future Vol</th><th class="num" title="Future vs Ready Volume (%)">F/R Vol %</th><th class="num">Change</th></tr>
            </thead>
            <tbody>
              ${TableDisplay.newestFirst(res.rows, r => r.DATE).map((r) => `
                <tr>
                  <td><b>${fmtDate(r.DATE)}</b></td>
                  <td class="num">${fmtNum(r.PR_CL)}</td>
                  <td class="num">${fmtNum(r.OPEN)}</td>
                  <td class="num">${fmtNum(r.High)}</td>
                  <td class="num">${fmtNum(r.LOW)}</td>
                  <td class="num">${fmtNum(r.AVG)}</td>
                  <td class="num">${fmtNum(r.CLOSE)}</td>
                  <td class="num">${r.READY_VOLUME==null?'N/A':fmtInt(r.READY_VOLUME)}</td>
                  <td class="num">${fmtInt(r.VOLUME)}</td>
                  <td class="num">${r.FUTURE_VS_READY_PCT==null?'N/A':fmtPct(r.FUTURE_VS_READY_PCT,false)}</td>
                  <td class="num ${pnlClass(r.Change)}">${fmtNum(r.Change)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  } else if (f.subtab === "date_summary") {
    const st = f.date_summary;
    const res = await apiGet(`/api/futures/date-summary?selected_date=${encodeURIComponent(st.selected_date)}&apply_rolling=${f.apply_rolling}`);

    filterBarHtml = `
      <div class="filter-bar">
        ${dateCtrl("date_summary", st)}
        ${exportBtnHtml}
      </div>
    `;
    contentHtml = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">DATE SUMMARY — ALL SYMBOLS FOR SELECTED DATE</div>
            <div class="card-subtitle">Selected Date: <b>${fmtDate(res.selected_date)}</b>${resolvedNote(res)} (${res.rows_count} Futures Contracts) • Latest trading date first; symbol ascending within each date • Change = CLOSE − PR_CL</div>
          </div>
        </div>
        <div class="table-wrap futures-fit13158">
          <table class="data-table futures-date13158">
            <colgroup><col style="width:10%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:7.5%"><col style="width:11%"><col style="width:11%"><col style="width:8%"><col style="width:7.5%"></colgroup>
            <thead>
              <tr><th>DATE</th><th>SYMBOL</th><th class="num">PR_CL</th><th class="num">OPEN</th><th class="num">High</th><th class="num">LOW</th><th class="num">AVG</th><th class="num">CLOSE</th><th class="num" title="Ready Volume">Ready Vol</th><th class="num" title="Future Volume">Future Vol</th><th class="num" title="Future vs Ready Volume (%)">F/R Vol %</th><th class="num">Change</th></tr>
            </thead>
            <tbody>
              ${TableDisplay.newestFirst(res.rows, r => r.DATE).map((r) => `
                <tr>
                  <td>${fmtDate(r.DATE)}</td>
                  <td><b>${r.SYMBOL}</b></td>
                  <td class="num">${fmtNum(r.PR_CL)}</td>
                  <td class="num">${fmtNum(r.OPEN)}</td>
                  <td class="num">${fmtNum(r.High)}</td>
                  <td class="num">${fmtNum(r.LOW)}</td>
                  <td class="num">${fmtNum(r.AVG)}</td>
                  <td class="num">${fmtNum(r.CLOSE)}</td>
                  <td class="num">${r.READY_VOLUME==null?'N/A':fmtInt(r.READY_VOLUME)}</td>
                  <td class="num">${fmtInt(r.VOLUME)}</td>
                  <td class="num">${r.FUTURE_VS_READY_PCT==null?'N/A':fmtPct(r.FUTURE_VS_READY_PCT,false)}</td>
                  <td class="num ${pnlClass(r.Change)}">${fmtNum(r.Change)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    ${futuresTabs1324(f.subtab)}
    ${filterBarHtml}
    ${contentHtml}
  `;
  } catch(error) {
    if(currentViewRender(container,ticket))container.innerHTML=futuresTabs1324(f.subtab)+`<section class="card"><h3>Futures data unavailable</h3><p>${escapeHtml(error.message)}</p><button class="btn btn-secondary" onclick="renderFuturesView(document.getElementById('viewContainer'))">Retry</button></section>`;
  } finally {
    if(currentViewRender(container,ticket))container.removeAttribute('aria-busy');
  }

}

function renderFuturesComparisonTableCard(title, subtitle, rows) {
  const displayRows = TableDisplay.newestFirst(rows, r => r.trade_date);
  return `
    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">${title}</div>
          <div class="card-subtitle">${subtitle}</div>
        </div>
      </div>
      <div class="table-wrap futures-fit13158">
        <table class="data-table futures-comp13158">
          <colgroup><col style="width:8%"><col style="width:6.5%"><col style="width:7%"><col style="width:7%"><col style="width:7%"><col style="width:9%"><col style="width:9%"><col style="width:7%"><col style="width:7%"><col style="width:7%"><col style="width:6.5%"><col style="width:6%"><col style="width:7%"><col style="width:6%"></colgroup>
          <thead>
            <tr>
              <th>Date</th><th>Symbol</th><th title="Contract/Month">Contract</th>
              <th class="num" title="Current Value">Current</th><th class="num" title="Future Value">Future</th>
              <th class="num" title="Ready Volume">Ready Vol</th><th class="num" title="Future Volume">Future Vol</th><th class="num" title="Future vs Ready Volume (%)">F/R Vol %</th><th class="num">High</th><th class="num">Low</th>
              <th class="num" title="Difference">Diff</th><th class="num" title="Difference %">Diff %</th>
              <th class="num">Days</th><th class="num" title="Annualized %">Annual. %</th>
            </tr>
          </thead>
          <tbody>
            ${displayRows.map((r) => `
              <tr>
                <td><b>${fmtDate(r.trade_date)}</b></td>
                <td><b>${r.symbol}</b></td>
                <td><span class="badge badge-blue">${r.contract}</span></td>
                <td class="num">${fmtNum(r.current_value)}</td>
                <td class="num">${fmtNum(r.future_value)}</td>
                <td class="num">${r.ready_volume==null?'N/A':fmtInt(r.ready_volume)}</td>
                <td class="num">${fmtInt(r.future_volume)}</td>
                <td class="num">${r.future_vs_ready_pct==null?'N/A':fmtPct(r.future_vs_ready_pct,false)}</td>
                <td class="num">${fmtNum(r.high)}</td>
                <td class="num">${fmtNum(r.low)}</td>
                <td class="num ${pnlClass(r.difference)}">${r.difference > 0 ? "+" : ""}${fmtNum(r.difference)}</td>
                <td class="num ${pnlClass(r.difference_pct)}">${fmtPct(r.difference_pct, false)}</td>
                <td class="num" title="${r.rule_date?'Expiry: '+fmtDate(r.rule_date):'Expiry: N/A'}">${r.days}${r.rule_date?`<small class="last-contract-date1324">${fmtDate(r.rule_date)}</small>`:``}</td>
                <td class="num ${pnlClass(r.annualized_pct)}">${fmtPct(r.annualized_pct, false)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

// ============================================================================
// 07. MODULE D: TECHNICAL ANALYSIS, SETUP GENERATOR & 36-TICKER DASHBOARD
// ============================================================================
function formatCompactIndicatorValue(indName, valStr) {
  if (!valStr) return "N/A";
  if (indName.includes("EMA 200") && valStr.includes(";")) {
    return valStr.replace("; ", "<br><span style='color:var(--text-muted);font-size:10.5px;'>") + "</span>";
  }
  if (indName.includes("VWAP") && valStr.includes("|")) {
    return valStr.replace(" | ", "<br>");
  }
  return valStr;
}

async function renderTechnicalLegacy(container) {
  const ticket = beginViewRender(container);
  const t = state.technical;
  let bodyHtml = "";

  if (t.subtab === "ideas_and_analyst") {
    const qsIdeas = new URLSearchParams({
      scope_or_sector: state.ideas.scope_or_sector,
      direction: state.ideas.direction,
      query: state.ideas.query,
      limit: "5",
    });
    const [ideasRes, filtersMeta, analystRes] = await Promise.all([
      apiGet(`/api/intelligence/trading-ideas?${qsIdeas.toString()}`),
      apiGet("/api/intelligence/filters"),
      apiGet(`/api/intelligence/automated-analyst/${encodeURIComponent(state.analyst.symbol)}?action=${encodeURIComponent(state.analyst.action)}`),
    ]);
    bodyHtml = `
      ${buildTradingIdeasCardHtml(ideasRes, filtersMeta)}
      ${buildAutomatedAnalystCardHtml(analystRes)}
    `;
  } else if (t.subtab === "museForecast") {
    const qs = new URLSearchParams({ scope: "core36" });
    if (t.signalFilter && t.signalFilter !== "ALL") qs.set("signal_filter", t.signalFilter);
    const fc = await apiGet(`/api/technical/muse-forecast?${qs.toString()}`);
    state.technical.forecastItems = fc.items;
    const sortInd1355 = (k) => { const st = state.technical.forecastSort || {}; return st.key === k ? (st.dir === 1 ? "▲" : "▼") : ""; };

    bodyHtml = `
      <div class="filter-bar">
        <div class="filter-group">
          <label>Search Ticker:</label>
          <input type="text" id="uniSearchInput" value="${t.search}" placeholder="Type full symbol freely — filters live, never auto-enters (e.g. ATRL, MLCF or MLF)..." style="width:230px;" oninput="onUniverseSearchInput(this.value)" />
          <span id="uniVisibleCount" style="color:var(--text-muted);font-size:11px;">${fc.count} / ${fc.count}</span>
        </div>
        <div class="filter-group">
          <label>Signal Filter:</label>
          <select onchange="state.technical.signalFilter=this.value;renderTechnicalView(document.getElementById('viewContainer'))">
            <option value="ALL" ${t.signalFilter === "ALL" ? "selected" : ""}>ALL SIGNALS (${fc.count})</option>
            <option value="BUY" ${t.signalFilter === "BUY" ? "selected" : ""}>BUY</option>
            <option value="HOLD / NEUTRAL" ${t.signalFilter === "HOLD / NEUTRAL" ? "selected" : ""}>HOLD / NEUTRAL</option>
            <option value="SELL" ${t.signalFilter === "SELL" ? "selected" : ""}>SELL</option>
            <option value="SHORT SELL" ${t.signalFilter === "SHORT SELL" ? "selected" : ""}>SHORT SELL</option>
          </select>
        </div>
        <div style="margin-left:auto;font-size:12px;color:var(--text-muted)">Based on prices through ${fmtDate(fc.as_of)}</div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Muse Forecast — Core 36-Ticker Forecast Matrix</div>
            <div class="card-subtitle">Same 36 stocks as the screener, with the next level, backtested odds for the current signal and a short-term bias. No price is predicted — click any ticker row to open its deep dive.</div>
          </div>
        </div>
        ${screenerSummary1351(fc.items)}
        <div class="table-wrap">
          <table class="data-table" id="uniSummaryTable" style="border-collapse:separate;border-spacing:0;font-size:11.8px">
            <thead>
              <tr>
                <th data-sort="symbol" onclick="forecastSort1355('symbol')" style="cursor:pointer;position:sticky;left:0;background:#152544;z-index:4;box-shadow:1px 0 0 var(--separator-color)" title="Click a row to open the deep dive. History shown on hover.">Symbol <span class="screener-sort-ind">${sortInd1355("symbol")}</span></th>
                <th class="num" data-sort="close" onclick="forecastSort1355('close')" style="cursor:pointer" title="Latest close in PKR">Close (PKR) <span class="screener-sort-ind">${sortInd1355("close")}</span></th>
                <th class="num" data-sort="chg" onclick="forecastSort1355('chg')" style="cursor:pointer" title="Day change vs previous close">Chg % <span class="screener-sort-ind">${sortInd1355("chg")}</span></th>
                <th class="num" data-sort="rsi" onclick="forecastSort1355('rsi')" style="cursor:pointer" title="Wilder RSI(14)">RSI(14) <span class="screener-sort-ind">${sortInd1355("rsi")}</span></th>
                <th data-sort="zone" onclick="forecastSort1355('zone')" style="cursor:pointer" title="OVERSOLD below 30 · WEAK 30–45 · NEUTRAL 45–55 · STRONG 55–70 · OVERBOUGHT above 70">RSI Zone <span class="screener-sort-ind">${sortInd1355("zone")}</span></th>
                <th class="num" data-sort="score" onclick="forecastSort1355('score')" style="cursor:pointer" title="9-factor composite score">Score <span class="screener-sort-ind">${sortInd1355("score")}</span></th>
                <th class="num" data-sort="nextLevel" onclick="forecastSort1355('nextLevel')" style="cursor:pointer" title="Next daily pivot level in the signal's direction: R2 above R1 for a BUY, S2 below S1 for a SELL/SHORT SELL, nearest of R1/S1 otherwise">Next level <span class="screener-sort-ind">${sortInd1355("nextLevel")}</span></th>
                <th class="num" data-sort="daysToLevel" onclick="forecastSort1355('daysToLevel')" style="cursor:pointer" title="Distance to the next level divided by the average daily move of the last 20 sessions — roughly how many normal days the level is away">Days to level <span class="screener-sort-ind">${sortInd1355("daysToLevel")}</span></th>
                <th data-sort="odds" onclick="forecastSort1355('odds')" style="cursor:pointer" title="How often past sessions that fired this same 9-factor signal moved in the signal's direction 10 sessions later. Hover for 5 and 20 sessions. Samples overlap; not independent trades.">Backtested odds (10 sessions) <span class="screener-sort-ind">${sortInd1355("odds")}</span></th>
                <th data-sort="bias" onclick="forecastSort1355('bias')" style="cursor:pointer" title="Short-term bias from the RSI slope and MACD histogram slope over the last 5 sessions vs the 5 before">Bias <span class="screener-sort-ind">${sortInd1355("bias")}</span></th>
                <th title="Front-contract futures basis (futures minus ready, % of ready) and its 30-session z-score; bucket and backtested ready returns after past sessions in the same bucket">Basis (z-score)</th>
                <th data-sort="action" onclick="forecastSort1355('action')" style="cursor:pointer;position:sticky;right:0;background:#152544;z-index:4;box-shadow:-1px 0 0 var(--separator-color)" title="Combined signal">Action / Combined Signal <span class="screener-sort-ind">${sortInd1355("action")}</span></th>
              </tr>
            </thead>
            <tbody>
              ${forecastSortedItems1355(fc.items).map(forecastRow1355).join("")}
            </tbody>
          </table>
        </div>
        <p class="panels-note1321" style="margin:10px 4px 2px">How to read this: Next level is the nearest daily pivot in the signal's direction. Days to level divides that distance by the average daily move of the last 20 sessions. Backtested odds count past sessions where this stock fired the same 9-factor signal, then how often the close moved in the signal's direction 10 sessions later (5 and 20 sessions on hover); the samples overlap and are not independent trades, and futures eligibility uses today's status for all past bars. Bias compares the last 5 sessions with the 5 before on RSI and MACD histogram. Basis is the front-contract futures premium over ready with its 30-session z-score; the small line counts how often the ready close was higher 10 sessions after past days in the same basis bucket (extreme premium, extreme discount or normal). No price is predicted — past signals do not guarantee future moves. Save logs today's forecast in Saved predictions &amp; results, where it is scored after the next trading records.</p>
      </div>
    `;
  } else if (t.subtab === "core36" || t.subtab === "all531") {
    const scope = t.subtab === "core36" ? "core36" : "all";
    const qs = new URLSearchParams({ scope });
    if (t.signalFilter && t.signalFilter !== "ALL") qs.set("signal_filter", t.signalFilter);
    const uni = await apiGet(`/api/technical/universe?${qs.toString()}`);
    state.technical.screenerItems = uni.items;
    const sortInd1351 = (k) => { const st = state.technical.screenerSort || {}; return st.key === k ? (st.dir === 1 ? "▲" : "▼") : ""; };

    bodyHtml = `
      <div class="filter-bar">
        <div class="filter-group"><label for="screenerScope">Universe</label><select id="screenerScope" onchange="state.technical.subtab=this.value;renderTechnicalView(document.getElementById('viewContainer'))"><option value="core36" ${scope==='core36'?'selected':''}>Core 36 watchlist</option><option value="all531" ${scope==='all'?'selected':''}>All stocks</option></select></div>
        <div class="filter-group">
          <label>Search Ticker:</label>
          <input type="text" id="uniSearchInput" value="${t.search}" placeholder="Type full symbol freely — filters live, never auto-enters (e.g. ATRL, MLCF or MLF)..." style="width:230px;" oninput="onUniverseSearchInput(this.value)" />
          <span id="uniVisibleCount" style="color:var(--text-muted);font-size:11px;">${uni.count} / ${uni.count}</span>
        </div>
        <div class="filter-group">
          <label>Signal Filter:</label>
          <select onchange="state.technical.signalFilter=this.value;renderTechnicalView(document.getElementById('viewContainer'))">
            <option value="ALL" ${t.signalFilter === "ALL" ? "selected" : ""}>ALL SIGNALS (${uni.count})</option>
            <option value="BUY" ${t.signalFilter === "BUY" ? "selected" : ""}>BUY</option>
            <option value="HOLD / NEUTRAL" ${t.signalFilter === "HOLD / NEUTRAL" ? "selected" : ""}>HOLD / NEUTRAL</option>
            <option value="SELL" ${t.signalFilter === "SELL" ? "selected" : ""}>SELL</option>
            <option value="SHORT SELL" ${t.signalFilter === "SHORT SELL" ? "selected" : ""}>SHORT SELL</option>
          </select>
        </div>
        <div style="margin-left:auto;">
          <a class="btn btn-primary" href="/api/exports/generate/technical_xlsx" download>⬇ Export PSX_RSI_Pivot_Analysis.xlsx</a>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">${scope === "core36" ? "Core 36-Ticker Technical Matrix (with source ticker labels)" : `Full PSX Cash Equity Screener (${uni.count} ${plural1339(uni.count,'Symbol')})`}</div>
            <div class="card-subtitle">Click any ticker row to open its full 9-Factor Signal Deep-Dive, Daily/Weekly Pivots &amp; Interactive Chart</div>
          </div>
        </div>
        ${screenerSummary1351(uni.items)}
        <div class="table-wrap">
          <table class="data-table" id="uniSummaryTable" style="border-collapse:separate;border-spacing:0;font-size:11.8px">
            <thead>
              <tr>
                <th data-sort="symbol" onclick="screenerSort1351('symbol')" style="cursor:pointer;position:sticky;left:0;background:#152544;z-index:4;box-shadow:1px 0 0 var(--separator-color)" title="Click a row to open the deep dive. History shown on hover.">Symbol <span class="screener-sort-ind">${sortInd1351("symbol")}</span></th>
                <th class="num" data-sort="close" onclick="screenerSort1351('close')" style="cursor:pointer" title="Latest close in PKR">Close (PKR) <span class="screener-sort-ind">${sortInd1351("close")}</span></th>
                <th class="num" data-sort="chg" onclick="screenerSort1351('chg')" style="cursor:pointer" title="Day change vs previous close">Chg % <span class="screener-sort-ind">${sortInd1351("chg")}</span></th>
                <th class="num" data-sort="rsi" onclick="screenerSort1351('rsi')" style="cursor:pointer" title="Wilder RSI(14)">RSI(14) <span class="screener-sort-ind">${sortInd1351("rsi")}</span></th>
                <th data-sort="zone" onclick="screenerSort1351('zone')" style="cursor:pointer" title="OVERSOLD below 30 · WEAK 30–45 · NEUTRAL 45–55 · STRONG 55–70 · OVERBOUGHT above 70">RSI Zone <span class="screener-sort-ind">${sortInd1351("zone")}</span></th>
                <th class="num" data-sort="pivot" onclick="screenerSort1351('pivot')" style="cursor:pointer" title="Daily classic pivot">Daily P <span class="screener-sort-ind">${sortInd1351("pivot")}</span></th>
                <th class="num" data-sort="r1" onclick="screenerSort1351('r1')" style="cursor:pointer" title="Daily classic resistance 1">R1 <span class="screener-sort-ind">${sortInd1351("r1")}</span></th>
                <th class="num" data-sort="r2" onclick="screenerSort1351('r2')" style="cursor:pointer" title="Daily classic resistance 2">R2 <span class="screener-sort-ind">${sortInd1351("r2")}</span></th>
                <th class="num" data-sort="s1" onclick="screenerSort1351('s1')" style="cursor:pointer" title="Daily classic support 1">S1 <span class="screener-sort-ind">${sortInd1351("s1")}</span></th>
                <th class="num" data-sort="s2" onclick="screenerSort1351('s2')" style="cursor:pointer" title="Daily classic support 2">S2 <span class="screener-sort-ind">${sortInd1351("s2")}</span></th>
                <th class="num" data-sort="wpivot" onclick="screenerSort1351('wpivot')" style="cursor:pointer" title="Previous completed week pivot">Weekly P <span class="screener-sort-ind">${sortInd1351("wpivot")}</span></th>
                <th class="num" data-sort="toR1" onclick="screenerSort1351('toR1')" style="cursor:pointer" title="% distance from close up to daily R1 and down to daily S1">To R1 / S1 <span class="screener-sort-ind">${sortInd1351("toR1")}</span></th>
                <th class="num" data-sort="macd" onclick="screenerSort1351('macd')" style="cursor:pointer" title="MACD(12,26,9) line">MACD <span class="screener-sort-ind">${sortInd1351("macd")}</span></th>
                <th class="num" data-sort="macdSig" onclick="screenerSort1351('macdSig')" style="cursor:pointer" title="MACD signal line">MACD Sig <span class="screener-sort-ind">${sortInd1351("macdSig")}</span></th>
                <th class="num" data-sort="ema" onclick="screenerSort1351('ema')" style="cursor:pointer" title="Exponential moving averages 9 / 21 / 50">EMA 9/21/50 <span class="screener-sort-ind">${sortInd1351("ema")}</span></th>
                <th class="num" data-sort="adx" onclick="screenerSort1351('adx')" style="cursor:pointer" title="Trend strength; 20 or more is a trend">ADX(14) <span class="screener-sort-ind">${sortInd1351("adx")}</span></th>
                <th class="num" data-sort="score" onclick="screenerSort1351('score')" style="cursor:pointer" title="9-factor composite score">Score <span class="screener-sort-ind">${sortInd1351("score")}</span></th>
                <th data-sort="action" onclick="screenerSort1351('action')" style="cursor:pointer;position:sticky;right:0;background:#152544;z-index:4;box-shadow:-1px 0 0 var(--separator-color)" title="Combined signal">Action / Combined Signal <span class="screener-sort-ind">${sortInd1351("action")}</span></th>
              </tr>
            </thead>
            <tbody>
              ${screenerSortedItems1351(uni.items).map(screenerRow1351).join("")}
            </tbody>
          </table>
        </div>
        <p class="panels-note1321" style="margin:10px 4px 2px">Rules: BUY needs score +3 or more with close above EMA21. SELL at -2 or less. SHORT SELL at -5 or less, futures-eligible, ADX 20 or more with -DI above +DI. RSI zones: OVERSOLD below 30, WEAK 30–45, NEUTRAL 45–55, STRONG 55–70, OVERBOUGHT above 70. NO TRADE means the trade plan does not offer at least 1.5:1 reward-to-risk; SELL means reduce a holding, not open a short.</p>
      </div>
    `;
  } else if (t.subtab === "deep_dive") {
    const [res, analystRes] = await Promise.all([
      apiGet(`/api/technical/ticker/${encodeURIComponent(t.selectedSymbol)}?tail_bars=100`),
      apiGet(`/api/intelligence/automated-analyst/${encodeURIComponent(t.selectedSymbol)}`),
    ]);
    const lat = res.latest;
    if (!lat) {
      if (currentViewRender(container, ticket)) container.innerHTML = '<div class="card">No historical cash data is available for this symbol. Select another symbol from Section 07.</div>';
      return;
    }
    const sig = lat.signal;
    const dp = lat.daily_pivots;
    const wp = lat.weekly_pivots?.pivots || {};

    bodyHtml = `
      <div class="filter-bar">
        <div class="filter-group">
          <label>Type Any Imported Cash Ticker:</label>
          <input type="text" id="deepDiveSymbolInput" value="${t.selectedSymbol}" style="width:160px;font-weight:700;" onkeydown="if(event.key==='Enter')openTickerDeepDive(this.value)" />
          <button class="btn btn-primary" onclick="openTickerDeepDive(document.getElementById('deepDiveSymbolInput').value)">Load</button>
        </div>
        <div class="filter-group" style="flex-wrap:wrap;">
          <label title="Automatically ranks your most-searched symbols first!">Quick Select (Most Searched):</label>
          ${buildQuickSelectBarHtml(t.selectedSymbol, "openTickerDeepDive")}
        </div>
      </div>

      ${typeof previousSymbolLine1339==='function'?previousSymbolLine1339(t.selectedSymbol):''}
      <div class="card" style="line-height:1.8;">
        <b>History used:</b> ${fmtDate(lat.first_date)} → ${fmtDate(lat.latest_date)} • ${fmtInt(lat.bars_count)} ${plural1339(lat.bars_count,'session')} • <b>${escapeHtml(lat.data_freshness?.status || "UNKNOWN")}</b><br>
        Latest imported market session: ${fmtDate(lat.data_freshness?.market_latest_date)}. Chart trimming does not trim indicator history.<br>
        <b>RSI ${escapeHtml(lat.rsi_ytd_year || "current year")}:</b> ${fmtNum(lat.rsi_ytd_low?.value)}–${fmtNum(lat.rsi_ytd_high?.value)} • <b>Full-history RSI:</b> ${fmtNum(lat.rsi_history_low?.value)}–${fmtNum(lat.rsi_history_high?.value)}<br>
        History review flags: ${lat.history_quality?.large_close_changes_over_30pct ?? 0} large close changes; ${lat.history_quality?.zero_volume_sessions ?? 0} zero-volume sessions. Flags do not prove an error.<br>Rule strength is not a win probability. Corporate-action adjustment status is unverified. Same-date futures data is not broker approval to short.
      </div>
      <div class="grid-4">
        <div class="kpi-box">
          <div class="kpi-label">${res.display_label} • Last Close (${fmtDate(lat.latest_date)})</div>
          <div class="kpi-value">${fmtNum(lat.close)} PKR</div>
          <div class="kpi-sub ${pnlClass(lat.change_pct)}">Day Change: ${fmtNum(lat.change_val)} (${fmtPct(lat.change_pct, false)})</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Composite Signal (${sig.score > 0 ? "+" : ""}${sig.score} / 9; ${sig.valid_indicators ?? lat.valid_indicators ?? 0} valid)</div>
          <div class="kpi-value ${sig.score > 0 ? "pos" : (sig.score < 0 ? "neg" : "")}">${sig.trade_plan?.status === "VALID" ? sig.action : "NO OPENING TRADE"}</div>
          <div class="kpi-sub">Raw signal: ${sig.combined_signal} • Rule strength: ${sig.confidence}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Entry / Stop-Loss / Target Reference</div>
          <div class="kpi-value" style="font-size:15px;">E: ${fmtNum(sig.entry_reference)} | SL: ${fmtNum(sig.stop_loss_reference)}</div>
          <div class="kpi-sub">Target: ${fmtNum(sig.target_reference)} PKR • Gross R/R: ${sig.risk_reward}x</div><div class="kpi-sub"><b>${escapeHtml(sig.trade_plan?.status || "NO TRADE")}</b> — ${escapeHtml(sig.trade_plan?.reason || sig.invalidation || "")}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">VWAP &amp; EMA-200 Methodology Note</div>
          <div class="kpi-value" style="font-size:14px;">Typ. Price: ${fmtNum(lat.vwap_typical_daily)} | 20d VWAP: ${fmtNum(lat.vwap_rolling20)}</div>
          <div class="kpi-sub">${lat.bars_count} ${plural1339(lat.bars_count,'session')} • EMA200: ${lat.ema200_sufficient ? fmtNum(lat.ema200) : "N/A — fewer than 200 sessions; excluded in strict mode"}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">${res.display_label} — Price, Bollinger Bands (20,2), EMA 9/21/50 &amp; Wilder RSI(14) Chart</div>
            <div class="card-subtitle">Last ${res.series.length} sessions (${fmtDate(res.series[0]?.trade_date)} → ${fmtDate(lat.latest_date)}) • No future-data leakage</div>
          </div>
        </div>
        ${renderTechnicalSvgChart(res.series)}
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-header"><div class="card-title">9-Factor Explainable Indicator Dashboard</div></div>
          <div class="table-wrap">
            <table class="data-table compact-table">
              <thead>
                <tr>
                  <th style="width:22%;">Indicator</th>
                  <th class="num" style="width:26%;">Value</th>
                  <th style="width:24%;">Signal</th>
                  <th style="width:20%;">Actionable Advice</th>
                  <th class="num" style="width:8%;">Vote</th>
                </tr>
              </thead>
              <tbody>
                ${sig.indicator_breakdown.map((b) => `
                  <tr>
                    <td><b>${b.indicator}</b></td>
                    <td class="num" style="font-size:11.2px;">${formatCompactIndicatorValue(b.indicator, b.value)}</td>
                    <td><span class="badge ${b.vote > 0 ? "badge-green" : (b.vote < 0 ? "badge-red" : "badge-amber")}">${b.signal}</span></td>
                    <td>${b.advice}</td>
                    <td class="num ${pnlClass(b.vote)}"><b>${b.vote > 0 ? "+1" : b.vote}</b></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
          <div style="margin-top:10px;font-size:12px;color:var(--text-muted);">
            <b>Invalidation Rule:</b> ${sig.invalidation} • <b>Horizon:</b> ${sig.holding_horizon}
          </div>
        </div>

        <div class="card">
          <div class="card-header"><div class="card-title">Daily &amp; Previous-Completed-Week Pivot Levels</div></div>
          <div class="table-wrap">
            <table class="data-table compact-table">
              <thead>
                <tr><th>Level</th><th class="num">Daily Classic</th><th class="num">Daily Fibonacci</th><th class="num">Daily Camarilla</th><th class="num">Weekly Classic (${lat.weekly_pivots?.week_key || "Prev Wk"})</th></tr>
              </thead>
              <tbody>
                ${["R3", "R2", "R1", "P", "S1", "S2", "S3"].map((lvl) => `
                  <tr ${lvl === "P" ? 'style="background:rgba(56,189,248,0.12);font-weight:700;"' : ""}>
                    <td><b>${lvl === "P" ? "PIVOT (P)" : lvl}</b></td>
                    <td class="num">${fmtNum(dp.classic[lvl])}</td>
                    <td class="num">${fmtNum(dp.fibonacci[lvl])}</td>
                    <td class="num">${fmtNum(dp.camarilla[lvl])}</td>
                    <td class="num">${fmtNum(wp[lvl])}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      ${buildAutomatedAnalystCardHtml(analystRes)}
      ${historicalValidationControls(t.selectedSymbol, lat.first_date, lat.latest_date)}
    `;
  }

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <div class="subtabs">
      <button class="subtab-btn ${t.subtab === "core36" ? "active" : ""}" onclick="state.technical.subtab='core36';renderTechnicalView(document.getElementById('viewContainer'))">Core 36 watchlist</button>
      <button class="subtab-btn ${t.subtab === "ideas_and_analyst" ? "active" : ""}" onclick="state.technical.subtab='ideas_and_analyst';renderTechnicalView(document.getElementById('viewContainer'))">⚡ Trading Ideas Generator &amp; Automated Analyst</button>
      <button class="subtab-btn ${t.subtab === "deep_dive" ? "active" : ""}" onclick="state.technical.subtab='deep_dive';renderTechnicalView(document.getElementById('viewContainer'))">Ticker Deep-Dive &amp; Chart (${t.selectedSymbol})</button>
      <button class="subtab-btn ${t.subtab === "all531" ? "active" : ""}" onclick="state.technical.subtab='all531';renderTechnicalView(document.getElementById('viewContainer'))">All-symbol screener</button>
    </div>
    ${bodyHtml}
  `;
  if (t.subtab === "core36" || t.subtab === "all531" || t.subtab === "museForecast") applyUniverseClientFilter();
}

// Live client-side ticker filtering — typing NEVER triggers a submit or page
// re-render, so the full symbol can always be typed without losing focus.
/* Stock screener (07) presentation helpers. Signal logic and thresholds are
   unchanged; only how the 36/all-stocks table reads is changed here. */
function screenerRsiZone1351(r) {
  if (r === null || r === undefined || Number.isNaN(Number(r))) return "NO DATA";
  const v = Number(r);
  if (v <= 30) return "OVERSOLD";
  if (v < 45) return "WEAK";
  if (v < 55) return "NEUTRAL";
  if (v < 70) return "STRONG";
  return "OVERBOUGHT";
}
function screenerWhyPhrase1351(f) {
  const ind = f.indicator || "";
  const up = f.vote > 0;
  if (ind.indexOf("MACD") === 0) return up ? "MACD bullish" : "MACD bearish";
  if (ind.indexOf("RSI") === 0) return up ? "RSI oversold" : "RSI overbought";
  if (ind.indexOf("Bollinger") === 0) return up ? "upper Bollinger" : "lower Bollinger";
  if (ind.indexOf("EMA") === 0) return (up ? "above " : "below ") + ind;
  if (ind.indexOf("Daily TP") === 0) return up ? "above pivot" : "below pivot";
  if (ind.indexOf("ADX") === 0) return up ? "strong uptrend" : "strong downtrend";
  return ind;
}
function screenerWhy1351(item) {
  const bd = (item.signal && item.signal.indicator_breakdown) || [];
  const act = ((item.signal && item.signal.combined_signal) || "").toUpperCase();
  const dir = act === "BUY" ? 1 : (act === "SELL" || act === "SHORT SELL" ? -1 : 0);
  const nz = bd.filter((f) => f.vote !== 0 && f.vote !== null && f.vote !== undefined);
  let ordered;
  if (dir !== 0) {
    ordered = [...nz.filter((f) => Math.sign(f.vote) === dir), ...nz.filter((f) => Math.sign(f.vote) !== dir)];
  } else {
    const pos = nz.filter((f) => f.vote > 0), neg = nz.filter((f) => f.vote < 0);
    ordered = [];
    for (let i = 0; i < Math.max(pos.length, neg.length); i++) {
      if (pos[i]) ordered.push(pos[i]);
      if (neg[i]) ordered.push(neg[i]);
    }
  }
  return ordered.slice(0, 3).map(screenerWhyPhrase1351).join(" · ");
}
function screenerSortVal1351(it, key) {
  const dp = (it.daily_pivots && it.daily_pivots.classic) || {};
  const wp = (it.weekly_pivots && it.weekly_pivots.pivots) || {};
  const act = ((it.signal && it.signal.combined_signal) || "").toUpperCase();
  switch (key) {
    case "symbol": return it.symbol || "";
    case "close": return it.close;
    case "chg": return it.change_pct;
    case "rsi": return it.rsi14;
    case "zone": return it.rsi14;
    case "pivot": return dp.P;
    case "r1": return dp.R1;
    case "r2": return dp.R2;
    case "s1": return dp.S1;
    case "s2": return dp.S2;
    case "wpivot": return wp.P;
    case "toR1": return (dp.R1 != null && it.close) ? (dp.R1 - it.close) / it.close * 100 : null;
    case "macd": return it.macd;
    case "macdSig": return it.macd_sig;
    case "ema": return it.ema21;
    case "adx": return it.adx14;
    case "score": return it.signal ? it.signal.score : null;
    case "action": return { "BUY": 3, "HOLD / NEUTRAL": 2, "SELL": 1, "SHORT SELL": 0 }[act] ?? -1;
    default: return null;
  }
}
function screenerSortedItems1351(items) {
  const st = state.technical.screenerSort || { key: null, dir: -1 };
  if (!st.key) return items.slice();
  return items.slice().sort((a, b) => {
    const va = screenerSortVal1351(a, st.key), vb = screenerSortVal1351(b, st.key);
    if (va == null && vb == null) return 0;
    if (va == null) return 1;
    if (vb == null) return -1;
    if (typeof va === "string") return st.dir * va.localeCompare(vb);
    return st.dir * (va - vb);
  });
}
function screenerSort1351(key) {
  const st = state.technical.screenerSort || { key: null, dir: -1 };
  if (st.key === key) { st.dir = -st.dir; }
  else { st.key = key; st.dir = (key === "symbol" ? 1 : -1); }
  state.technical.screenerSort = st;
  const tb = document.querySelector("#uniSummaryTable tbody");
  if (tb) tb.innerHTML = screenerSortedItems1351(state.technical.screenerItems || []).map(screenerRow1351).join("");
  document.querySelectorAll("#uniSummaryTable th[data-sort]").forEach((th) => {
    const ind = th.querySelector(".screener-sort-ind");
    if (ind) ind.textContent = (th.getAttribute("data-sort") === key) ? (st.dir === 1 ? "▲" : "▼") : "";
  });
  applyUniverseClientFilter();
}
function screenerSummary1351(items) {
  let buy = 0, sell = 0, hold = 0, short = 0;
  let strongest = null, weakest = null, rsiMin = null, rsiMax = null;
  for (const it of items) {
    const a = ((it.signal && it.signal.combined_signal) || "").toUpperCase();
    if (a === "BUY") buy++;
    else if (a === "SELL") sell++;
    else if (a === "SHORT SELL") short++;
    else hold++;
    const s = it.signal ? it.signal.score : null;
    if (s !== null && s !== undefined) {
      if (!strongest || s > strongest.score) strongest = { sym: it.symbol, score: s };
      if (!weakest || s < weakest.score) weakest = { sym: it.symbol, score: s };
    }
    const r = it.rsi14;
    if (r !== null && r !== undefined && !Number.isNaN(Number(r))) {
      if (!rsiMin || r < rsiMin.r) rsiMin = { sym: it.symbol, r };
      if (!rsiMax || r > rsiMax.r) rsiMax = { sym: it.symbol, r };
    }
  }
  const fmtScore = (x) => x ? `${x.sym} ${x.score > 0 ? "+" : ""}${x.score}/9` : "—";
  return `<div style="font-size:12px;line-height:1.9"><span class="pos"><b>BUY ${buy}</b></span> · <span class="neg"><b>SELL ${sell}</b></span> · <b>HOLD ${hold}</b> · <span class="neg"><b>SHORT SELL ${short}</b></span> &nbsp;|&nbsp; Strongest: <b>${escapeHtml(fmtScore(strongest))}</b> · Weakest: <b>${escapeHtml(fmtScore(weakest))}</b> &nbsp;|&nbsp; RSI low: <b>${rsiMin ? escapeHtml(rsiMin.sym + " " + fmtNum(rsiMin.r)) : "—"}</b> · RSI high: <b>${rsiMax ? escapeHtml(rsiMax.sym + " " + fmtNum(rsiMax.r)) : "—"}</b></div>`;
}
function screenerRow1351(item) {
  const dp = item.daily_pivots.classic;
  const wp = item.weekly_pivots?.pivots || {};
  const act = item.signal.action;
  const bCls = act === "BUY" ? "badge-green" : (act === "SELL" || act === "SHORT SELL" ? "badge-red" : "badge-amber");
  const zone = screenerRsiZone1351(item.rsi14);
  const zoneCls = zone === "STRONG" ? "badge-green" : (zone === "OVERSOLD" || zone === "OVERBOUGHT" ? "badge-red" : (zone === "WEAK" ? "badge-amber" : ""));
  const rsi = item.rsi14;
  const rsiBar = (rsi === null || rsi === undefined) ? "" : `<div title="RSI(14) ${fmtNum(rsi)}" style="width:56px;height:6px;background:var(--bg-card-alt);border-radius:3px;overflow:hidden;margin-top:3px"><div style="width:${Math.max(0, Math.min(100, Number(rsi)))}%;height:100%;background:${zone === "OVERSOLD" || zone === "OVERBOUGHT" ? "var(--neg-red)" : (zone === "WEAK" ? "var(--warn-amber)" : "var(--pos-green)")}"></div></div>`;
  const toR1 = (dp.R1 != null && item.close) ? (dp.R1 - item.close) / item.close * 100 : null;
  const toS1 = (dp.S1 != null && item.close) ? (dp.S1 - item.close) / item.close * 100 : null;
  const why = screenerWhy1351(item);
  const tp = item.signal.trade_plan;
  let planHtml = "";
  if (tp) {
    if (tp.status === "VALID") planHtml = `<small class="pos">Trade plan valid · RR ${fmtNum(tp.risk_reward, 2)}:1</small>`;
    else if (tp.reason) planHtml = `<small title="${escapeHtml(tp.reason)}">No trade — ${escapeHtml(tp.reason)}</small>`;
  }
  const histTitle = `${fmtDate(item.first_date)} → ${fmtDate(item.latest_date)} · ${fmtInt(item.bars_count)} ${plural1339(item.bars_count,'session')} · ${item.data_freshness?.status || "UNKNOWN"}`;
  const stickyL = "position:sticky;left:0;background:var(--bg-card);z-index:2;box-shadow:1px 0 0 var(--separator-color)";
  const stickyR = "position:sticky;right:0;background:var(--bg-card);z-index:2;box-shadow:-1px 0 0 var(--separator-color);white-space:normal;min-width:200px";
  const emaCell = (v, lbl) => `<span style="color:var(--text-muted);font-size:10px">${lbl}&nbsp;</span>${v == null ? "—" : fmtNum(v, 1)}`;
  return `
                  <tr style="cursor:pointer" data-symbol="${item.symbol}" data-label="${item.display_label}" title="${escapeHtml(histTitle)}" onclick="openTickerDeepDive('${item.symbol}')">
                    <td style="${stickyL}"><b>${item.symbol}</b>${item.bars_count < 1000 ? ` <span class="badge badge-amber" title="Only ${fmtInt(item.bars_count)} sessions of history — indicators use less data than the 2,600+ session majority.">short history</span>` : ""}${item.company ? `<br><small style="color:var(--text-muted)">${escapeHtml(item.company)}</small>` : ""}</td>
                    <td class="num">${fmtNum(item.close)}</td>
                    <td class="num ${pnlClass(item.change_pct)}">${fmtPct(item.change_pct, false)}</td>
                    <td class="num">${fmtNum(item.rsi14)}${rsiBar}</td>
                    <td>${zoneCls ? `<span class="badge ${zoneCls}">${zone}</span>` : zone}</td>
                    <td class="num">${fmtNum(dp.P)}</td>
                    <td class="num">${fmtNum(dp.R1)}</td>
                    <td class="num">${fmtNum(dp.R2)}</td>
                    <td class="num">${fmtNum(dp.S1)}</td>
                    <td class="num">${fmtNum(dp.S2)}</td>
                    <td class="num">${fmtNum(wp.P)}</td>
                    <td class="num" title="Distance from close up to daily R1 and down to daily S1">${toR1 == null ? "—" : fmtPct(toR1, false)} / ${toS1 == null ? "—" : fmtPct(toS1, false)}</td>
                    <td class="num">${fmtNum(item.macd)}</td>
                    <td class="num">${fmtNum(item.macd_sig)}</td>
                    <td class="num">${emaCell(item.ema9, "9")} · ${emaCell(item.ema21, "21")} · ${emaCell(item.ema50, "50")}</td>
                    <td class="num">${fmtNum(item.adx14)}</td>
                    <td class="num ${pnlClass(item.signal.score)}">${item.signal.score > 0 ? "+" : ""}${item.signal.score}/9${(item.valid_indicators ?? 9) < 9 ? `<br><small>${item.valid_indicators} valid indicators</small>` : ""}</td>
                    <td style="${stickyR}"><span class="badge ${bCls}">${item.signal.combined_signal}</span>${why ? `<br><small style="color:var(--text-muted)">${escapeHtml(why)}</small>` : ""}${planHtml ? `<br>${planHtml}` : ""}</td>
                  </tr>
                `;
}
function forecastSortVal1355(it, key) {
  const f = it.forecast || {};
  const nl = f.next_level || {};
  const act = ((it.signal && it.signal.combined_signal) || "").toUpperCase();
  switch (key) {
    case "symbol": return it.symbol || "";
    case "close": return it.close;
    case "chg": return it.change_pct;
    case "rsi": return it.rsi14;
    case "zone": return it.rsi14;
    case "score": return it.signal ? it.signal.score : null;
    case "nextLevel": return (nl.pct == null ? null : Math.abs(nl.pct));
    case "daysToLevel": return f.days_to_level;
    case "odds": { const o = (f.odds && f.odds["10"]) || null; return (o && o.pct != null && o.n >= 10) ? o.pct : null; }
    case "bias": return { "Strengthening": 2, "Flat": 1, "Weakening": 0 }[(f.bias && f.bias.label) || "Flat"] ?? 1;
    case "action": return { "BUY": 3, "HOLD / NEUTRAL": 2, "SELL": 1, "SHORT SELL": 0 }[act] ?? -1;
    default: return null;
  }
}
function forecastSortedItems1355(items) {
  const st = state.technical.forecastSort || { key: null, dir: -1 };
  if (!st.key) return items.slice();
  return items.slice().sort((a, b) => {
    const va = forecastSortVal1355(a, st.key), vb = forecastSortVal1355(b, st.key);
    if (va == null && vb == null) return 0;
    if (va == null) return 1;
    if (vb == null) return -1;
    if (typeof va === "string") return st.dir * va.localeCompare(vb);
    return st.dir * (va - vb);
  });
}
function forecastSort1355(key) {
  const st = state.technical.forecastSort || { key: null, dir: -1 };
  if (st.key === key) { st.dir = -st.dir; }
  else { st.key = key; st.dir = (key === "symbol" ? 1 : -1); }
  state.technical.forecastSort = st;
  const tb = document.querySelector("#uniSummaryTable tbody");
  if (tb) tb.innerHTML = forecastSortedItems1355(state.technical.forecastItems || []).map(forecastRow1355).join("");
  document.querySelectorAll("#uniSummaryTable th[data-sort]").forEach((th) => {
    const ind = th.querySelector(".screener-sort-ind");
    if (ind) ind.textContent = (th.getAttribute("data-sort") === key) ? (st.dir === 1 ? "▲" : "▼") : "";
  });
  applyUniverseClientFilter();
}
function forecastOddsCell1355(f) {
  if (!f || !f.odds) return "—";
  const o10 = f.odds["10"];
  if (f.odds_note || o10.n < 10) return `<small title="${escapeHtml(f.odds_note || "")}">Too few cases (n=${o10.n})</small>`;
  const word = o10.direction === "down" ? "Down" : "Up";
  const avg = o10.avg_pct == null ? "" : ` · avg ${o10.avg_pct > 0 ? "+" : ""}${fmtNum(o10.avg_pct)}%`;
  const tip = [5, 10, 20].map((h) => {
    const o = f.odds[String(h)];
    return `${h} sessions: ${o.direction === "down" ? "Down" : "Up"} ${o.pct}% (n=${o.n}, avg ${o.avg_pct > 0 ? "+" : ""}${fmtNum(o.avg_pct)}%)`;
  }).join(" · ");
  return `<span title="${escapeHtml(tip)}"><b>${word} ${fmtNum(o10.pct)}%</b> <small style="color:var(--text-muted)">n=${o10.n}${avg}</small></span>`;
}
function forecastRow1355(item) {
  const f = item.forecast || {};
  const nl = f.next_level || {};
  const act = item.signal.action;
  const bCls = act === "BUY" ? "badge-green" : (act === "SELL" || act === "SHORT SELL" ? "badge-red" : "badge-amber");
  const zone = screenerRsiZone1351(item.rsi14);
  const zoneCls = zone === "STRONG" ? "badge-green" : (zone === "OVERSOLD" || zone === "OVERBOUGHT" ? "badge-red" : (zone === "WEAK" ? "badge-amber" : ""));
  const rsi = item.rsi14;
  const rsiBar = (rsi === null || rsi === undefined) ? "" : `<div title="RSI(14) ${fmtNum(rsi)}" style="width:56px;height:6px;background:var(--bg-card-alt);border-radius:3px;overflow:hidden;margin-top:3px"><div style="width:${Math.max(0, Math.min(100, Number(rsi)))}%;height:100%;background:${zone === "OVERSOLD" || zone === "OVERBOUGHT" ? "var(--neg-red)" : (zone === "WEAK" ? "var(--warn-amber)" : "var(--pos-green)")}"></div></div>`;
  const why = screenerWhy1351(item);
  const tp = item.signal.trade_plan;
  let planHtml = "";
  if (tp) {
    if (tp.status === "VALID") planHtml = `<small class="pos">Trade plan valid · RR ${fmtNum(tp.risk_reward, 2)}:1</small>`;
    else if (tp.reason) planHtml = `<small title="${escapeHtml(tp.reason)}">No trade — ${escapeHtml(tp.reason)}</small>`;
  }
  const histTitle = `${fmtDate(item.first_date)} → ${fmtDate(item.latest_date)} · ${fmtInt(item.bars_count)} ${plural1339(item.bars_count,'session')} · ${item.data_freshness?.status || "UNKNOWN"}`;
  const stickyL = "position:sticky;left:0;background:var(--bg-card);z-index:2;box-shadow:1px 0 0 var(--separator-color)";
  const stickyR = "position:sticky;right:0;background:var(--bg-card);z-index:2;box-shadow:-1px 0 0 var(--separator-color);white-space:normal;min-width:200px";
  const nextCell = (nl.level == null) ? "—" : `<b>${nl.level}</b> ${fmtNum(nl.price)}<br><small style="color:var(--text-muted)">${nl.pct > 0 ? "+" : ""}${fmtNum(nl.pct)}% ${nl.direction}</small>`;
  const daysCell = (f.days_to_level == null) ? "—" : `<span title="Average daily move ${fmtNum(f.avg_daily_move_pct)}% over the last 20 sessions">~${fmtNum(f.days_to_level, 1)} days</span>`;
  const bias = f.bias || {};
  const biasCls = bias.label === "Strengthening" ? "badge-green" : (bias.label === "Weakening" ? "badge-red" : "badge-amber");
  const biasCell = bias.label ? `<span class="badge ${biasCls}">${bias.label}</span>${bias.evidence ? `<br><small style="color:var(--text-muted)" title="${escapeHtml(bias.evidence)}">${escapeHtml(bias.evidence)}</small>` : ""}` : "—";
  const basis = f.basis || null;
  const basisCls = basis && basis.bucket === "extreme premium" ? "badge-green" : (basis && basis.bucket === "extreme discount" ? "badge-red" : "badge-amber");
  const basisOdds = basis && basis.odds && basis.odds["10"] ? basis.odds["10"] : null;
  const basisCell = basis ? `<span class="badge ${basisCls}" title="${escapeHtml(basis.method || "")}">${basis.basis_pct > 0 ? "+" : ""}${fmtNum(basis.basis_pct, 2)}% · z ${basis.basis_z > 0 ? "+" : ""}${fmtNum(basis.basis_z, 2)}</span><br><small style="color:var(--text-muted)">${escapeHtml(basis.bucket)}${basisOdds && basisOdds.pct_up != null ? ` · up ${fmtNum(basisOdds.pct_up, 1)}% after 10 sessions (n=${basisOdds.n}, avg ${basisOdds.avg_pct > 0 ? "+" : ""}${fmtNum(basisOdds.avg_pct, 2)}%)` : basisOdds ? ` · too few past cases (n=${basisOdds.n})` : ""}</small>` : "—";
  return `
                  <tr style="cursor:pointer" data-symbol="${item.symbol}" data-label="${item.display_label}" title="${escapeHtml(histTitle)}" onclick="openTickerDeepDive('${item.symbol}')">
                    <td style="${stickyL}"><b>${item.symbol}</b>${item.bars_count < 1000 ? ` <span class="badge badge-amber" title="Only ${fmtInt(item.bars_count)} sessions of history — indicators use less data than the 2,600+ session majority.">short history</span>` : ""}${item.company ? `<br><small style="color:var(--text-muted)">${escapeHtml(item.company)}</small>` : ""}</td>
                    <td class="num">${fmtNum(item.close)}</td>
                    <td class="num ${pnlClass(item.change_pct)}">${fmtPct(item.change_pct, false)}</td>
                    <td class="num">${fmtNum(item.rsi14)}${rsiBar}</td>
                    <td>${zoneCls ? `<span class="badge ${zoneCls}">${zone}</span>` : zone}</td>
                    <td class="num ${pnlClass(item.signal.score)}">${item.signal.score > 0 ? "+" : ""}${item.signal.score}/9${(item.valid_indicators ?? 9) < 9 ? `<br><small>${item.valid_indicators} valid indicators</small>` : ""}</td>
                    <td class="num">${nextCell}</td>
                    <td class="num">${daysCell}</td>
                    <td>${forecastOddsCell1355(f)}</td>
                    <td>${biasCell}</td>
                    <td>${basisCell}</td>
                    <td style="${stickyR}"><span class="badge ${bCls}">${item.signal.combined_signal}</span>${why ? `<br><small style="color:var(--text-muted)">${escapeHtml(why)}</small>` : ""}${planHtml ? `<br>${planHtml}` : ""}<br><button class="btn btn-secondary" style="margin-top:4px;padding:2px 8px;font-size:11px" onclick="event.stopPropagation();saveMuseForecast1355('${item.symbol}', this)">Save forecast</button></td>
                  </tr>
                `;
}
async function saveMuseForecast1355(sym, btn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  const orig = btn.textContent;
  btn.textContent = "Saving…";
  try {
    const r = await post139("forecasts/record", { symbol: sym });
    btn.textContent = "Saved";
    showToast(`Forecast saved for ${sym} — data as of ${fmtDate(r.as_of)}. See Saved predictions & results.`);
  } catch (e) {
    btn.disabled = false;
    btn.textContent = orig;
    showToast("Forecast NOT saved: " + e.message, true);
  }
}
function onUniverseSearchInput(val) {
  state.technical.search = val;
  applyUniverseClientFilter();
}

function applyUniverseClientFilter() {
  const q = (state.technical.search || "").trim().toUpperCase();
  const rows = document.querySelectorAll("#uniSummaryTable tbody tr");
  let visible = 0;
  let total = 0;
  rows.forEach((r) => {
    total++;
    const sym = (r.getAttribute("data-symbol") || "").toUpperCase();
    const lbl = (r.getAttribute("data-label") || "").toUpperCase();
    const hit =
      !q ||
      sym.includes(q) ||
      lbl.includes(q) ||
      (q === "MLF" && sym === "MLCF");
    r.style.display = hit ? "" : "none";
    if (hit) visible++;
  });
  const cEl = document.getElementById("uniVisibleCount");
  if (cEl) cEl.textContent = `${visible} / ${total}`;
}

function openTickerDeepDive(sym) {
  const clean0 = (sym || "ATRL").toUpperCase().trim();
  const clean = typeof resolveCurrentSymbol==='function'?resolveCurrentSymbol(clean0):clean0;
  recordSymbolSearch(clean);
  state.technical.selectedSymbol = clean;
  state.analyst.symbol = clean;
  state.technical.subtab = "deep_dive";
  if (state.currentView !== "technical") {
    switchView("technical");
  } else {
    renderTechnicalView(document.getElementById("viewContainer"));
  }
}

function renderTechnicalSvgChart(series) {
  if (!series || series.length < 2) return `<p>Insufficient bars to plot chart.</p>`;
  const w = 900, hPrice = 210, hRsi = 90, padL = 55, padR = 55, padT = 18;
  const totalH = hPrice + hRsi + 20;
  const plotW = w - padL - padR;
  const stepX = plotW / (series.length - 1);

  const highs = series.map((d) => d.bb_up || d.high);
  const lows = series.map((d) => d.bb_low || d.low);
  const minP = Math.min(...lows) * 0.985;
  const maxP = Math.max(...highs) * 1.015;
  const pH = hPrice - padT - 10;

  const yPrice = (val) => padT + pH - ((val - minP) / (maxP - minP || 1)) * pH;
  const linePts = (field) =>
    series
      .map((d, i) => (d[field] != null ? `${(padL + i * stepX).toFixed(1)},${yPrice(d[field]).toFixed(1)}` : null))
      .filter(Boolean)
      .join(" ");

  const rsiTop = hPrice + 10;
  const rsiH = hRsi - 25;
  const yRsi = (val) => rsiTop + rsiH - (val / 100) * rsiH;
  const rsiPts = series
    .map((d, i) => (d.rsi14 != null ? `${(padL + i * stepX).toFixed(1)},${yRsi(d.rsi14).toFixed(1)}` : null))
    .filter(Boolean)
    .join(" ");

  return `
    <svg viewBox="0 0 ${w} ${totalH}" style="width:100%;height:310px;background:#070c18;border-radius:7px;border:1px solid var(--border-color);">
      <polyline fill="none" stroke="rgba(148,163,184,0.45)" stroke-dasharray="3,3" stroke-width="1.2" points="${linePts("bb_up")}" />
      <polyline fill="none" stroke="rgba(148,163,184,0.45)" stroke-dasharray="3,3" stroke-width="1.2" points="${linePts("bb_low")}" />
      <polyline fill="none" stroke="#f59e0b" stroke-width="1.5" points="${linePts("ema50")}" />
      <polyline fill="none" stroke="#a855f7" stroke-width="1.5" points="${linePts("ema21")}" />
      <polyline fill="none" stroke="#38bdf8" stroke-width="2.2" points="${linePts("close")}" />
      <text x="${padL}" y="14" fill="#38bdf8" font-size="10">Close (Blue) • EMA21 (Purple) • EMA50 (Amber) • Bollinger Bands (Dashed) [${fmtNum(minP)} – ${fmtNum(maxP)} PKR]</text>

      <line x1="${padL}" y1="${yRsi(70)}" x2="${w - padR}" y2="${yRsi(70)}" stroke="rgba(244,63,94,0.4)" stroke-dasharray="3,3" />
      <line x1="${padL}" y1="${yRsi(30)}" x2="${w - padR}" y2="${yRsi(30)}" stroke="rgba(16,185,129,0.4)" stroke-dasharray="3,3" />
      <polyline fill="none" stroke="#03D815" stroke-width="1.8" points="${rsiPts}" />
      <text x="${padL}" y="${rsiTop + 10}" fill="#03D815" font-size="10">Wilder RSI(14) — Overbought 70 / Oversold 30</text>
      ${series.map((d,i)=>{const tip=`${fmtDate(d.trade_date)} · Close ${fmtNum(d.close)} PKR · RSI ${fmtNum(d.rsi14)} · EMA21 ${fmtNum(d.ema21)} · EMA50 ${fmtNum(d.ema50)}`;return `<rect data-chart-tip1329="${escapeHtml(tip)}" role="img" aria-label="${escapeHtml(tip)}" tabindex="${i%10===0||i===series.length-1?'0':'-1'}" x="${padL+i*stepX-stepX/2}" y="${padT}" width="${stepX}" height="${totalH-padT-10}" fill="transparent"/>`;}).join('')}
    </svg>
  `;
}

// ============================================================================
// 08. DATA QUALITY & LEGACY RECONCILIATION
// ============================================================================
async function renderReconciliationView(container) {
  const ticket = beginViewRender(container);
  const data = await apiGet("/api/reconciliation");
  const leg = data.legacy_reconciliation;
  const dq = data.data_quality;

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <div class="section-heading"><div><h2>Data checks, with evidence</h2><p>Reference parity is limited to the historical workbook scope shown below. Missing references are not a pass.</p></div></div>
    <section class="card"><h3>Why keep Data Quality?</h3><p>SQLite integrity checks the database file—not whether dates or prices are correct. Date checks detect swapped-date duplicates; reconciliation compares imported records with available references.</p><button class="btn btn-secondary" onclick="switchView('settings')">Open date scan &amp; backups</button></section>
    <div class="check-grid">
      ${Object.entries(leg).map(([key,result])=>`<section class="card"><div class="eyebrow">${escapeHtml(key.replaceAll('_',' '))}</div><h3 class="${result.status==='MATCH'?'pos':result.status==='DISCREPANCY'?'neg':''}">${escapeHtml(result.status.replaceAll('_',' '))}</h3><p>${escapeHtml(result.scope || result.reason)}</p><p>${fmtInt(result.checked_rows || 0)} ${plural1339(result.checked_rows || 0,'row')} checked${result.mismatches_count!==undefined ? ` · ${fmtInt(result.mismatches_count)} differences` : ''}</p><details><summary>View comparison evidence</summary><pre class="doc-viewer">${escapeHtml(JSON.stringify(result,null,2))}</pre></details></section>`).join('')}
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Unmatched Futures Contracts (No Same-Date Cash Close)</div>
            <div class="card-subtitle">Total across dataset: ${dq.unmatched_futures_contracts.count} contract-date rows • Displayed as N/A without date backfilling</div>
          </div>
        </div>
        <div class="table-wrap" style="max-height:320px;overflow-y:auto;">
          <table class="data-table">
            <thead><tr><th>Date</th><th>Contract Symbol</th><th>Base Symbol</th><th>Contract</th><th class="num">Future Close</th><th>Current Cash Value</th></tr></thead>
            <tbody>
              ${TableDisplay.newestFirst(dq.unmatched_futures_contracts.items, u => u.trade_date).map((u) => `
                <tr>
                  <td>${fmtDate(u.trade_date)}</td><td><b>${u.contract_symbol}</b></td><td>${u.base_symbol}</td><td>${u.contract_month}</td>
                  <td class="num">${fmtNum(u.future_close)}</td><td><span class="badge badge-amber">N/A (No Same-Date Cash Row)</span></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Indicator History Sufficiency Check</div>
            <div class="card-subtitle">${dq.indicator_history_checks.note}</div>
          </div>
        </div>
        <div class="table-wrap" style="max-height:320px;overflow-y:auto;">
          <table class="data-table">
            <thead><tr><th>Symbol</th><th class="num">Sessions Count</th><th>First Date</th><th>Last Date</th><th>Status</th></tr></thead>
            <tbody>
              ${TableDisplay.newestFirst(dq.indicator_history_checks.tickers_under_26_bars, t => t.last_date).map((t) => `
                <tr>
                  <td><b>${t.symbol}</b></td><td class="num">${t.bars_count}</td><td>${fmtDate(t.first_date)}</td><td>${fmtDate(t.last_date)}</td>
                  <td><span class="badge badge-amber">&lt; 26 Bars (Insufficient for MACD)</span></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
}

// ============================================================================
// 09. EXPORTS, REPORTS, DOCUMENTATION & VERIFIED SKILLS
// ============================================================================
async function renderExportsView(container) {
  const ticket = beginViewRender(container);
  const meta = await apiGet('/api/docs');
  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `<div class="section-heading"><div><h2>Export your work</h2><p>Generated from your current database. Accounts remain separate; futures use each worksheet’s saved filters.</p></div></div>
    <div class="workflow-grid">${[
      ['Top 5 volume register','Ranked rates, volumes and trades.','top5_xlsx'],
      ['Account 91404','Isolated account workbook and audit sheets.','account_91404_xlsx'],
      ['Account 91269','Isolated account workbook and audit sheets.','account_91269_xlsx'],
      ['Futures analysis','Seven visible worksheets plus hidden source data.','futures_xlsx'],
      ['Technical analysis','Indicators, pivots and ticker history.','technical_xlsx']
    ].map(([name,desc,key])=>`<section class="card workflow-card"><h3>${name}</h3><p>${desc}</p><a class="btn btn-primary" href="${key==='futures_xlsx'?futuresExportUrl():'/api/exports/generate/'+key}" download>Download Excel</a></section>`).join('')}</div>
    <section class="card"><details><summary>Setup &amp; help</summary><div class="docs-links">${meta.docs.map(d=>`<button class="btn btn-secondary" onclick="loadReleaseDoc('${escapeHtml(d.name)}')">${escapeHtml(d.name)}</button>`).join('')}</div><pre id="releaseDoc" class="doc-viewer">Choose a document.</pre></details></section>`;
}
async function loadReleaseDoc(name) {
  const doc = await apiGet('/api/docs/'+encodeURIComponent(name));
  document.getElementById('releaseDoc').textContent = doc.content;
}

// ============================================================================
// 10. SETTINGS, RULE VERSIONING & SQLITE BACKUP
// ============================================================================
async function renderSettingsView(container) {
  const ticket = beginViewRender(container);
  const data = await apiGet("/api/settings", false);
  const s = data.settings;
  const rules = data.rule_versions || [];
  const cs = data.cloud_sync || {};

  if (!currentViewRender(container, ticket)) return;
  container.innerHTML = `
    <div class="card card-hero">
      <div class="card-header">
        <div>
          <div class="card-title">Cloud persistence &amp; sync</div>
          <div class="card-subtitle">Status: <b class="${cs.health === "ACTIVE" ? "pos" : "warn"}">${cs.provider || "Local Mode"}</b> ${cs.repo ? `• Repo: <b>${cs.repo}</b> (${cs.branch})` : ""}${cs.last_push ? ` • Last push: <span style="color:var(--text-muted);">${fmtDate(cs.last_push)}</span>` : ""}${cs.last_push_sha ? ` • SHA: <code>${String(cs.last_push_sha).slice(0, 7)}</code>` : ""}</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          ${renderSyncButtons(cs)}
        </div>
      </div>
      <details class="secondary-note1312"><summary>Storage &amp; backup details</summary><div>
        ${['turso','postgres'].includes(cs.backend) ? 'Direct remote persistence is enabled. Private connection credentials stay on the server. A successful import or settings response confirms a remote database commit—not a GitHub snapshot upload. For independent backups, follow the PostgreSQL export instructions in README.md and save the export to your USB. Keep original uploads separately.' : 'Local SQLite development mode. Serverless deployments require remote database connection settings.'}
      </div></details>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Configurable Financial &amp; Technical Parameters</div>
            <div class="card-subtitle">Active Rule Version: <b>v${s.rule_version || 1}</b> • Saving creates an immutable entry in calculation_rules</div>
          </div>
          <button class="btn btn-primary" onclick="saveSettings()">💾 Save Settings</button>
        </div>
        <table class="data-table">
          <tbody>
            <tr><td><b>Sell commission at or below PKR 54</b></td><td>PKR 0.0175 per share (fixed)</td></tr>
            <tr><td><b>Sell commission above PKR 54</b></td><td>0.0325% of sell value (fixed)</td></tr>
            <tr><td><label for="set_sst_rate"><b>Sindh Sales Tax (SST) Rate (Decimal, 0.13 = 13%)</b></label></td><td><input type="number" step="0.01" id="set_sst_rate" value="${s.sst_rate}" /></td></tr>
            <tr><td><label for="set_fut_months"><b>Futures Rolling Retention Window (Months)</b></label></td><td><input type="number" step="1" id="set_fut_months" value="${s.futures_rolling_months ?? s.futures_rolling_retention_months ?? 2}" /></td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Database Backup &amp; Restore</div>
            <div class="card-subtitle">${['turso','postgres'].includes(cs.backend) ? 'Database connection' : 'Database integrity'}: <b class="${data.db_integrity.ok ? "pos" : "neg"}">${data.db_integrity.ok ? (['turso','postgres'].includes(cs.backend) ? "Connected (not a full integrity audit)" : "PRAGMA integrity_check = OK") : "FAILED"}</b> • Path: ${data.db_integrity.db_path}</div>
          </div>
          ${['turso','postgres'].includes(cs.backend) ? '<a class="btn btn-success" href="https://console.aiven.io/" target="_blank" rel="noopener noreferrer">Open database console</a>' : '<button class="btn btn-success" onclick="createManualBackup()">+ Create New Backup (.zip)</button>'}
        </div>
        ${['turso','postgres'].includes(cs.backend) ? '<p style="white-space:normal;line-height:1.7;">Backups are downloaded outside Vercel. Use the PostgreSQL export instructions in README.md; save the export to your USB. To restore, import into a new database, verify it, then switch server credentials. Do not overwrite the active database.</p>' : ''}
        <div class="table-wrap" ${['turso','postgres'].includes(cs.backend) ? 'style="display:none"' : ''}>
          <table class="data-table">
            <thead><tr><th>Backup Archive</th><th>Created at (PKT)</th><th class="num">Size</th><th>Integrity</th><th>Actions</th></tr></thead>
            <tbody>
              ${data.backups.length===0?`<tr><td colspan="5">${['turso','postgres'].includes(cs.backend) ? 'Backups are downloaded outside Vercel. Use the PostgreSQL export instructions in README.md; save the export to your USB. To restore, import into a new database, verify it, then switch server credentials. This avoids overwriting the active database.' : 'No local backups yet. Create and download an independent backup.'}</td></tr>`:''}
              ${TableDisplay.newestFirst(data.backups, b => b.created_at).map((b) => `
                <tr>
                  <td><b>${escapeHtml(b.zip_filename)}</b><br><span style="color:var(--text-muted);font-size:10.5px;">SHA256: ${(b.db_sha256 || "").slice(0, 16)}...</span></td>
                  <td>${fmtDate(b.created_at || "")}</td>
                  <td class="num">${fmtInt(b.zip_size_bytes)} B</td>
                  <td><span class="badge ${b.integrity_ok ? "badge-green" : "badge-red"}">${b.integrity_ok ? "VERIFIED" : "ERR"}</span></td>
                  <td>
                    <a class="btn btn-secondary" style="padding:3px 8px;font-size:11px;" href="/api/backups/download/${encodeURIComponent(b.zip_filename)}" download>Download</a>
                    <button class="btn btn-secondary" style="padding:3px 8px;font-size:11px;" onclick="restoreBackup('${b.zip_filename}')">Restore</button>
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Date Normalization &amp; Integrity Scanner</div>
          <div class="card-subtitle">Proposes corrections for a limited class of day/month-swapped rows. Review the dry-run evidence first — nothing changes until you confirm. A clean scan does not prove every historical date is correct.</div>
        </div>
        <button class="btn btn-primary" onclick="scanDateNormalization()" ${['turso','postgres'].includes(cs.backend)?'disabled title="Full-history maintenance scans are disabled on serverless remote database mode"':''}>🔎 Scan for Swapped Dates</button>
      </div>
      <div id="dateRepairResults" style="color:var(--text-muted);font-size:12.5px;">
        ${['turso','postgres'].includes(cs.backend) ? 'Bulk heuristic scans/repairs are disabled in remote mode. Source-verified XLSX import date protection remains active. Download an independent backup before offline maintenance.' : 'Click Scan to inspect the supported canonical date tables.'} The scanner uses unambiguous dates as anchors to identify swap candidates and duplicate artifacts. Review the plan against source files before applying. A verified online backup and audit record are kept; changed data requires a fresh scan. Reapplying a completed plan makes no further changes.
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <div>
          <div class="card-title">Calculation Rule Version History (calculation_rules)</div>
          <div class="card-subtitle">Audit trail of formula and threshold parameter changes</div>
        </div>
      </div>
      ${rules.length === 0 ? `<p style="color:var(--text-muted);">Using baseline v1 calculation rules. Any parameter changes saved above will be logged here with version numbers and timestamps.</p>` : `
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th class="num">ID</th><th>Version</th><th>Rule Note</th><th>Effective Date</th><th>Timestamp</th><th>Parameters</th></tr></thead>
            <tbody>
              ${TableDisplay.newestFirst(rules, r => r.created_at || r.effective_from).map((r) => `
                <tr>
                  <td class="num">#${r.id}</td>
                  <td><span class="badge badge-blue">v${r.version}</span></td>
                  <td><b>${r.rule_name}</b></td>
                  <td>${fmtDate(r.effective_from)}</td>
                  <td>${fmtDate(r.created_at || "")}</td>
                  <td class="cell-wrap" style="font-family:var(--font-mono);font-size:11px;">${escapeHtml(r.parameters_json)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `}
    </div>
  `;
}

async function saveSettings() {
  const updates = {
    sst_rate: Number(document.getElementById("set_sst_rate").value),
    futures_rolling_retention_months: Number(document.getElementById("set_fut_months").value),
  };
  const saved = await checkedMutation("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ updates, notes: "Updated via Settings UI" }),
  });
  clearClientCache();
  syncNotice(saved, "Settings saved; new rule version recorded.");
  renderSettingsView(document.getElementById("viewContainer"));
}

async function createManualBackup() {
  await checkedMutation("/api/backups/create", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ label: "manual_snapshot", include_raw_archive: false }),
  });
  showToast("SQLite online backup created and verified with SHA-256.");
  renderSettingsView(document.getElementById("viewContainer"));
}

async function triggerCloudSyncNow() {
  const res = await fetch("/api/cloud-sync/sync-now", { method: "POST" });
  const out = await res.json();
  if (["turso","postgres"].includes(out.backend) && out.saved) {
    clearClientCache();
    showToast("Remote database connection verified. Changes are committed directly to the remote database.");
  } else if (out.pushed) {
    clearClientCache();
    showToast(`✓ Synced latest_cloud_sync.db.gz (${fmtInt(out.size_bytes)} B) to GitHub (Commit ${out.commit_sha.slice(0, 7)}) — cloud save confirmed. Existing workers may need Reload cloud data; keep an independent backup.`);
  } else if (out.error) {
    showToast(`⚠ GitHub push failed: ${out.error}\n(Local snapshot saved — use 'Download Updated latest_cloud_sync.db.gz' if needed.)`, true);
  } else {
    showToast(out.message || "Local .db.gz snapshot created.", !out.local_snapshot_updated);
  }
  if (state.currentView === "settings") renderSettingsView(document.getElementById("viewContainer"));
  if (state.currentView === "import") renderImportCenter(document.getElementById("viewContainer"));
}

async function restoreBackup(zipFilename) {
  if (!confirm("Restore this backup? A safety backup is created first. The restored database must then be saved to the cloud.")) return;
  const res = await fetch("/api/backups/restore", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ zip_filename: zipFilename }),
  });
  if (res.ok) {
    clearClientCache();
    syncNotice(await res.json(), `Database restored from ${zipFilename}; safety backup saved.`);
    renderSettingsView(document.getElementById("viewContainer"));
  } else {
    showToast((await res.json()).detail || "Backup restore failed.", true);
  }
}

let _dateRepairPlan = null;

async function scanDateNormalization() {
  const box = document.getElementById("dateRepairResults");
  box.innerHTML = `<span style="color:var(--text-muted);">Scanning all dated tables…</span>`;
  try {
    const res = await fetch("/api/admin/date-normalization/plan", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    const plan = await res.json();
    _dateRepairPlan = plan;
    const t = plan.totals;
    let html = `<div style="color:var(--text-main);font-weight:600;margin-bottom:6px;">${t.candidates === 0
      ? "✅ No repair candidates found by this scanner. This does not prove every date is correct."
      : `⚠ Found <b>${fmtInt(t.candidates)}</b> polluted row(s): ${fmtInt(t.move)} to flip to their true date, ${fmtInt(t.duplicate_drop)} duplicate-pollution row(s) to drop, ${fmtInt(t.conflict)} conflict(s) to resolve.`}</div>`;
    html += `<table class="data-table"><thead><tr><th>Table</th><th>Anchor window (day&gt;12 proofs)</th><th class="num">Rows</th><th class="num">Polluted</th><th class="num">Flip</th><th class="num">Drop dup</th><th class="num">Conflicts</th><th>Sample</th></tr></thead><tbody>`;
    for (const sec of plan.tables) {
      const sample = (sec.samples || []).slice(0, 2).map((s) => `${s.from} → ${s.to} <span style="color:var(--text-muted);">(${s.action})</span>`).join("<br>");
      html += `<tr><td><b>${sec.table}</b></td><td>${sec.anchors ? `${fmtDate(sec.anchors.min)} → ${fmtDate(sec.anchors.max)}` : "—"}</td><td class="num">${fmtInt(sec.total_rows)}</td><td class="num">${fmtInt(sec.candidates)}</td><td class="num">${fmtInt(sec.move)}</td><td class="num">${fmtInt(sec.duplicate_drop)}</td><td class="num">${fmtInt(sec.conflict)}</td><td style="font-size:10.5px;">${sample}</td></tr>`;
    }
    html += `</tbody></table>`;
    if (t.candidates > 0) {
      html += `<div style="margin-top:10px;"><button class="btn btn-success" onclick="applyDateNormalization()">✔ Apply Repair (${fmtInt(t.candidates)} ${plural1339(t.candidates,'row')})</button> <span style="font-size:11.5px;color:var(--text-muted);">One transaction • DB copy kept before applying • audit-logged • idempotent (re-scan afterwards shows 0)</span></div>`;
    }
    box.innerHTML = html;
  } catch (e) {
    console.error(e);
    box.innerHTML = `<span style="color:var(--neg-red);">Scan failed: ${e.message}</span>`;
  }
}

async function applyDateNormalization() {
  const t = _dateRepairPlan ? _dateRepairPlan.totals : null;
  const n = t ? fmtInt(t.candidates) : "?";
  if (!confirm(`Apply the date-normalization repair to ${n} polluted row(s)?\n• A copy of the database is saved first\n• Everything runs in one transaction, logged in the audit trail\n• You may re-upload the clean .xlsx yearbooks afterwards (optional) to re-verify values`)) return;
  const box = document.getElementById("dateRepairResults");
  box.innerHTML = `<span style="color:var(--text-muted);">Applying repair…</span>`;
  try {
    const res = await fetch("/api/admin/date-normalization/apply", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirm: true, plan_token: _dateRepairPlan?.plan_token }) });
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    const out = await res.json();
    clearClientCache();
    syncNotice(out, `Date repair applied: ${fmtInt(out.applied_count)} rows fixed (${out.idempotent_check}).`);
    _dateRepairPlan = null;
    await scanDateNormalization();
  } catch (e) {
    console.error(e);
    box.innerHTML = `<span style="color:var(--neg-red);">Apply failed: ${e.message}</span>`;
  }
}

document.querySelectorAll(".nav-btn[data-view]").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

window.addEventListener("DOMContentLoaded", bootWorkspace);

// Password-free startup, accessibility, independent exports and mobile shell.
const viewTickets = new WeakMap();
function beginViewRender(container) { const token = {}; viewTickets.set(container, token); return token; }
function currentViewRender(container, token) { return container.isConnected && viewTickets.get(container) === token; }
function futuresExportUrl() {
  const keys = ['monthly_comparison','month_filter','symbol_filter','annualized_comparison','date_filter','future_symbol_summary','date_summary'];
  const filters = {apply_rolling: state.futures.apply_rolling};
  keys.forEach(key => { const {date_manual, ...values} = state.futures[key]; filters[key] = values; });
  filters.symbol_filter.selected_date = 'ALL';
  return '/api/exports/generate/futures_xlsx?sheet_filters='+encodeURIComponent(JSON.stringify(filters));
}
async function checkedMutation(url, options) {
  const res = await fetch(url, options);
  const data = await res.json();
  if (!res.ok) { showToast(data.detail || 'Request failed.', true); throw new Error(data.detail || 'Request failed'); }
  return data;
}
function syncNotice(result, message) {
  const sync = result.cloud_sync;
  if (sync?.saved && ['turso','postgres'].includes(sync?.backend)) showToast(message+' Saved directly to the remote database.');
  else if (sync?.pushed) showToast(message+' Cloud save confirmed.');
  else if (sync) showToast(message+' NOT confirmed in cloud. Download a snapshot from Settings. '+(sync.error || sync.message || ''), true);
  else showToast(message);
}
async function reloadCloudData() {
  if (!confirm('Refresh database views? In remote database mode this clears view caches without copying or replacing the database.')) return;
  try {
    const result = await checkedMutation('/api/cloud-sync/reload', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({confirm:true})});
    clearClientCache();
    showToast(['turso','postgres'].includes(result.backend) ? 'Database views refreshed.' : (result.pulled ? 'Latest cloud snapshot loaded.' : (result.reason || 'No snapshot loaded.')), !['turso','postgres'].includes(result.backend) && !result.pulled);
    await refreshCurrentView();
  } catch (_) { /* checkedMutation displayed the reason */ }
}
function toggleMenu(force) {
  const open = force ?? !document.body.classList.contains('menu-open');
  document.body.classList.toggle('menu-open',open);
  document.getElementById('menuToggle').setAttribute('aria-expanded',String(open));
  document.querySelector('.drawer-backdrop').hidden = !open;
  if (open) document.querySelector('.sidebar-nav button.active')?.focus();
}
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && document.body.classList.contains('menu-open')) { toggleMenu(false); document.getElementById('menuToggle').focus(); }
  if (event.key === 'Tab' && document.body.classList.contains('menu-open')) {
    const buttons = [...document.querySelectorAll('.sidebar button')];
    if (event.shiftKey && document.activeElement===buttons[0]) {event.preventDefault();buttons.at(-1).focus();}
    else if (!event.shiftKey && document.activeElement===buttons.at(-1)) {event.preventDefault();buttons[0].focus();}
  }
});
function setTheme(theme) {
  document.documentElement.dataset.theme = theme === 'dark' ? 'dark' : 'light';
  document.querySelectorAll('[data-mode-toggle]').forEach(button => {
    button.textContent = theme === 'dark' ? 'Light mode' : 'Dark mode';
  });
}
function toggleTheme() {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('psx_theme', theme); } catch (_) {}
  setTheme(theme);
}
function setDesign(design) {
  const enabled = design === 'neumorphic';
  document.documentElement.dataset.design = enabled ? 'neumorphic' : 'classic';
  document.querySelectorAll('[data-design-toggle]').forEach(button => {
    button.textContent = `Neumorphism: ${enabled ? 'On' : 'Off'}`;
    button.setAttribute('aria-pressed', String(enabled));
  });
}
function toggleDesign() {
  const design = document.documentElement.dataset.design === 'neumorphic' ? 'classic' : 'neumorphic';
  try { localStorage.setItem('psx_design', design); } catch (_) {}
  setDesign(design);
}
async function bootWorkspace() {
  setTheme(document.documentElement.dataset.theme || 'dark');
  setDesign(document.documentElement.dataset.design);
  await verifyWorkspaceFreshness(false);
  await switchView('overview');
  updateSystemStatus();
  setInterval(() => { if (!document.hidden && !state.commitInFlight && !state.stagedBatch && !state.uploadInFlight) refreshIfCloudChanged(); }, 300000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && !state.commitInFlight && !state.stagedBatch && !state.uploadInFlight) refreshIfCloudChanged(); });
}
async function updateSystemStatus() {
  try {
    const result = await apiGet('/api/system/status', false);
    const integrity = result.database_integrity.ok;
    document.querySelector('.status-pill').dataset.connection = integrity ? 'ready' : 'unavailable';
    document.getElementById('sidebarDbStatus').textContent = ['turso','postgres'].includes(result.cloud_sync.backend) ? (integrity ? 'Database: connected' : 'Database: unavailable') : (integrity ? 'SQLite integrity: OK' : 'SQLite integrity: FAILED');
    document.getElementById('sidebarLastImport').textContent = 'Cloud: '+result.cloud_sync.health+' · Reference parity checked separately';
  } catch (_) {document.getElementById('sidebarDbStatus').textContent='Database unavailable';document.querySelector('.status-pill').dataset.connection='unavailable';}
}
// Add accessible names to existing legacy controls; date input locale is supplemented by a fixed-format readout.
let enhancementQueued = false;
const observer = new MutationObserver(() => {
  if (enhancementQueued) return;
  enhancementQueued = true;
  requestAnimationFrame(() => { enhanceWorkspace(); enhancementQueued=false; });
});
observer.observe(document.getElementById('appShell'), {childList:true,subtree:true});
function enhanceWorkspace() {
  const root = document.getElementById('viewContainer');
  if (!root) return;
  root.querySelectorAll('input,select,textarea').forEach((el,index)=> {
    if (!el.id) el.id='control-'+index;
    const group = el.closest('.filter-group');
    const label = group?.querySelector('label') || el.closest('tr')?.querySelector('label');
    if (label && !label.querySelector('input')) label.htmlFor=el.id;
    if (!el.getAttribute('aria-label') && !document.querySelector(`label[for="${CSS.escape(el.id)}"]`) && !el.closest('label')) el.setAttribute('aria-label', el.placeholder || (el.closest('tr')?.cells[0]?.textContent.trim()) || (el.type==='file'?'Choose files':'Worksheet filter'));
    if (el.type==='date' && !group?.querySelector('.date-readout')) {
      if (!el.nextElementSibling?.classList.contains('date-readout')) {
        const readout=document.createElement('span'); readout.className='date-readout'; el.after(readout);
      }
      const readout=el.nextElementSibling, text=fmtDate(el.value);
      if (readout.textContent!==text) readout.textContent=text;
    }
  });
  root.querySelectorAll('.table-wrap').forEach(el=>{el.tabIndex=0;el.setAttribute('role','region');el.setAttribute('aria-label','Scrollable data table');});
  root.querySelectorAll('table:not(.table-wrap table)').forEach(table=>{
    if (table.querySelector('#set_sst_rate')) table.classList.add('settings-table');
    const wrapper=document.createElement('div');wrapper.className='table-wrap';wrapper.tabIndex=0;wrapper.setAttribute('role','region');wrapper.setAttribute('aria-label','Scrollable data table');table.replaceWith(wrapper);wrapper.append(table);
  });
  root.querySelectorAll('table.data-table thead th').forEach(th=>th.setAttribute('scope','col'));
  // Preserve implicit option values before formatting their visible date labels.
  root.querySelectorAll('option').forEach(option=>{if(!option.hasAttribute('value'))option.value=option.value;});
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  let node;const edits=[];
  while ((node=walker.nextNode())) {
    if (node.parentElement.closest('pre,code,script,style,textarea,[data-raw]')) continue;
    if (/\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4}/.test(node.nodeValue)) {
      const text=node.nodeValue.replace(/\b\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))?\b|\b\d{2}-\d{2}-\d{4}\b/g,fmtDate);
      if (text!==node.nodeValue) edits.push([node,text]);
    }
  }
  edits.forEach(([n,text])=>n.nodeValue=text);
  if (typeof enhanceDisplay1311==='function') enhanceDisplay1311(root);
  progressiveReveal13178(root);
}
// v1.3.178: top cards paint first; below-fold cards reveal in rAF
// batches (data already in DOM, so scrolling down is instant) and
// long tables get content-visibility via CSS. No data is deferred.
function progressiveReveal13178(root){
  const cards=[...root.querySelectorAll(':scope > .card, :scope > section.card')].filter(c=>!c.dataset.prog13178);
  cards.forEach((c,i)=>{c.dataset.prog13178='1'; if(i>=2)c.classList.add('prog-pending13178');});
  const pending=cards.filter(c=>c.classList.contains('prog-pending13178'));
  if(!pending.length)return;
  let i=0; const step=()=>{const end=Math.min(i+3,pending.length);
    for(;i<end;i++)pending[i].classList.remove('prog-pending13178');
    if(i<pending.length)requestAnimationFrame(step);};
  requestAnimationFrame(step);
}

async function renderLatestBadge(view) {
  const dates = await apiGet('/api/data-dates');
  if (state.currentView !== view) return;
  const key = ({top5:'top5',futures:'futures',technical:'cash',market:'cash',performance:'cash',highlow:'cash',monthlysector:'cash',monthlyindex:'cash',acc91404:'broker91404',acc91269:'broker91269'})[view] || 'latest';
  let badge = document.getElementById('moduleLatestBadge');
  if (!badge) {badge = document.createElement('span');badge.id='moduleLatestBadge';badge.className='badge badge-green';document.getElementById('viewTitle').after(badge);}
  const accId = view==='acc91404' ? '91404' : view==='acc91269' ? '91269' : null;
  if (accId) {
    const broker = dates['broker'+accId], trade = dates['acc'+accId];
    badge.textContent = broker ? 'Broker '+fmtDate(broker)+(trade ? ' · Trade summary '+fmtDate(trade) : '') : 'No imported data';
    badge.title = 'Broker statement latest date (primary) and account trade-summary latest date. Each dataset retains its own coverage.';
  } else {
    badge.textContent = dates[key] ? 'Auto → Latest: '+fmtDate(dates[key]) : 'No imported data';
    badge.title = 'Latest imported date for this module (not the computer date). Each dataset retains its own coverage.';
  }
}

async function verifyWorkspaceFreshness(force=false) {
  if (state.freshnessInFlight) return state.freshnessInFlight;
  state.freshnessInFlight = (async () => {
    let result;
    try {
      const response = await fetch('/api/system/freshness?force='+force, {cache:'no-store'});
      if (!response.ok) throw new Error('HTTP '+response.status);
      result = await response.json();
    } catch (error) { result = {status:'UNVERIFIED',changed:false,message:'Cloud freshness could not be checked. Displayed data may be old. '+error.message}; }
    result.browserChanged = !!result.changed || (state.lastSnapshotId !== null && result.snapshot_id && state.lastSnapshotId !== result.snapshot_id);
    if (result.browserChanged) state.apiCache = {};
    if (result.snapshot_id) state.lastSnapshotId = result.snapshot_id;
    state.freshnessStatus = result.status;
    const notice = document.getElementById('dataFreshnessNotice');
    const versionChanged = result.version && result.version !== document.querySelector('meta[name="psx-build-version"]')?.content;
    if (notice) {
      notice.classList.toggle('hidden', ['CURRENT','LOCAL'].includes(result.status) && !versionChanged);
      notice.classList.toggle('connection-warning1313', !['CURRENT','LOCAL'].includes(result.status));
      notice.textContent = versionChanged ? 'A newer dashboard build is deployed. Reload this page to update the interface.' : (result.message || '');
    }
    return result;
  })();
  try { return await state.freshnessInFlight; } finally { state.freshnessInFlight = null; }
}
async function refreshIfCloudChanged() {
  // Date gate (v1.3.85): only re-render the visible view when the data it shows
  // actually moved. Same view→date-key mapping as renderLatestBadge; the
  // "before" snapshot is the /api/data-dates value cached when this view was
  // last rendered, read before verifyWorkspaceFreshness because that call
  // clears the client cache on a change. Any uncertainty (no cached dates,
  // dates fetch failed) re-renders, as before — the only change then is that
  // the automatic refresh stays silent (no toast). Toasts remain for the
  // user-initiated refreshCurrentView and for real errors.
  const key = ({top5:'top5',futures:'futures',technical:'cash',market:'cash',performance:'cash',highlow:'cash',monthlysector:'cash',monthlyindex:'cash',acc91404:'broker91404',acc91269:'broker91269'})[state.currentView] || 'latest';
  const beforeDates = state.apiCache['/api/data-dates'];
  const beforeKeyDate = beforeDates ? beforeDates[key] : undefined;
  const result = await verifyWorkspaceFreshness(false);
  if (result.browserChanged && !state.commitInFlight && !state.stagedBatch && !state.uploadInFlight) {
    const afterDates = await apiGet('/api/data-dates', false).catch(() => null);
    if (beforeKeyDate === undefined || !afterDates || beforeKeyDate !== afterDates[key]) {
      clearClientCache();
      await switchView(state.currentView);
    } else {
      renderLatestBadge(state.currentView).catch(() => {});
    }
    updateSystemStatus();
  }
}
function exportCurrentModule() {
  if (state.currentView==='market' && state.market.tab==='sectorIntelligence') {exportSectorIntelligence1336();return;}
  if (state.currentView==='market' && state.market.tab==='highLow') {exportAnalytics1335('high');return;}
  if (state.currentView==='market' && state.market.tab==='monthlyPerformance') {exportAnalytics1335(analytics1335.monthlyView);return;}
  if (state.currentView==='market' && state.market.tab==='symbolChart') {exportAnalytics1335('chart');return;}
  if (['highlow','monthlysector','monthlyindex'].includes(state.currentView)){exportAnalytics1335(({highlow:'high',monthlysector:'sector',monthlyindex:'index'})[state.currentView]);return;}
  if (state.currentView === 'market' && state.market.tab === 'comparison') {exportComparison1333();return;}
  if (state.currentView === 'market' && state.market.tab === 'dailySummary') {exportDailySummary1331();return;}
  if (state.currentView === 'performance') {exportPerformance1325();return;}
  const account = state.currentView === 'acc91404' ? '91404' : state.currentView === 'acc91269' ? '91269' : null;
  const key = account ? 'account_'+account+'_xlsx' : ({top5:'top5_xlsx',technical:'technical_xlsx'})[state.currentView];
  if (state.currentView === 'futures') {window.location.href=futuresExportUrl();return;}
  if (key) {window.location.href='/api/exports/generate/'+key;return;}
  showToast('Download from the Top 5, Account, Futures or Technical module. Full database backups are in Settings and Backup.');
}


function historicalValidationControls(symbol, first, latest) {
  return `<div class="card" style="line-height:1.7;">
    <div class="card-title">Historical Rule Audit — ${escapeHtml(symbol)} (long-only)</div>
    <p>Tests fixed BUY rules chronologically, using earlier history for warm-up. Not a trained prediction model or a proof of future profit. Runs only when requested.</p>
    <div class="filter-bar" style="flex-wrap:wrap;">
      <label>Start <input id="validationStart" type="date" value="${first}" /></label>
      <label>End <input id="validationEnd" type="date" value="${latest}" /></label>
      <label>Holding sessions <input id="validationHorizon" type="number" min="1" max="60" value="10" style="width:70px;" /></label>
      <label>Fees each side (bps) <input id="validationFees" type="number" min="0" max="200" step="0.1" value="10" style="width:70px;" /></label>
      <label>Slippage each side (bps) <input id="validationSlippage" type="number" min="0" max="200" step="0.1" value="10" style="width:70px;" /></label>
      <button class="btn btn-primary" id="validationRun" onclick="runHistoricalValidation()">Run historical audit</button>
    </div>
    <p>10 bps = 0.10%. Defaults are illustrative, not verified broker charges. Minimum structural gross R/R is 1.5. One hypothetical position at a time. Maximum 6,000 sessions.</p>
    <div id="validationResult" aria-live="polite"></div>
  </div>`;
}
async function runHistoricalValidation() {
  const box=document.getElementById('validationResult'), button=document.getElementById('validationRun');
  const symbol=state.technical.selectedSymbol;
  const q=new URLSearchParams({horizon:document.getElementById('validationHorizon').value,fees_bps:document.getElementById('validationFees').value,slippage_bps:document.getElementById('validationSlippage').value});
  for(const [key,id] of [['start','validationStart'],['end','validationEnd']]) if(document.getElementById(id).value) q.set(key,document.getElementById(id).value);
  button.disabled=true;box.textContent='Running chronological rule audit…';
  try {
    const r=await apiGet(`/api/technical/validation/${encodeURIComponent(symbol)}?${q}`,false), m=r.summary;
    if(!box.isConnected)return;
    box.innerHTML=`<b>${escapeHtml(r.status)}</b><p>${escapeHtml(r.method)}</p>
      <p>Closed trades: ${fmtInt(m.closed_trades)} • Win rate after assumed costs: ${m.win_rate_pct===null?'N/A':fmtNum(m.win_rate_pct)+'%'} • Mean net return/trade: ${m.mean_net_return_pct===null?'N/A':fmtNum(m.mean_net_return_pct)+'%'}<br>
      Hypothetical compounded trade return: ${m.compounded_trade_return_pct===null?'N/A':fmtNum(m.compounded_trade_return_pct)+'%'} • Trade-close drawdown (not intratrade): ${m.trade_close_drawdown_pct===null?'N/A':fmtNum(m.trade_close_drawdown_pct)+'%'}</p>
      <p>${escapeHtml(m.sample_warning || "")} Unresolved positions excluded: ${fmtInt(m.unresolved_positions_excluded || 0)}.</p><p>Historical trade frequency is not a calibrated probability for the current setup. No independent out-of-sample claim is made.</p>
      <div class="table-wrap"><table class="data-table"><thead><tr><th>Entry year</th><th class="num">Closed trades</th><th class="num">Winning trades</th><th class="num">Mean net return/trade</th></tr></thead><tbody>${TableDisplay.newestFirst(r.yearly, y => y.year).map(y=>`<tr><td>${escapeHtml(y.year)}</td><td class="num">${fmtInt(y.trades)}</td><td class="num">${fmtInt(y.wins)}</td><td class="num">${fmtNum(y.net_sum_pct/y.trades)}%</td></tr>`).join('')}</tbody></table></div>
      <p><b>Limitations:</b> ${r.limitations.map(escapeHtml).join(' ')}</p>
      <button id="validationDownload" class="btn btn-secondary">Download full audit (JSON)</button>`;
    box.querySelector('#validationDownload').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download=`${symbol}_rule_audit.json`;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
  } catch(e){if(box.isConnected)box.textContent='Audit could not complete: '+e.message;}
  finally {if(button.isConnected)button.disabled=false;}
}

// Input values remain ISO; only the adjacent human-readable date text changes.
for (const eventName of ['input', 'change']) document.addEventListener(eventName, event => {
  const el = event.target;
  if (!el.matches?.('input[type="date"]')) return;
  const readout = el.nextElementSibling;
  if (readout?.classList.contains('date-readout')) readout.textContent = fmtDate(el.value);
});
