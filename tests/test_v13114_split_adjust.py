"""v1.3.114 split adjustment (NATF 5:1, 14 Dec 2026)."""
from psx_app.services.split_adjust import adjust_price, adjust_volume, split_factor


def test_natf_pre_split_price_adjusts_after_effective():
    # Friday 11 Dec close 344.12 on the post-split basis.
    assert abs(adjust_price("NATF", 344.12, "2026-12-11", "2026-12-14") - 68.824) < 1e-9


def test_no_adjustment_before_split_effective():
    assert adjust_price("NATF", 336.90, "2026-12-04", "2026-12-11") == 336.90


def test_volume_baseline_scales_up():
    assert adjust_volume("NATF", 47990, "2026-12-11", "2026-12-14") == 239950


def test_consolidation_factor_below_one():
    f = split_factor("ICIBL", "2026-07-01", "2026-12-11")
    assert 0.15 < f < 0.16


def test_unknown_symbol_unchanged():
    assert adjust_price("XXXX", 100.0, "2026-01-01", "2026-12-11") == 100.0


def test_sector_cards_and_signals_use_adjustment():
    sector = open("psx_app/services/sectorcards13109.py").read()
    signals = open("psx_app/services/signals13107.py").read()
    assert "adjust_price" in sector
    assert "adjust_volume" in signals


def test_lsevl_dec2026_event_present():
    assert adjust_price("LSEVL", 12.72, "2026-12-11", "2026-12-14") == 12.72 / 5


def test_technicals_rs_50dma_use_adjustment():
    for path in ("psx_app/services/technical_service.py",
                 "psx_app/services/quick_view1343.py",
                 "psx_app/services/positioning13106.py",
                 "psx_app/services/signals13107.py"):
        assert "split_adjust" in open(path).read(), path
