// Bitcoin + Gold row and world indices row below the oil row.
// v1.3.152: static items (no scrolling marquee); an item flips
// (rotateX) only when its value changes on a poll. Row order per
// Muhammad: BITCOIN then GOLD; indices together in one line.
// v1.3.153: smaller compact stack at the right of the top bar,
// abbreviated index labels, indices 3 per line over two lines,
// no 'delayed' label.
// v1.3.155: change amount beside the % — dollars for Bitcoin/Gold
// (▲ +$98.50 (+0.22%)), points for indices (▲ +222.35 (+3.19%)).
// Amount omitted if backend supplied no change; never fabricated.
// Polls /api/market-tickers every 15s; delayed Yahoo Finance
// quotes. Failed symbols are hidden, never shown as 0; all failed
// shows "N/A".
(function () {
  var prev = {};
  var els = {};
  var ROWS = {
    goldBtcTickerTrack13151: [
      ['BITCOIN', 'bitcoin', true], ['GOLD', 'gold', true]
    ],
    indicesTickerTrack13151: [
      ['S&P 500', 'sp500', false, 'S&P'], ['DOW', 'dow', false, 'DOW'],
      ['HANG SENG', 'hangseng', false, 'HANG SENG'],
      ['NIKKEI 225', 'nikkei', false, 'NIKKEI'],
      ['BSE SENSEX', 'bse', false, 'BSE'], ['FTSE 100', 'ftse', false, 'FTSE']
    ]
  };
  function fmt(n) {
    return n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function build(track, defs, emptyLabel) {
    track.innerHTML = '';
    defs.forEach(function (d, i) {
      if (i === 3) {  // indices: 3 per line, two lines (v1.3.153)
        var br = document.createElement('span');
        br.className = 'idx-break13153';
        track.appendChild(br);
      }
      var s = document.createElement('span');
      s.className = 'oil-ticker-item13146 flip-item13152';
      s.textContent = d[0] + ': loading…';
      track.appendChild(s);
      els[d[1]] = s;
    });
    var empty = document.createElement('span');
    empty.className = 'oil-ticker-item13146';
    empty.textContent = emptyLabel + ': N/A';
    empty.style.display = 'none';
    track.appendChild(empty);
    els[track.id + ':empty'] = empty;
  }
  function setItem(def, q) {
    var label = def[0], key = def[1], dollar = def[2];
    var el = els[key];
    if (!el) return false;
    if (!q || typeof q.price !== 'number') {
      el.style.display = 'none';
      prev[key] = null;
      return false;
    }
    el.style.display = '';
    // v1.3.169: zero change is neutral (no arrow, no colour), and a
    // missing change_pct shows N/A instead of throwing.
    var dir = typeof q.change_pct !== 'number' ? 0 :
      (q.change_pct > 0 ? 1 : q.change_pct < 0 ? -1 : 0);
    var pct = typeof q.change_pct !== 'number' ? 'N/A' :
      (dir > 0 ? '+' : '') + q.change_pct.toFixed(2) + '%';
    var amt = '';
    if (typeof q.change === 'number') {
      amt = (q.change > 0 ? '+' : q.change < 0 ? '-' : '') + (dollar ? '$' : '') +
        fmt(Math.abs(q.change)) + ' ';
    }
    var text = label + ' ' + (dollar ? '$' : '') + fmt(q.price) + ' ' +
      amt + '(' + pct + ')';
    var labelHtml = def[3] && def[3] !== label
      ? '<span class="idx-full13153">' + label + '</span>' +
        '<span class="idx-abbr13153">' + def[3] + '</span>'
      : label;
    var html = labelHtml + ' <strong>' + (dollar ? '$' : '') + fmt(q.price) +
      '</strong> <span class="' + (dir > 0 ? 'oil-up13146' : dir < 0 ? 'oil-down13146' : '') +
      '">' + (dir > 0 ? '▲ ' : dir < 0 ? '▼ ' : '') + amt + '(' + pct + ')</span>';
    if (prev[key] && prev[key] !== text) {
      el.classList.remove('flip13152');
      void el.offsetWidth;
      el.classList.add('flip13152');
      setTimeout(function () { el.innerHTML = html; }, 300);
    } else {
      el.innerHTML = html;
    }
    prev[key] = text;
    return true;
  }
  function render(trackId, defs, emptyLabel, data) {
    var track = document.getElementById(trackId);
    if (!track) return;
    if (!els[defs[0][1]]) build(track, defs, emptyLabel);
    var any = false;
    defs.forEach(function (d) { if (setItem(d, data[d[1]])) any = true; });
    els[trackId + ':empty'].style.display = any ? 'none' : '';
  }
  function renderAll(data) {
    data = data || {};
    render('goldBtcTickerTrack13151', ROWS.goldBtcTickerTrack13151, 'Bitcoin/Gold', data);
    render('indicesTickerTrack13151', ROWS.indicesTickerTrack13151, 'Indices', data);
  }
  function poll() {
    fetch('/api/market-tickers', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(renderAll)
      .catch(function () { renderAll(null); });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', poll);
  } else { poll(); }
  setInterval(poll, 15000);
})();
