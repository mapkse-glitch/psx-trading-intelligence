"""Muse Forecast tab: backtested odds, next level and bias label."""
import pytest
from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.technical_service import TechnicalService


def _bar(c, sym, d, o, h, l, cl, pr, vol=10000):
    c.execute('INSERT OR IGNORE INTO equity_ohlcv(trade_date,symbol,open,high,low,close,pr_close,avg_price,volume) VALUES (?,?,?,?,?,?,?,?,?)',
              (d, sym, o, h, l, cl, pr, (h + l) / 2, vol))


def _series_bar(close, score, ema21, adx=30, pdi=25, mdi=10, rsi=60, hist=0.5):
    return {"close": close, "score": score, "ema21": ema21, "adx14": adx,
            "plus_di": pdi, "minus_di": mdi, "rsi14": rsi, "macd_hist": hist}


@pytest.fixture(autouse=True)
def _seed():
    with get_connection(DB_PATH) as c:
        c.execute("INSERT OR IGNORE INTO company_reference(list_name,symbol,company,sector) VALUES ('SEL_COMP_LIST','MFCT','Muse Forecast Test Ltd','Technology')")
        # 80 sessions of a steady rise: close 50 + 0.5 per session, 2026-08-03 onward.
        from datetime import date, timedelta
        prev = 50.0
        for i in range(80):
            d = (date(2026, 8, 3) + timedelta(days=i)).isoformat()
            cl = 50.0 + 0.5 * i
            _bar(c, 'MFCT', d, prev, cl + 0.3, cl - 0.3, cl, prev)
            prev = cl


def test_backtest_odds_rising_buy_series():
    # Every countable bar is BUY and every forward close is higher.
    series = [_series_bar(100 + i, 8, 95 + i) for i in range(60)]
    odds = TechnicalService._backtest_signal_odds(series, "BUY", False)
    assert odds["10"]["n"] == 15  # bars 25..39 have 20 forward sessions
    assert odds["5"]["n"] == odds["10"]["n"] == odds["20"]["n"]
    assert odds["10"]["direction"] == "up"
    assert odds["10"]["pct"] == 100.0
    assert odds["10"]["avg_pct"] > 0
    # Same series, asked for SELL: no bar fired SELL, so n is 0 and pct is None.
    odds_sell = TechnicalService._backtest_signal_odds(series, "SELL", False)
    assert odds_sell["10"]["n"] == 0
    assert odds_sell["10"]["pct"] is None


def test_backtest_odds_falling_short_sell_series():
    series = [_series_bar(200 - i, -8, 205 - i, adx=30, pdi=10, mdi=25, rsi=25, hist=-0.5) for i in range(60)]
    odds = TechnicalService._backtest_signal_odds(series, "SHORT SELL", True)
    assert odds["10"]["n"] == 15
    assert odds["10"]["direction"] == "down"
    assert odds["10"]["pct"] == 100.0
    assert odds["10"]["avg_pct"] < 0
    # Futures eligibility off: no bar qualifies as SHORT SELL.
    assert TechnicalService._backtest_signal_odds(series, "SHORT SELL", False)["10"]["n"] == 0


def test_backtest_odds_mixed_series_counts_only_matching_signal():
    series = []
    for i in range(60):
        if i % 2 == 0:
            series.append(_series_bar(100 + i, 8, 95 + i))
        else:
            series.append(_series_bar(100 + i, 0, 95 + i))
    odds = TechnicalService._backtest_signal_odds(series, "BUY", False)
    # Countable bars are 25..39; even ones (26,28,...,38) are BUY.
    assert odds["10"]["n"] == 7
    assert odds["10"]["pct"] == 100.0


def test_next_level_and_bias():
    svc = TechnicalService()
    pivots = {"P": 100.0, "R1": 102.0, "R2": 105.0, "S1": 98.0, "S2": 95.0}
    assert svc._next_level(101.0, pivots, "BUY")["level"] == "R1"
    assert svc._next_level(103.0, pivots, "BUY")["level"] == "R2"
    assert svc._next_level(99.0, pivots, "SELL")["level"] == "S1"
    assert svc._next_level(97.0, pivots, "SELL")["level"] == "S2"
    assert svc._next_level(100.5, pivots, "HOLD / NEUTRAL")["level"] == "R1"
    assert svc._next_level(99.5, pivots, "HOLD / NEUTRAL")["level"] == "S1"
    rising = [_series_bar(100 + i, 5, 95 + i, rsi=50 + i * 0.5, hist=0.1 * i) for i in range(20)]
    assert svc._bias_label(rising)["label"] == "Strengthening"
    falling = [_series_bar(200 - i, -5, 205 - i, rsi=60 - i * 0.5, hist=-0.1 * i) for i in range(20)]
    assert svc._bias_label(falling)["label"] == "Weakening"
    assert svc._bias_label([])["label"] == "Flat"


def test_get_muse_forecast_integration():
    svc = TechnicalService()
    res = svc.get_muse_forecast(scope="all", symbols=["MFCT"])
    assert res["count"] == 1
    item = res["items"][0]
    assert item["symbol"] == "MFCT"
    fc = item["forecast"]
    assert fc["as_of"] == "2026-10-21"
    assert fc["current_signal"] in ("BUY", "SELL", "SHORT SELL", "HOLD / NEUTRAL", "INSUFFICIENT DATA")
    assert fc["next_level"]["level"] in ("R1", "R2", "S1", "S2")
    assert fc["next_level"]["price"] > 0
    assert fc["bias"]["label"] in ("Strengthening", "Weakening", "Flat")
    assert fc["avg_daily_move_pct"] is not None and fc["avg_daily_move_pct"] > 0
    assert fc["days_to_level"] is None or fc["days_to_level"] > 0
    if fc["odds"] is not None:
        for h in ("5", "10", "20"):
            assert fc["odds"][h]["n"] >= 0
            assert fc["odds"][h]["pct"] is None or 0 <= fc["odds"][h]["pct"] <= 100
        assert fc["odds"]["5"]["n"] == fc["odds"]["10"]["n"] == fc["odds"]["20"]["n"]
    assert "past signals do not guarantee future moves" in fc["method"]
