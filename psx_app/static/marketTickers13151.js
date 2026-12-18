// Gold + Bitcoin ticker and world indices ticker below the oil
// ticker, v1.3.151. Polls /api/market-tickers every 60s; delayed
// Yahoo Finance quotes via backend. Failed symbols are omitted,
// never shown as 0; all failed shows "Not available".
(function () {
  function fmt(n) {
    return n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }
  function item(label, q, dollar) {
    if (!q || typeof q.price !== 'number') return null;
    var up = q.change_pct >= 0;
    var cls = up ? 'oil-up13146' : 'oil-down13146';
    var arrow = up ? '▲' : '▼';
    var pct = (up ? '+' : '') + q.change_pct.toFixed(2) + '%';
    return '<span class="oil-ticker-item13146">' + label + ' <strong>' +
      (dollar ? '$' : '') + fmt(q.price) + '</strong> <span class="' + cls +
      '">' + arrow + ' ' + pct + '</span></span>';
  }
  function render(trackId, items, emptyLabel) {
    var track = document.getElementById(trackId);
    if (!track) return;
    var parts = items.filter(Boolean);
    var html;
    if (!parts.length) {
      html = '<span class="oil-ticker-item13146">' + emptyLabel + ': Not available</span>';
    } else {
      html = parts.join('<span class="oil-ticker-sep13146">•</span>') +
        '<span class="oil-ticker-sep13146">•</span>' +
        '<span class="oil-ticker-item13146 oil-ticker-note13146">delayed</span>';
    }
    track.innerHTML = '<span class="oil-ticker-half13146">' + html +
      '<span class="oil-ticker-sep13146">•</span></span>' +
      '<span class="oil-ticker-half13146" aria-hidden="true">' + html +
      '<span class="oil-ticker-sep13146">•</span></span>';
  }
  function renderAll(data) {
    data = data || {};
    render('goldBtcTickerTrack13151', [
      item('GOLD', data.gold, true), item('BITCOIN', data.bitcoin, true)
    ], 'Gold/Bitcoin');
    render('indicesTickerTrack13151', [
      item('S&P 500', data.sp500, false), item('DOW', data.dow, false),
      item('HANG SENG', data.hangseng, false),
      item('NIKKEI 225', data.nikkei, false),
      item('BSE SENSEX', data.bse, false), item('FTSE 100', data.ftse, false)
    ], 'Indices');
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
