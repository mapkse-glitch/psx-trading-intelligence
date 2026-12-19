// Live crude oil row (Brent + WTI) in the top bar.
// v1.3.152: static items (no scrolling marquee); an item flips
// (rotateX) only when its value changes on a poll. To restore the
// marquee, remove class static-ticker13152 from the rows in
// index.html and restore the duplicated-half rendering.
// Polls /api/oil-ticker every 15s. v1.3.153: no 'delayed' label.
// v1.3.155: change amount in dollars beside the % —
// e.g. BRENT $87.48 ▼ -$0.23 (-0.26%). Amount omitted if the
// backend did not supply a change value; never fabricated.
// Missing data shows "N/A", never 0.
(function () {
  var prev = {};
  var els = {};
  function build(track) {
    track.innerHTML = '';
    ['BRENT', 'WTI'].forEach(function (label) {
      var s = document.createElement('span');
      s.className = 'oil-ticker-item13146 flip-item13152';
      s.textContent = label + ': loading…';
      track.appendChild(s);
      els[label] = s;
    });
  }
  function setItem(label, q) {
    var el = els[label];
    if (!el) return;
    var text;
    if (!q || typeof q.price !== 'number') {
      text = label + ': N/A';
      el.innerHTML = text;
    } else {
      // v1.3.169: zero change is neutral (no arrow, no colour), and a
      // missing change_pct shows N/A instead of throwing.
      var dir = typeof q.change_pct !== 'number' ? 0 :
        (q.change_pct > 0 ? 1 : q.change_pct < 0 ? -1 : 0);
      var pct = typeof q.change_pct !== 'number' ? 'N/A' :
        (dir > 0 ? '+' : '') + q.change_pct.toFixed(2) + '%';
      var amt = '';
      if (typeof q.change === 'number') {
        amt = (q.change > 0 ? '+$' : q.change < 0 ? '-$' : '$') + Math.abs(q.change).toFixed(2) + ' ';
      }
      text = label + ' $' + q.price.toFixed(2) + ' ' + amt + '(' + pct + ')';
      var html = label + ' <strong>$' + q.price.toFixed(2) +
        '</strong> <span class="' + (dir > 0 ? 'oil-up13146' : dir < 0 ? 'oil-down13146' : '') +
        '">' + (dir > 0 ? '▲ ' : dir < 0 ? '▼ ' : '') + amt + '(' + pct + ')</span>';
      if (prev[label] !== undefined && prev[label] !== text) {
        el.classList.remove('flip13152');
        void el.offsetWidth;
        el.classList.add('flip13152');
        setTimeout(function () { el.innerHTML = html; }, 300);
      } else {
        el.innerHTML = html;
      }
    }
    prev[label] = text;
  }
  function render(data) {
    var track = document.getElementById('oilTickerTrack13146');
    if (!track) return;
    if (!els.BRENT) build(track);
    data = data || {};
    setItem('BRENT', data.brent);
    setItem('WTI', data.wti);
  }
  function poll() {
    fetch('/api/oil-ticker', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(render)
      .catch(function () { render(null); });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', poll);
  } else { poll(); }
  setInterval(poll, 15000);
})();
