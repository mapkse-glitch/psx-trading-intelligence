"""Split/consolidation adjustment factors (v1.3.114).

Generated from the verified Split Shares dataset
(psx_app/static/shareSplitsData1339.js). Factor = new shares per old
share (5:1 split -> 5.0; 1:6.62 consolidation -> ~0.151).

adjust_price divides a historical close by every factor whose
effective date falls after the price date and on/before the
reference (latest) date, putting history on the latest share basis.
Before the split takes effect nothing changes. adjust_volume
multiplies a historical volume by the same factors.
"""

SPLIT_EVENTS = [('HUMNL', '2014-11-20', 10.0), ('NATF', '2014-11-28', 2.0), ('SPEL', '2021-11-22', 2.0), ('HBLTETF', '2023-12-22', 0.1), ('AHCL', '2025-03-27', 10.0), ('LUCK', '2025-04-28', 5.0), ('SYS', '2025-06-02', 5.0), ('IMS', '2025-06-16', 10.0), ('UBL', '2025-06-23', 2.0), ('LCI', '2025-07-21', 5.0), ('KOHC', '2025-08-25', 5.0), ('LSEVL', '2025-09-01', 2.0), ('KTML', '2025-09-15', 5.0), ('BECO', '2025-11-17', 10.0), ('BNL', '2025-12-08', 10.0), ('LSECL', '2025-12-15', 2.0), ('LSEFSL', '2025-12-15', 0.7567778271), ('FNEL', '2026-02-02', 10.0), ('BML', '2026-02-02', 0.0526591969), ('CLOV', '2026-04-20', 10.0), ('BAFL', '2026-04-20', 2.0), ('DLL', '2026-06-08', 10.0), ('MTL', '2026-06-22', 2.0), ('ICIBL', '2026-07-13', 0.151133686), ('SRVI', '2026-08-24', 10.0), ('LSEFSL', '2026-08-31', 10.0), ('ZUMA', '2026-08-31', 5.0), ('MACTER', '2026-11-16', 5.0), ('LSECL', '2026-12-07', 5.0), ('LSEVL', '2026-12-14', 5.0), ('NATF', '2026-12-14', 5.0)]

_BY_SYMBOL = {}
for _sym, _eff, _f in SPLIT_EVENTS:
    _BY_SYMBOL.setdefault(_sym, []).append((_eff, _f))


def split_factor(symbol, on_date, reference_date):
    """Cumulative factor between on_date (exclusive) and reference."""
    factor = 1.0
    for eff, f in _BY_SYMBOL.get(symbol, ()):
        if on_date < eff <= reference_date:
            factor *= f
    return factor


def adjust_price(symbol, price, on_date, reference_date):
    if price is None:
        return None
    factor = split_factor(symbol, on_date, reference_date)
    return price / factor if factor != 1.0 else price


def adjust_volume(symbol, volume, on_date, reference_date):
    if volume is None:
        return None
    factor = split_factor(symbol, on_date, reference_date)
    return volume * factor if factor != 1.0 else volume
