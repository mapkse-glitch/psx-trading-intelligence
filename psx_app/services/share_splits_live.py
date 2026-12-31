"""Live split price points from dashboard price data.

For each split: close+high on last stored session before effective date,
high on first stored session on/after effective date. Fixes baked N/A
when split was future-dated at dataset build (NATF/LSECL Dec 2026).
Missing stays None -> N/A, never invented (2014 splits pre-date data).
"""
from psx_app.database.schema import get_connection

def split_price_points(db_path, items):
    """items: list of dicts symbol/old_symbol/effective_date."""
    out = []
    with get_connection(db_path) as c:
        for it in items[:100]:
            syms = sorted({str(it.get('symbol') or '').upper(),
                           str(it.get('old_symbol') or '').upper()} - {''})
            eff = str(it.get('effective_date') or '')[:10]
            row = {'symbol': it.get('symbol'), 'effective_date': eff,
                   'close_before': None, 'close_before_date': None,
                   'pre_split_high': None, 'pre_split_high_date': None,
                   'post_split_high': None, 'post_split_high_date': None}
            if syms and eff:
                ph = ','.join('?' for _ in syms)
                pre = c.execute(
                    f'SELECT trade_date,close,high FROM equity_ohlcv '
                    f'WHERE symbol IN ({ph}) AND trade_date<? '
                    f'ORDER BY trade_date DESC LIMIT 1', (*syms, eff)).fetchone()
                if pre:
                    from datetime import date as _d
                    if (_d.fromisoformat(eff)-_d.fromisoformat(pre[0])).days>14:
                        pre=None
                if pre:
                    row.update(close_before=pre[1], close_before_date=pre[0],
                               pre_split_high=pre[2], pre_split_high_date=pre[0])
                post = c.execute(
                    f'SELECT trade_date,high FROM equity_ohlcv '
                    f'WHERE symbol IN ({ph}) AND trade_date>=? '
                    f'ORDER BY trade_date ASC LIMIT 1', (*syms, eff)).fetchone()
                # Post only when that session is the effective era start:
                # within 14 days, else data gap/renamed symbol -> N/A.
                if post:
                    from datetime import date
                    gap = (date.fromisoformat(post[0]) - date.fromisoformat(eff)).days
                    if 0 <= gap <= 14:
                        row.update(post_split_high=post[1], post_split_high_date=post[0])
            out.append(row)
    return {'rows': out}
