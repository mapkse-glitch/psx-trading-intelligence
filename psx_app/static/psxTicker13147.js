// Live PSX ticker (KSE-100 / KSE-30 / All Share + volume/value)
// below the oil ticker in the top bar, v1.3.147. Polls
// /api/psx-ticker every 60s; values are delayed PSX DPS quotes.
// Missing data shows "PSX: Not available", never 0.
(function () {
  function fmt(n, dp) {
    return n.toLocaleString('en-US', {
      minimumFractionDigits: dp, maximumFractionDigits: dp });
  }
  function item(label, q) {
    if (!q || typeof q.level !== 'number') {
      return '<span class="psx-ticker-item13147">' + label +
        ': Not available</span>';
    }
    var up = q.change >= 0;
    var cls = up ? 'psx-up13147' : 'psx-down13147';
    var arrow = up ? '▲' : '▼';
    var sign = up ? '+' : '';
    return '<span class="psx-ticker-item13147">' + label + ' <strong>' +
      fmt(q.level, 2) + '</strong> <span class="' + cls + '">' + arrow +
      ' ' + sign + fmt(q.change, 2) + ' (' + sign +
      q.change_pct.toFixed(2) + '%)</span></span>';
  }
  function sep() { return '<span class="psx-ticker-sep13147">•</span>'; }
  function render(data) {
    var track = document.getElementById('psxTickerTrack13147');
    if (!track) return;
    var html;
    if (!data || !data.kse100) {
      html = '<span class="psx-ticker-item13147">PSX: Not available</span>';
    } else {
      // Aggregator fallbacks carry KSE-100 only: omit missing
      // indices instead of showing Not available rows.
      var parts = [item('KSE-100', data.kse100)];
      if (data.kse30) parts.push(item('KSE-30', data.kse30));
      if (data.allshare) parts.push(item('ALL SHARE', data.allshare));
      html = parts.join(sep());
      if (typeof data.volume === 'number' && data.volume > 0) {
        html += sep() + '<span class="psx-ticker-item13147">Volume <strong>' +
          fmt(data.volume / 1000000, 2) + 'm</strong></span>';
      }
      if (typeof data.value === 'number' && data.value > 0) {
        html += sep() + '<span class="psx-ticker-item13147">Value <strong>Rs ' +
          fmt(data.value / 1000000000, 2) + 'bn</strong></span>';
      }
      var note = 'PSX delayed' +
        (data.as_of_text ? ' · ' + data.as_of_text : '') +
        (data.state ? ' · ' + data.state : '');
      html += sep() + '<span class="psx-ticker-item13147 ' +
        'psx-ticker-note13147">' + note + '</span>';
    }
    // Duplicate content once so the marquee loop is seamless (-50%).
    track.innerHTML = '<span class="psx-ticker-half13147">' + html + sep() +
      '</span><span class="psx-ticker-half13147" aria-hidden="true">' +
      html + sep() + '</span>';
  }
  function poll() {
    fetch('/api/psx-ticker', { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(render)
      .catch(function () { render(null); });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', poll);
  } else { poll(); }
  setInterval(poll, 60000);
})();
