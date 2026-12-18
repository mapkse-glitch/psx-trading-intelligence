// Bitcoin + Gold row and world indices row below the oil row.
// v1.3.152: static items (no scrolling marquee); an item flips
// (rotateX) only when its value changes on a poll. Row order per
// Muhammad: BITCOIN then GOLD; indices together in one line.
// Polls /api/market-tickers every 60s; delayed Yahoo Finance
// quotes. Failed symbols are hidden, never shown as 0; all failed
// shows "Not available".
(function () {
  var prev = {};
  var els = {};
  var ROWS = {
    goldBtcTickerTrack13151: [
      ['BITCOIN', 'bitcoin', true], ['GOLD', 'gold', true]
    ],
    indicesTickerTrack13151: [
      ['S&P 500', 'sp500', false], ['DOW', 'dow', false],
      ['HANG SENG', 'hangseng', false], ['NIKKEI 225', 'nikkei', false],
      ['BSE SENSEX', 'bse', false], ['FTSE 100', 'ftse', false]
    ]
  };
  function fmt(n) {
    return n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function build(track, defs, emptyLabel) {
    track.innerHTML = '';
    defs.forEach(function (d) {
      var s = document.createElement('span');
      s.className = 'oil-ticker-item13146 flip-item13152';
      s.textContent = d[0] + ': loading…';
      track.appendChild(s);
      els[d[1]] = s;
    });
    var note = document.createElement('span');
    note.className = 'oil-ticker-item13146 oil-ticker-note13146';
    note.textContent = 'delayed';
    track.appendChild(note);
    var empty = document.createElement('span');
    empty.className = 'oil-ticker-item13146';
    empty.textContent = emptyLabel + ': Not available';
    empty.style.display = 'none';
    track.appendChild(empty);
    els[track.id + ':empty'] = empty;
    els[track.id + ':note'] = note;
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
    var up = q.change_pct >= 0;
    var pct = (up ? '+' : '') + q.change_pct.toFixed(2) + '%';
    var text = label + ' ' + (dollar ? '$' : '') + fmt(q.price) + ' ' + pct;
    var html = label + ' <strong>' + (dollar ? '$' : '') + fmt(q.price) +
      '</strong> <span class="' + (up ? 'oil-up13146' : 'oil-down13146') +
      '">' + (up ? '▲' : '▼') + pct + '</span>';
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
    els[trackId + ':note'].style.display = any ? '' : 'none';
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
  setInterval(poll, 60000);
})();
