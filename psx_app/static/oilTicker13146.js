// Live crude oil ticker (Brent + WTI) in the top bar, v1.3.146.
// Polls /api/oil-ticker every 60s; values are delayed futures quotes
// from the backend. Missing data shows "Oil: Not available", never 0.
(function () {
  function item(label, q) {
    if (!q || typeof q.price !== 'number') {
      return '<span class="oil-ticker-item13146">' + label + ': Not available</span>';
    }
    var up = q.change_pct >= 0;
    var cls = up ? 'oil-up13146' : 'oil-down13146';
    var arrow = up ? '▲' : '▼';
    var pct = (up ? '+' : '') + q.change_pct.toFixed(2) + '%';
    return '<span class="oil-ticker-item13146">' + label + ' <strong>$' +
      q.price.toFixed(2) + '</strong> <span class="' + cls + '">' + arrow +
      ' ' + pct + '</span></span>';
  }
  function render(data) {
    var track = document.getElementById('oilTickerTrack13146');
    if (!track) return;
    var html;
    if (!data || (!data.brent && !data.wti)) {
      html = '<span class="oil-ticker-item13146">Oil: Not available</span>';
    } else {
      html = item('BRENT', data.brent) +
        '<span class="oil-ticker-sep13146">•</span>' + item('WTI', data.wti) +
        '<span class="oil-ticker-sep13146">•</span>' +
        '<span class="oil-ticker-item13146 oil-ticker-note13146">delayed</span>';
    }
    // Duplicate content once so the marquee loop is seamless (-50%).
    track.innerHTML = '<span class="oil-ticker-half13146">' + html +
      '<span class="oil-ticker-sep13146">•</span></span>' +
      '<span class="oil-ticker-half13146" aria-hidden="true">' + html +
      '<span class="oil-ticker-sep13146">•</span></span>';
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
