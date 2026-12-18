// Live crude oil row (Brent + WTI) in the top bar.
// v1.3.152: static items (no scrolling marquee); an item flips
// (rotateX) only when its value changes on a poll. To restore the
// marquee, remove class static-ticker13152 from the rows in
// index.html and restore the duplicated-half rendering.
// Polls /api/oil-ticker every 60s; delayed futures quotes.
// Missing data shows "Not available", never 0.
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
    var note = document.createElement('span');
    note.className = 'oil-ticker-item13146 oil-ticker-note13146';
    note.textContent = 'delayed';
    track.appendChild(note);
  }
  function setItem(label, q) {
    var el = els[label];
    if (!el) return;
    var text;
    if (!q || typeof q.price !== 'number') {
      text = label + ': Not available';
      el.innerHTML = text;
    } else {
      var up = q.change_pct >= 0;
      var pct = (up ? '+' : '') + q.change_pct.toFixed(2) + '%';
      text = label + ' $' + q.price.toFixed(2) + ' ' + pct;
      var html = label + ' <strong>$' + q.price.toFixed(2) +
        '</strong> <span class="' + (up ? 'oil-up13146' : 'oil-down13146') +
        '">' + (up ? '▲' : '▼') + pct + '</span>';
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
  setInterval(poll, 60000);
})();
