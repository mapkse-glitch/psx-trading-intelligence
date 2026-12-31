from psx_app.services.result_cache import persisted_result
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from psx_app.config import CORE_36_TICKERS, TICKER_ALIASES
from psx_app.database.repository import Repository
from psx_app.database.schema import get_connection
from psx_app.services.split_adjust import adjust_price, adjust_volume
from psx_app.services import symbol_alias


def _plural(n, singular, plural=None):
    """Singular/plural helper for count+noun strings (approved text-corrections batch, 2026-11-30)."""
    return singular if n == 1 else (plural or singular + "s")


ENGINE_VERSION = "1.3.9"  # Indicator mathematics unchanged; retain compatible caches.


def wilder_rsi_series(closes: List[float], rsi_p: int) -> List[Optional[float]]:
    n_bars = len(closes)
    # 1. Wilder's RSI(14)
    rsi_series: List[Optional[float]] = [None] * n_bars
    if n_bars > rsi_p:
        gains = []
        losses = []
        for i in range(1, n_bars):
            delta = closes[i] - closes[i - 1]
            gains.append(max(delta, 0.0))
            losses.append(max(-delta, 0.0))
        avg_g = sum(gains[:rsi_p]) / float(rsi_p)
        avg_l = sum(losses[:rsi_p]) / float(rsi_p)
        if avg_l == 0:
            rsi_series[rsi_p] = 100.0 if avg_g > 0 else 50.0
        else:
            rsi_series[rsi_p] = 100.0 - (100.0 / (1.0 + (avg_g / avg_l)))
        for i in range(rsi_p, len(gains)):
            avg_g = (avg_g * (rsi_p - 1) + gains[i]) / float(rsi_p)
            avg_l = (avg_l * (rsi_p - 1) + losses[i]) / float(rsi_p)
            if avg_l == 0:
                rsi_series[i + 1] = 100.0 if avg_g > 0 else 50.0
            else:
                rsi_series[i + 1] = 100.0 - (100.0 / (1.0 + (avg_g / avg_l)))
    return rsi_series


def ema_series(vals: List[float], period: int) -> List[float]:
    """Recursive EMA seeded with the first value, k = 2 / (period + 1).

    Single definition shared by the technical engine and Quick View; the
    engine's former nested calc_ema_list was this exact code.
    """
    k = 2.0 / (period + 1.0)
    out = [vals[0]]
    for x in vals[1:]:
        out.append(x * k + out[-1] * (1.0 - k))
    return out


class TechnicalService:
    """
    Module D — Technical Analysis & 36-Ticker (+ 531 Universe) Engine.
    Calculates Wilder's RSI(14), MACD(12,26,9), Bollinger Bands(20,2),
    EMA 9/21/50/200, Daily Typical-Price & 20D Rolling VWAP Proxy,
    ADX(14) (+DI/-DI), Daily Pivots (Classic, Fibonacci, Camarilla),
    Weekly Pivots (previous completed trading week), and an Explainable Signal Engine.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path
        self.repo = Repository(db_path)

    @staticmethod
    def resolve_ticker(symbol: str) -> str:
        s = symbol.strip().upper()
        if s in TICKER_ALIASES:
            return TICKER_ALIASES[s]
        return symbol_alias.resolve(symbol)['current']

    @staticmethod
    def compute_classic_fib_camarilla_pivots(high: float, low: float, close: float) -> Dict[str, Any]:
        rng = high - low
        p = (high + low + close) / 3.0
        classic = {
            "P": p,
            "R1": 2.0 * p - low,
            "R2": p + rng,
            "R3": high + 2.0 * (p - low),
            "S1": 2.0 * p - high,
            "S2": p - rng,
            "S3": low - 2.0 * (high - p),
        }
        fibonacci = {
            "P": p,
            "R1": p + 0.382 * rng,
            "R2": p + 0.618 * rng,
            "R3": p + 1.000 * rng,
            "S1": p - 0.382 * rng,
            "S2": p - 0.618 * rng,
            "S3": p - 1.000 * rng,
        }
        camarilla = {
            "P": p,
            "R1": close + rng * 1.1 / 12.0,
            "R2": close + rng * 1.1 / 6.0,
            "R3": close + rng * 1.1 / 4.0,
            "R4": close + rng * 1.1 / 2.0,
            "S1": close - rng * 1.1 / 12.0,
            "S2": close - rng * 1.1 / 6.0,
            "S3": close - rng * 1.1 / 4.0,
            "S4": close - rng * 1.1 / 2.0,
        }
        return {"classic": classic, "fibonacci": fibonacci, "camarilla": camarilla}

    @classmethod
    def compute_weekly_pivots(cls, bars: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compute weekly pivots from the latest completed trading week.
        If the latest week in `bars` has >= 5 trading sessions (Mon-Fri completed), use it;
        otherwise use the immediately preceding completed week.
        """
        if not bars:
            return {"status": "N/A", "week_label": None, "pivots": None}

        weeks: Dict[str, List[Dict[str, Any]]] = {}
        week_order: List[str] = []
        for b in bars:
            dt = datetime.strptime(b["trade_date"], "%Y-%m-%d")
            iso_y, iso_w, _ = dt.isocalendar()
            wk_key = f"{iso_y}-W{iso_w:02d}"
            if wk_key not in weeks:
                weeks[wk_key] = []
                week_order.append(wk_key)
            weeks[wk_key].append(b)

        latest_wk = week_order[-1]
        latest_wk_bars = weeks[latest_wk]
        last_dt = datetime.strptime(latest_wk_bars[-1]["trade_date"], "%Y-%m-%d")

        # A PSX trading week is complete if its last trading day is Friday (weekday==4) or if it's the only week
        if last_dt.weekday() >= 4:
            target_wk = latest_wk
        elif len(week_order) >= 2:
            target_wk = week_order[-2]
        else:
            return {"status": "INSUFFICIENT COMPLETED WEEKS", "week_label": None, "pivots": None}

        w_bars = weeks[target_wk]
        valid_bars = [b for b in w_bars if (b.get("high") or 0) > 0 and (b.get("low") or 0) > 0]
        if not valid_bars:
            valid_bars = w_bars

        w_high = max(float(b["high"] if (b.get("high") or 0) > 0 else b["close"]) for b in valid_bars)
        w_low = min(float(b["low"] if (b.get("low") or 0) > 0 else b["close"]) for b in valid_bars)
        w_close = float(valid_bars[-1]["close"])
        piv = cls.compute_classic_fib_camarilla_pivots(w_high, w_low, w_close)["classic"]

        return {
            "status": "OK",
            "week_key": target_wk,
            "start_date": w_bars[0]["trade_date"],
            "end_date": w_bars[-1]["trade_date"],
            "sessions_in_week": len(w_bars),
            "high": w_high,
            "low": w_low,
            "close": w_close,
            "pivots": piv,
        }

    def calculate_series_for_bars(
        self,
        symbol: str,
        bars: List[Dict[str, Any]],
        settings: Optional[Dict[str, Any]] = None,
        is_futures_eligible: bool = True,
    ) -> Dict[str, Any]:
        """
        Pure, deterministic, lookahead-free indicator calculation over chronological daily OHLCV bars.
        """
        cfg = settings or self.repo.get_settings()
        rsi_p = int(cfg.get("rsi_period", 14))
        macd_fast = int(cfg.get("macd_fast", 12))
        macd_slow = int(cfg.get("macd_slow", 26))
        macd_sig_p = int(cfg.get("macd_signal", 9))
        bb_p = int(cfg.get("bb_period", 20))
        bb_std_mult = float(cfg.get("bb_std", 2.0))
        adx_p = int(cfg.get("adx_period", 14))
        strict_suff = bool(cfg.get("strict_indicator_sufficiency", True))

        n_bars = len(bars)
        if n_bars == 0:
            return {
                "symbol": symbol,
                "bars_count": 0,
                "status": "NO_DATA",
                "series": [],
                "latest": None,
            }

        closes: List[float] = []
        highs: List[float] = []
        lows: List[float] = []
        opens: List[float] = []
        vols: List[int] = []

        # v1.3.116: split-adjust OHLCV to the latest bar's share
        # basis so RSI/EMA/MACD/Bollinger read continuously across
        # a split (NATF/LSEVL 5:1 on 14 Dec 2026).
        _ref_date = str(bars[-1].get("trade_date") or "")
        for b in bars:
            _d = str(b.get("trade_date") or _ref_date)
            c = adjust_price(symbol, float(b["close"]), _d, _ref_date)
            h = adjust_price(symbol, float(b["high"]), _d, _ref_date) if (b.get("high") is not None and float(b["high"]) > 0) else c
            l = adjust_price(symbol, float(b["low"]), _d, _ref_date) if (b.get("low") is not None and float(b["low"]) > 0) else c
            o = adjust_price(symbol, float(b["open"]), _d, _ref_date) if (b.get("open") is not None and float(b["open"]) > 0) else c
            v = int(adjust_volume(symbol, int(b.get("volume") or 0), _d, _ref_date))
            closes.append(c)
            highs.append(h)
            lows.append(l)
            opens.append(o)
            vols.append(v)

        # 1. Wilder's RSI(14), shared with Quick View.
        rsi_series = wilder_rsi_series(closes, rsi_p)

        # 2. EMA helper (module-level ema_series; same recursive formula).
        def calc_ema_list(vals: List[float], period: int) -> List[float]:
            return ema_series(vals, period)

        ema9_raw = calc_ema_list(closes, 9)
        ema21_raw = calc_ema_list(closes, 21)
        ema50_raw = calc_ema_list(closes, 50)
        ema200_raw = calc_ema_list(closes, 200)

        ema12_raw = calc_ema_list(closes, macd_fast)
        ema26_raw = calc_ema_list(closes, macd_slow)
        macd_line = [a - b for a, b in zip(ema12_raw, ema26_raw)]
        macd_sig = calc_ema_list(macd_line, macd_sig_p)
        macd_hist = [m - s for m, s in zip(macd_line, macd_sig)]

        # 3. Bollinger Bands (20, 2, population std ddof=0 matching legacy workbook)
        bb_mid: List[Optional[float]] = [None] * n_bars
        bb_up: List[Optional[float]] = [None] * n_bars
        bb_low: List[Optional[float]] = [None] * n_bars
        pct_b: List[Optional[float]] = [None] * n_bars
        bb_width: List[Optional[float]] = [None] * n_bars

        for i in range(bb_p - 1, n_bars):
            w = closes[i - bb_p + 1 : i + 1]
            m = sum(w) / float(bb_p)
            std = math.sqrt(sum((x - m) ** 2 for x in w) / float(bb_p))
            up = m + bb_std_mult * std
            lo = m - bb_std_mult * std
            bb_mid[i] = m
            bb_up[i] = up
            bb_low[i] = lo
            if up != lo:
                pct_b[i] = (closes[i] - lo) / (up - lo)
            bb_width[i] = ((up - lo) / m) if m > 0 else None

        # 4. Daily Typical-Price Proxy ((H+L+C)/3) & 20-Day Rolling Volume-Weighted Typical Price
        tp_daily: List[float] = [(highs[i] + lows[i] + closes[i]) / 3.0 for i in range(n_bars)]
        vwap_rolling20: List[Optional[float]] = [None] * n_bars
        for i in range(n_bars):
            start_w = max(0, i - 19)
            vol_sum = sum(vols[start_w : i + 1])
            if vol_sum > 0:
                pv_sum = sum(tp_daily[j] * vols[j] for j in range(start_w, i + 1))
                vwap_rolling20[i] = pv_sum / float(vol_sum)
            else:
                vwap_rolling20[i] = tp_daily[i]

        # 5. ADX(14) with +DI and -DI
        adx_series: List[Optional[float]] = [None] * n_bars
        pdi_series: List[Optional[float]] = [0.0] * n_bars
        mdi_series: List[Optional[float]] = [0.0] * n_bars
        if n_bars >= 2:
            trs, pdms, mdms = [], [], []
            for i in range(1, n_bars):
                tr = max(
                    highs[i] - lows[i],
                    abs(highs[i] - closes[i - 1]),
                    abs(lows[i] - closes[i - 1]),
                )
                up = highs[i] - highs[i - 1]
                dn = lows[i - 1] - lows[i]
                pdm = up if (up > dn and up > 0) else 0.0
                mdm = dn if (dn > up and dn > 0) else 0.0
                trs.append(tr)
                pdms.append(pdm)
                mdms.append(mdm)

            if len(trs) >= adx_p:
                atr = sum(trs[:adx_p])
                apdm = sum(pdms[:adx_p])
                amdm = sum(mdms[:adx_p])
                dxs: List[Tuple[int, float]] = []
                for idx_tr in range(adx_p - 1, len(trs)):
                    bar_idx = idx_tr + 1
                    if idx_tr >= adx_p:
                        atr = atr - (atr / adx_p) + trs[idx_tr]
                        apdm = apdm - (apdm / adx_p) + pdms[idx_tr]
                        amdm = amdm - (amdm / adx_p) + mdms[idx_tr]
                    pdi = (100.0 * apdm / atr) if atr > 0 else 0.0
                    mdi = (100.0 * amdm / atr) if atr > 0 else 0.0
                    dx = (100.0 * abs(pdi - mdi) / (pdi + mdi)) if (pdi + mdi) > 0 else 0.0
                    pdi_series[bar_idx] = pdi
                    mdi_series[bar_idx] = mdi
                    dxs.append((bar_idx, dx))

                if dxs:
                    adx_val = dxs[0][1]
                    adx_series[dxs[0][0]] = adx_val
                    for bar_idx, dx_val in dxs[1:]:
                        adx_val = (adx_val * (adx_p - 1) + dx_val) / float(adx_p)
                        adx_series[bar_idx] = adx_val

        # Build per-bar series (strictly causal — bar i only uses indices 0..i)
        buy_th = int(cfg.get("signal_buy_threshold", 3))
        sell_th = int(cfg.get("signal_sell_threshold", -2))

        series_out: List[Dict[str, Any]] = []
        for i in range(n_bars):
            obs_count = i + 1
            c_val = closes[i]
            h_val = highs[i]
            l_val = lows[i]
            o_val = opens[i]
            v_val = vols[i]
            tp_val = tp_daily[i]

            r_val = rsi_series[i]
            m_val = macd_line[i] if obs_count >= macd_slow or not strict_suff else None
            ms_val = macd_sig[i] if obs_count >= macd_slow + macd_sig_p - 1 or not strict_suff else None
            mh_val = macd_hist[i] if obs_count >= macd_slow + macd_sig_p - 1 or not strict_suff else None

            e9 = ema9_raw[i] if obs_count >= 9 or not strict_suff else None
            e21 = ema21_raw[i] if obs_count >= 21 or not strict_suff else None
            e50 = ema50_raw[i] if obs_count >= 50 or not strict_suff else None
            e200_strict = ema200_raw[i] if obs_count >= 200 else None
            e200_rec = ema200_raw[i]
            e200_display = e200_strict if strict_suff else e200_rec

            adx_v = adx_series[i]
            pdi_v = pdi_series[i]
            mdi_v = mdi_series[i]

            # Score each of the 9 indicators (matching legacy 9-factor composite & transparent rules)
            score = 0
            # 1. MACD
            if mh_val is not None:
                score += 1 if mh_val > 0 else (-1 if mh_val < 0 else 0)
            # 2. RSI
            if r_val is not None:
                if r_val <= 30:
                    score += 1
                elif r_val >= 70:
                    score -= 1
            # 3. Bollinger %B
            if pct_b[i] is not None:
                if pct_b[i] >= 0.55:
                    score += 1
                elif pct_b[i] <= 0.45:
                    score -= 1
            # 4. EMA 9
            if e9 is not None:
                score += 1 if c_val > ema9_raw[i] else -1
            # 5. EMA 21
            if e21 is not None:
                score += 1 if c_val > ema21_raw[i] else -1
            # 6. EMA 50
            if e50 is not None:
                score += 1 if c_val > ema50_raw[i] else -1
            # 7. EMA 200 (uses recursive in legacy score; in strict mode only when sufficient or noted)
            if (e200_display is not None):
                score += 1 if c_val > e200_display else -1
            # 8. Typical Price / Pivot
            score += 1 if c_val >= tp_val else -1
            # 9. ADX +DI/-DI
            if adx_v is not None and adx_v >= 20:
                score += 1 if pdi_v > mdi_v else -1

            if obs_count < 26 or r_val is None:
                action = "INSUFFICIENT DATA"
            elif score >= buy_th and e21 is not None and c_val >= e21:
                action = "BUY"
            elif score <= sell_th:
                action = "SELL"
            else:
                action = "HOLD"

            series_out.append({
                "trade_date": bars[i]["trade_date"],
                "open": o_val,
                "high": h_val,
                "low": l_val,
                "close": c_val,
                "pr_close": bars[i].get("pr_close"),
                "volume": v_val,
                "rsi14": r_val,
                "macd": m_val,
                "macd_sig": ms_val,
                "macd_hist": mh_val,
                "bb_up": bb_up[i],
                "bb_mid": bb_mid[i],
                "bb_low": bb_low[i],
                "pct_b": pct_b[i],
                "bb_width": bb_width[i],
                "ema9": e9,
                "ema21": e21,
                "ema50": e50,
                "ema200": e200_display,
                "ema200_recursive": e200_rec,
                "ema200_sufficient": obs_count >= 200,
                "vwap_typical_daily": tp_val,
                "vwap_rolling20": vwap_rolling20[i],
                "adx14": adx_v,
                "plus_di": pdi_v,
                "minus_di": mdi_v,
                "valid_indicators": sum(v is not None for v in (mh_val, r_val, pct_b[i], e9, e21, e50, e200_display, tp_val, adx_v)),
                "score": score,
                "action": action,
            })

        last_bar = series_out[-1]
        prev_bar = series_out[-2] if n_bars >= 2 else None
        pr_cl_ref = float(bars[-1]["pr_close"]) if (bars[-1].get("pr_close") and float(bars[-1]["pr_close"]) > 0) else (prev_bar["close"] if prev_bar else last_bar["close"])
        chg = last_bar["close"] - pr_cl_ref
        chg_pct = (chg / pr_cl_ref * 100.0) if pr_cl_ref > 0 else 0.0

        daily_pivots = self.compute_classic_fib_camarilla_pivots(last_bar["high"], last_bar["low"], last_bar["close"])
        weekly_pivots = self.compute_weekly_pivots(bars)

        signal_detail = self._build_explainable_signal(
            symbol=symbol,
            n_bars=n_bars,
            last_bar=last_bar,
            prev_bar=prev_bar,
            daily_pivots=daily_pivots["classic"],
            weekly_pivots=weekly_pivots.get("pivots"),
            strict_suff=strict_suff,
            is_futures_eligible=is_futures_eligible,
            cfg=cfg,
        )

        # Distinguish latest calendar year from full-history indicator extremes.
        valid_rsis = [(s["rsi14"], s["trade_date"]) for s in series_out if s["rsi14"] is not None]
        all_rsi_high = max(valid_rsis, key=lambda x: x[0]) if valid_rsis else (None, None)
        all_rsi_low = min(valid_rsis, key=lambda x: x[0]) if valid_rsis else (None, None)
        year_rsis = [(v, d) for v, d in valid_rsis if d[:4] == last_bar["trade_date"][:4]]
        rsi_high = max(year_rsis, key=lambda x: x[0]) if year_rsis else (None, None)
        rsi_low = min(year_rsis, key=lambda x: x[0]) if year_rsis else (None, None)

        vol_20d_avg = sum(vols[-20:]) / float(min(20, n_bars))
        sma50_val = (sum(closes[-50:]) / 50.0) if n_bars >= 50 else None

        warnings: List[str] = []
        if n_bars < 200:
            warnings.append(
                f"EMA 200 requires 200 sessions for full lookback; dataset contains {n_bars} {_plural(n_bars, 'session')} ({bars[0]['trade_date']} to {last_bar['trade_date']}). "
                f"Strict mode shows N/A (recursive warm-up value: {last_bar['ema200_recursive']:.2f} PKR)."
            )
        if n_bars < 26:
            warnings.append(f"Insufficient history ({n_bars} bars < 26 bars) for reliable MACD/Bollinger/ADX initialization.")
        warnings.append(
            "VWAP Note: True intraday VWAP requires tick/intraday bars. Because source data is daily OHLCV, "
            "both single-day Typical Price ((H+L+C)/3) and 20-Day Rolling Volume-Weighted Typical Price are shown and explicitly labeled as daily approximations."
        )

        history_quality = {
            "zero_volume_sessions": sum(float(b.get("volume") or 0) <= 0 for b in bars),
            "missing_or_nonpositive_reported_high_low_sessions": sum(float(b.get("high") or 0) <= 0 or float(b.get("low") or 0) <= 0 for b in bars),
            "large_close_changes_over_30pct": sum(float(bars[j-1]["close"]) > 0 and abs(float(bars[j]["close"])/float(bars[j-1]["close"])-1) > .30 for j in range(1, n_bars)),
            "interpretation": "Review flags, not confirmed errors or corporate actions. No rows are silently removed or adjusted.",
        }
        latest_summary = {
            "engine_version": ENGINE_VERSION,
            "symbol": symbol,
            "display_label": symbol,
            "is_core_36": symbol in CORE_36_TICKERS,
            "is_futures_eligible": is_futures_eligible,
            "bars_count": n_bars,
            "first_date": bars[0]["trade_date"],
            "latest_date": last_bar["trade_date"],
            "open": last_bar["open"],
            "high": last_bar["high"],
            "low": last_bar["low"],
            "close": last_bar["close"],
            "pr_close": pr_cl_ref,
            "change": chg,
            "change_val": chg,
            "change_pct": chg_pct,
            "volume": last_bar["volume"],
            "volume_20d_avg": vol_20d_avg,
            "rsi14": last_bar["rsi14"],
            "prev_rsi14": prev_bar["rsi14"] if prev_bar else None,
            "rsi_zone": (
                "NO DATA" if last_bar["rsi14"] is None
                else ("OVERBOUGHT" if last_bar["rsi14"] >= 70.0 else ("OVERSOLD" if last_bar["rsi14"] <= 30.0 else "NEUTRAL"))
            ),
            "rsi_history_high": {"value": all_rsi_high[0], "date": all_rsi_high[1]},
            "rsi_history_low": {"value": all_rsi_low[0], "date": all_rsi_low[1]},
            "rsi_ytd_year": last_bar["trade_date"][:4],
            "valid_indicators": last_bar["valid_indicators"],
            "history_quality": history_quality,
            "history_years": sorted({b["trade_date"][:4] for b in bars}),
            "price_adjustment_status": "NOT VERIFIED — corporate-action adjustments not supplied",
            "rsi_ytd_high": {"value": rsi_high[0], "date": rsi_high[1]},
            "rsi_ytd_low": {"value": rsi_low[0], "date": rsi_low[1]},
            "sma20": last_bar["bb_mid"],
            "sma50": sma50_val,
            "trend_vs_sma20": (
                "N/A" if last_bar["bb_mid"] is None
                else ("ABOVE" if last_bar["close"] >= last_bar["bb_mid"] else "BELOW")
            ),
            "macd": last_bar["macd"],
            "macd_sig": last_bar["macd_sig"],
            "macd_hist": last_bar["macd_hist"],
            "bb_up": last_bar["bb_up"],
            "bb_mid": last_bar["bb_mid"],
            "bb_low": last_bar["bb_low"],
            "pct_b": last_bar["pct_b"],
            "bb_width": last_bar["bb_width"],
            "ema9": last_bar["ema9"],
            "ema21": last_bar["ema21"],
            "ema50": last_bar["ema50"],
            "ema200": last_bar["ema200"],
            "ema200_recursive": last_bar["ema200_recursive"],
            "ema200_sufficient": last_bar["ema200_sufficient"],
            "vwap_typical_daily": last_bar["vwap_typical_daily"],
            "vwap_rolling20": last_bar["vwap_rolling20"],
            "adx14": last_bar["adx14"],
            "plus_di": last_bar["plus_di"],
            "minus_di": last_bar["minus_di"],
            "daily_pivots": daily_pivots,
            "weekly_pivots": weekly_pivots,
            "signal": signal_detail,
            "warnings": warnings,
            "data_quality_status": "OK" if n_bars >= 50 else ("PARTIAL_HISTORY" if n_bars >= 15 else "INSUFFICIENT_HISTORY"),
        }

        return {
            "symbol": symbol,
            "bars_count": n_bars,
            "status": "OK",
            "latest": latest_summary,
            "series": series_out,
        }

    def _build_explainable_signal(
        self,
        symbol: str,
        n_bars: int,
        last_bar: Dict[str, Any],
        prev_bar: Optional[Dict[str, Any]],
        daily_pivots: Dict[str, float],
        weekly_pivots: Optional[Dict[str, float]],
        strict_suff: bool,
        is_futures_eligible: bool,
        cfg: Dict[str, Any],
    ) -> Dict[str, Any]:
        c = last_bar["close"]
        p = daily_pivots["P"]
        r1 = daily_pivots["R1"]
        r2 = daily_pivots["R2"]
        s1 = daily_pivots["S1"]
        s2 = daily_pivots["S2"]

        if n_bars < 26 or last_bar["rsi14"] is None:
            return {
                "action": "INSUFFICIENT DATA",
                "combined_signal": "INSUFFICIENT DATA",
                "legacy_action": "WAIT",
                "score": 0,
                "max_score": 9,
                "confidence": "N/A (Insufficient History)",
                "holding_horizon": "N/A",
                "reference_price": c,
                "reference_date": last_bar["trade_date"],
                "entry_reference": "N/A",
                "stop_loss_reference": "N/A",
                "target_reference": "N/A",
                "short_sell_reference": "N/A",
                "risk_reward": "N/A",
                "invalidation": "Insufficient historical observations (< 26 trading sessions).",
                "invalidation_condition": "Insufficient historical observations (< 26 trading sessions).",
                "rationale": [
                    f"Only {n_bars} {_plural(n_bars, 'session')} of historical OHLCV {_plural(n_bars, 'exists', 'exist')} for {symbol}; minimum 26 sessions required for reliable multi-indicator confirmation."
                ],
                "indicator_breakdown": [],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        breakdown = []
        rationale = []

        # 1. MACD
        mh = last_bar["macd_hist"]
        m_val = last_bar["macd"]
        ms_val = last_bar["macd_sig"]
        macd_bull = mh is not None and mh > 0
        breakdown.append({
            "indicator": "MACD (12,26,9)",
            "value": f"{m_val:.2f} / sig {ms_val:.2f} (hist {mh:+.2f})" if all(v is not None for v in (m_val, ms_val, mh)) else "N/A — MACD signal warm-up incomplete",
            "signal": ("BULLISH MOMENTUM" if macd_bull else "BEAR CROSS / NEG HIST") if mh is not None else "INSUFFICIENT SIGNAL HISTORY",
            "advice": ("BUY" if macd_bull else "SELL") if mh is not None else "NO VOTE",
            "vote": 1 if mh is not None and mh > 0 else (-1 if mh is not None and mh < 0 else 0),
        })

        # 2. RSI(14)
        rsi = last_bar["rsi14"]
        if rsi <= 30:
            rsi_sig, rsi_adv, rsi_vote = "OVERSOLD (<30)", "BUY REBOUND", 1
        elif rsi >= 70:
            rsi_sig, rsi_adv, rsi_vote = "OVERBOUGHT (>70)", "TAKE PROFIT / SELL", -1
        else:
            rsi_sig, rsi_adv, rsi_vote = "NEUTRAL (30-70)", "HOLD", 0
        breakdown.append({
            "indicator": "RSI (14 Wilder)",
            "value": f"{rsi:.2f}",
            "signal": rsi_sig,
            "advice": rsi_adv,
            "vote": rsi_vote,
        })

        # 3. Bollinger(20,2)
        pb = last_bar["pct_b"]
        bw = last_bar["bb_width"]
        bb_vote = 1 if (pb is not None and pb >= 0.55) else (-1 if (pb is not None and pb <= 0.45) else 0)
        breakdown.append({
            "indicator": "Bollinger (20,2)",
            "value": f"%B {pb:.2f} | BW {bw:.2f}" if (pb is not None and bw is not None) else "N/A",
            "signal": "UPPER HALF MOMENTUM" if bb_vote > 0 else ("LOWER HALF WEAKNESS" if bb_vote < 0 else "MID BAND"),
            "advice": "HOLD / TREND" if bb_vote >= 0 else "CAUTION",
            "vote": bb_vote,
        })

        # 4. EMA 9
        e9 = last_bar["ema9"]
        e9_vote = 1 if c > e9 else -1
        breakdown.append({
            "indicator": "EMA 9",
            "value": f"{e9:.2f}",
            "signal": "UP (Close > EMA9)" if e9_vote > 0 else "DOWN (Close < EMA9)",
            "advice": "RIDE LONG" if e9_vote > 0 else "SHORT-TERM WEAK",
            "vote": e9_vote,
        })

        # 5. EMA 21
        e21 = last_bar["ema21"]
        e21_vote = 1 if c > e21 else -1
        breakdown.append({
            "indicator": "EMA 21",
            "value": f"{e21:.2f}",
            "signal": "ABOVE = Entry Valid" if e21_vote > 0 else "BELOW = Pullback",
            "advice": "ADD LONGS" if e21_vote > 0 else "AVOID LONGS",
            "vote": e21_vote,
        })

        # 6. EMA 50
        e50 = last_bar["ema50"]
        e50_vote = (1 if c > e50 else -1) if e50 is not None else 0
        breakdown.append({
            "indicator": "EMA 50",
            "value": f"{e50:.2f}" if e50 is not None else f"N/A ({n_bars}/50 bars)",
            "signal": "Stop-Loss Anchor Held" if e50_vote > 0 else ("Below Medium Trend" if e50_vote < 0 else "Insufficient Bars"),
            "advice": "TRAIL STOP HERE" if e50_vote > 0 else "DEFENSIVE",
            "vote": e50_vote,
        })

        # 7. EMA 200
        e200_rec = last_bar["ema200_recursive"]
        if strict_suff and n_bars < 200:
            e200_val_str = f"N/A ({n_bars}/200 bars; warm-up {e200_rec:.2f})"
            e200_sig = "INSUFFICIENT HISTORY (<200 BARS)"
            e200_adv = "N/A (STRICT)"
            e200_vote = 0  # Strictly unavailable indicators never contribute.
        else:
            e200_val_str = f"{e200_rec:.2f}"
            e200_vote = 1 if c > e200_rec else -1
            e200_sig = "LONG-TERM UP" if e200_vote > 0 else "LONG-TERM DOWN"
            e200_adv = "LONG BIAS" if e200_vote > 0 else "BEAR BIAS"
        breakdown.append({
            "indicator": "EMA 200",
            "value": e200_val_str,
            "signal": e200_sig,
            "advice": e200_adv,
            "vote": e200_vote,
        })

        # 8. Daily Typical-Price / Pivot Proxy
        tp = last_bar["vwap_typical_daily"]
        rw = last_bar["vwap_rolling20"]
        tp_vote = 1 if c >= tp else -1
        breakdown.append({
            "indicator": "Daily TP / 20D VWAP Proxy",
            "value": f"TP {tp:.2f} | 20D VWAP {rw:.2f}",
            "signal": "ABOVE Daily Typical Price" if tp_vote > 0 else "BELOW Daily Typical Price",
            "advice": "BUY BREAKOUT" if tp_vote > 0 else "SELL RALLIES",
            "vote": tp_vote,
        })

        # 9. ADX(14)
        adx = last_bar["adx14"]
        pdi = last_bar["plus_di"]
        mdi = last_bar["minus_di"]
        if adx is not None and adx >= 20:
            adx_vote = 1 if pdi > mdi else -1
            adx_sig = "STRONG UP TREND" if adx_vote > 0 else "STRONG DOWN TREND"
            adx_adv = "TREND TRADE"
        else:
            adx_vote = 0
            adx_sig = "WEAK / RANGE (<20)"
            adx_adv = "RANGE / MEAN REVERT"
        breakdown.append({
            "indicator": "ADX (14)",
            "value": f"{adx:.1f} (+DI {pdi:.0f} / -DI {mdi:.0f})" if adx is not None else "N/A",
            "signal": adx_sig,
            "advice": adx_adv,
            "vote": adx_vote,
        })

        score = last_bar["score"]
        buy_th = int(cfg.get("signal_buy_threshold", 3))
        sell_th = int(cfg.get("signal_sell_threshold", -2))
        short_th = int(cfg.get("signal_short_threshold", -5))

        if score >= buy_th and c >= e21:
            combined_signal = "Buy"
        elif score <= short_th and is_futures_eligible and (adx or 0) >= 20 and mdi > pdi:
            combined_signal = "Short Sell"
        elif score <= sell_th:
            combined_signal = "Sell"
        else:
            combined_signal = "Hold / Neutral"

        from psx_app.services.signal_reliability import build_trade_plan
        side = "LONG" if combined_signal == "Buy" else ("SHORT" if combined_signal == "Short Sell" else None)
        plan = build_trade_plan(last_bar, daily_pivots, side, min_rr=1.5)
        entry_ref, stop_ref, target_ref = plan["entry"], plan["stop"], plan["target_1"]
        rr_ratio = plan["risk_reward"] if plan["risk_reward"] is not None else "N/A"
        invalidation = plan["reason"] if plan["status"] != "VALID" else f"Invalidate at the stop reference {stop_ref:.2f} PKR; recheck actual fill and costs."

        short_trigger_note = (
            f"Analytical Short-Sell Trigger < {min(s1, e21):.2f} PKR (stop {r1:.2f} PKR) — "
            + ("Same-market-date futures data exists; current contract and broker eligibility must be verified." if is_futures_eligible else "No same-market-date futures data; do not treat as short-sale eligibility.")
        )

        sma20 = last_bar["bb_mid"] or c
        sma50 = last_bar["ema50"] or c
        rationale.append(
            f"Trend: Close {c:.2f} PKR is {((c - sma20)/sma20*100):+.2f}% vs SMA(20) ({sma20:.2f}) and EMA(21) ({e21:.2f})."
        )
        rationale.append(
            f"Momentum: Wilder RSI(14) = {rsi:.2f} ({'OVERSOLD' if rsi<=30 else ('OVERBOUGHT' if rsi>=70 else 'NEUTRAL')}) | MACD Hist = {f'{mh:+.2f}' if mh is not None else 'N/A (warm-up)' }."
        )
        rationale.append(
            f"Pivot Context: Close ({c:.2f}) is {'ABOVE' if c >= p else 'BELOW'} Daily Classic Pivot P ({p:.2f}); R1 = {r1:.2f}, S1 = {s1:.2f}."
        )
        if weekly_pivots:
            rationale.append(
                f"Weekly Structure: Previous Completed Week Pivot P = {weekly_pivots['P']:.2f} (W-R1 {weekly_pivots['R1']:.2f} / W-S1 {weekly_pivots['S1']:.2f})."
            )
        rationale.append(
            f"Composite Score: {score:+d}/9 -> {combined_signal.upper()}. Analytical reference levels are not guaranteed execution prices."
        )

        confidence = "HIGH" if abs(score) >= 5 else ("MODERATE" if abs(score) >= 3 else "LOW")
        return {
            "trade_plan": plan,
            "rule_strength": confidence,
            "confidence_interpretation": "Indicator agreement, not measured probability of profit",
            "valid_indicators": last_bar["valid_indicators"],
            "action": combined_signal.upper(),
            "combined_signal": combined_signal.upper(),
            "legacy_action": last_bar["action"],
            "score": score,
            "max_score": 9,
            "confidence": confidence,
            "holding_horizon": "Swing (3-10 Sessions)",
            "reference_price": c,
            "reference_date": last_bar["trade_date"],
            "entry_reference": entry_ref,
            "stop_loss_reference": stop_ref,
            "target_reference": target_ref,
            "short_sell_reference": short_trigger_note,
            "risk_reward": rr_ratio,
            "invalidation": invalidation,
            "invalidation_condition": invalidation,
            "rationale": rationale,
            "indicator_breakdown": breakdown,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def get_ticker_analysis(self, symbol: str, tail_bars: int = 200) -> Dict[str, Any]:
        full=self._get_full_ticker_analysis(self.resolve_ticker(symbol))
        result=dict(full)
        if full.get('series') and tail_bars>0: result['series']=full['series'][-tail_bars:]
        return result

    @persisted_result
    def _get_full_ticker_analysis(self, symbol: str) -> Dict[str, Any]:
        sym = self.resolve_ticker(symbol)
        info = symbol_alias.resolve(sym); symbols = info['symbols']
        with get_connection(self.db_path) as c:
            bars = symbol_alias.dedupe_bars([
                dict(r)
                for r in c.execute(
                    'SELECT symbol, trade_date, open, high, low, close, pr_close, avg_price, volume '
                    'FROM equity_ohlcv WHERE symbol IN (' + symbol_alias.placeholders(symbols) + ') '
                    'ORDER BY trade_date ASC',
                    tuple(symbols),
                ).fetchall()
            ], info)
            alias = symbol_alias.alias_info(c, info)
            fut_cnt = c.execute(
                'SELECT COUNT(*) FROM futures_ohlcv WHERE base_symbol IN (' + symbol_alias.placeholders(symbols) + ') AND trade_date = (SELECT MAX(trade_date) FROM equity_ohlcv)',
                tuple(symbols),
            ).fetchone()[0]

            market_date = c.execute("SELECT MAX(trade_date) FROM equity_ohlcv").fetchone()[0]
        res = self.calculate_series_for_bars(sym, bars, is_futures_eligible=(fut_cnt > 0))
        from psx_app.services.signal_reliability import annotate_freshness
        if res.get("latest"):
            annotate_freshness(res["latest"], market_date)
        res["display_label"] = sym
        res["alias_info"] = alias
        return res

    @persisted_result
    def get_universe_summary(
        self,
        scope: str = "core36",
        search: Optional[str] = None,
        signal_filter: Optional[str] = None,
        symbols: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Return searchable summary table for either the 36 core tickers (scope='core36')
        or all 531 PSX tickers (scope='all'). Uses indicator_cache for instant response.
        """
        cfg = self.repo.get_settings()
        rule_ver = int(cfg.get("rule_version", 1))
        now = datetime.now(timezone.utc).isoformat()

        with get_connection(self.db_path) as c:
            from psx_app.database.turso import enabled
            cache_revision = c.execute("SELECT value FROM psx_runtime WHERE key='revision'").fetchone()[0] if enabled() else None
            if scope == "core36":
                target_syms = list(CORE_36_TICKERS)
            else:
                target_syms = [
                    r[0]
                    for r in c.execute("SELECT DISTINCT symbol FROM equity_ohlcv ORDER BY symbol ASC").fetchall()
                ]

            if symbols is not None:
                selected = set(symbols)
                target_syms = [s for s in target_syms if s in selected]

            if search and search.strip():
                q = self.resolve_ticker(search.strip())
                target_syms = [s for s in target_syms if q in s or s in search.strip().upper()
                               or symbol_alias.resolve(s)['current'] == q]

            market_date = c.execute("SELECT MAX(trade_date) FROM equity_ohlcv").fetchone()[0]
            fut_bases = {r[0] for r in c.execute("SELECT DISTINCT base_symbol FROM futures_ohlcv WHERE trade_date = ?", (market_date,)).fetchall()}
            # Company names for the screener Symbol cell (presentation only).
            # Prefer the sectorwise reference, then the selected-companies
            # list, then any other list that carries a name.
            def _ref_rank(name):
                n = ''.join(ch for ch in (name or '').lower() if ch.isalnum())
                return 0 if 'sectorwise' in n else (1 if n == 'complist' else 2)
            companies = {}
            for _lr in c.execute("SELECT list_name, symbol, company FROM company_reference"):
                _comp = (_lr[2] or '').strip()
                if not _comp:
                    continue
                _sym = _lr[1].strip().upper()
                _cur = companies.get(_sym)
                if _cur is None or _ref_rank(_lr[0]) < _ref_rank(_cur[0]):
                    companies[_sym] = (_lr[0], _comp)

            cached_rows = {}
            for offset in range(0, len(target_syms), 300):
                group = target_syms[offset:offset+300]
                for r in c.execute("SELECT symbol, payload_json FROM indicator_cache WHERE rule_version=? AND symbol IN (" + ",".join("?" for _ in group) + ")", (rule_ver, *group)):
                    cached_rows[r["symbol"]] = json.loads(r["payload_json"])

            summaries: List[Dict[str, Any]] = []
            new_cache_entries = []

            # Bound history transfer and remove one remote round trip per ticker.
            ready = {}
            missing = []
            for sym in target_syms:
                item = cached_rows.get(sym)
                if item and item.get("engine_version") == ENGINE_VERSION and bool(item.get("is_futures_eligible")) == (sym in fut_bases):
                    ready[sym] = item
                else:
                    missing.append(sym)
            for offset in range(0, len(missing), 100):
                group = missing[offset:offset+100]
                histories = {sym: [] for sym in group}
                era_of = {}
                for sym in group:
                    for era_sym in symbol_alias.resolve(sym)['symbols']:
                        era_of.setdefault(era_sym, sym)
                era_syms = list(era_of)
                query = "SELECT symbol,trade_date,open,high,low,close,pr_close,avg_price,volume FROM equity_ohlcv WHERE symbol IN (" + ",".join("?" for _ in era_syms) + ") ORDER BY trade_date"
                raw_hist = {sym: [] for sym in group}
                for row in c.execute(query, tuple(era_syms)):
                    bar = dict(row)
                    raw_hist[era_of[bar['symbol']]].append(bar)
                for sym in group:
                    histories[sym] = symbol_alias.dedupe_bars(raw_hist[sym], symbol_alias.resolve(sym))
                for sym in group:
                    calc = self.calculate_series_for_bars(sym, histories[sym], settings=cfg, is_futures_eligible=(sym in fut_bases))
                    item = calc["latest"]
                    if item:
                        ready[sym] = item
                        new_cache_entries.append((sym, item["latest_date"], rule_ver, json.dumps(item), now))
                del histories
            for sym in target_syms:
                item = ready.get(sym)
                if item:
                    from psx_app.services.signal_reliability import annotate_freshness
                    annotate_freshness(item, market_date)
                    if signal_filter and signal_filter != "ALL":
                        if item["signal"]["combined_signal"].upper() != signal_filter.upper() and item["signal"]["legacy_action"].upper() != signal_filter.upper():
                            continue
                    _co = companies.get(sym)
                    item["company"] = _co[1] if _co else None
                    summaries.append(item)

            if new_cache_entries and enabled():
                c.execute('BEGIN IMMEDIATE')
                if c.execute("SELECT value FROM psx_runtime WHERE key='revision'").fetchone()[0] != cache_revision:
                    new_cache_entries = []
                if not new_cache_entries:
                    c.rollback()
            if new_cache_entries:
                c.executemany(
                    """
                    INSERT OR REPLACE INTO indicator_cache (symbol, trade_date, rule_version, payload_json, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    new_cache_entries,
                )
                c.commit()

        signal_counts: Dict[str, int] = {}
        for it in summaries:
            act = it["signal"]["combined_signal"].upper()
            signal_counts[act] = signal_counts.get(act, 0) + 1
            it["display_label"] = it["symbol"]

        return {
            "scope": scope,
            "count": len(summaries),
            "signal_counts": signal_counts,
            "core_36_tickers": CORE_36_TICKERS,
            "items": summaries,
        }

    @staticmethod
    def _combined_signal_for_bar(bar: Dict[str, Any], fut_eligible: bool, buy_th: int, sell_th: int, short_th: int) -> Optional[str]:
        """Recompute the engine's combined signal for one historical bar.

        Uses the same thresholds and rules as _build_explainable_signal, applied
        to the bar's own score/close/EMA21/ADX/DI. Futures eligibility is the
        symbol's status as of the latest market date, applied to all past bars;
        the method note in get_muse_forecast says so.
        """
        if bar.get("rsi14") is None or bar.get("ema21") is None:
            return None
        score = bar["score"]
        c = bar["close"]
        e21 = bar["ema21"]
        adx = bar.get("adx14") or 0
        pdi = bar.get("plus_di") or 0
        mdi = bar.get("minus_di") or 0
        if score >= buy_th and c >= e21:
            return "BUY"
        if score <= short_th and fut_eligible and adx >= 20 and mdi > pdi:
            return "SHORT SELL"
        if score <= sell_th:
            return "SELL"
        return "HOLD / NEUTRAL"

    @classmethod
    def _backtest_signal_odds(cls, series: List[Dict[str, Any]], current_signal: str, fut_eligible: bool, buy_th: int = 3, sell_th: int = -2, short_th: int = -5) -> Dict[str, Any]:
        """Count what happened after past bars that fired the same signal.

        Only bars with at least 26 sessions of history behind them are counted
        (the engine's minimum), and only bars with a full 20 forward sessions
        in the series, so the 5/10/20-session figures all use the same sample
        set. Windows overlap — these are daily signal samples, not independent
        trades. Direction is the signal's direction: BUY/HOLD count closes
        that ended higher; SELL/SHORT SELL count closes that ended lower.
        """
        horizons = (5, 10, 20)
        rets: Dict[int, List[float]] = {h: [] for h in horizons}
        n_bars = len(series)
        for i, bar in enumerate(series):
            if i < 25 or i + 20 >= n_bars:
                continue
            if cls._combined_signal_for_bar(bar, fut_eligible, buy_th, sell_th, short_th) != current_signal:
                continue
            for h in horizons:
                fwd = series[i + h]["close"]
                rets[h].append((fwd - bar["close"]) / bar["close"] * 100.0)
        direction = "down" if current_signal in ("SELL", "SHORT SELL") else "up"
        out: Dict[str, Any] = {}
        for h in horizons:
            rs = rets[h]
            n = len(rs)
            if n == 0:
                out[str(h)] = {"n": 0, "direction": direction, "pct": None, "avg_pct": None}
            else:
                wins = sum(1 for r in rs if (r < 0 if direction == "down" else r > 0))
                out[str(h)] = {"n": n, "direction": direction, "pct": round(wins / n * 100, 1), "avg_pct": round(sum(rs) / n, 2)}
        return out

    @classmethod
    def _next_level(cls, close: Optional[float], pivots: Dict[str, Any], signal: str) -> Dict[str, Any]:
        """Next pivot level in the signal's direction, with signed % distance."""
        if close is None or not pivots:
            return {"level": None, "price": None, "pct": None, "direction": None}
        r1, r2, s1, s2 = pivots.get("R1"), pivots.get("R2"), pivots.get("S1"), pivots.get("S2")
        if signal == "BUY":
            level, price = ("R1", r1) if (r1 is not None and close < r1) else ("R2", r2)
        elif signal in ("SELL", "SHORT SELL"):
            level, price = ("S1", s1) if (s1 is not None and close > s1) else ("S2", s2)
        else:
            cands = [(abs((r1 - close) / close * 100), "R1", r1), (abs((s1 - close) / close * 100), "S1", s1)] if (r1 is not None and s1 is not None) else []
            if not cands:
                return {"level": None, "price": None, "pct": None, "direction": None}
            _, level, price = min(cands)
        if price is None:
            return {"level": None, "price": None, "pct": None, "direction": None}
        pct = (price - close) / close * 100.0
        return {"level": level, "price": round(price, 2), "pct": round(pct, 2), "direction": "above" if pct > 0 else "below"}

    @classmethod
    def _bias_label(cls, series: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Short-term bias from RSI slope and MACD histogram slope (last 5 vs prior 5)."""
        rsis = [b.get("rsi14") for b in series if b.get("rsi14") is not None]
        hists = [b.get("macd_hist") for b in series if b.get("macd_hist") is not None]
        rsi_slope = None
        if len(rsis) >= 10:
            rsi_slope = sum(rsis[-5:]) / 5.0 - sum(rsis[-10:-5]) / 5.0
        hist_slope = None
        if len(hists) >= 6:
            hist_slope = hists[-1] - hists[-6]
        last_adx = series[-1].get("adx14") if series else None
        ups = (1 if (rsi_slope or 0) > 0 else 0) + (1 if (hist_slope or 0) > 0 else 0)
        downs = (1 if (rsi_slope or 0) < 0 else 0) + (1 if (hist_slope or 0) < 0 else 0)
        label = "Strengthening" if ups == 2 else ("Weakening" if downs == 2 else "Flat")
        parts = []
        if rsi_slope is not None:
            parts.append(f"RSI {'+' if rsi_slope >= 0 else ''}{rsi_slope:.1f} over 5 sessions")
        if hist_slope is not None:
            parts.append(f"MACD histogram {'+' if hist_slope >= 0 else ''}{hist_slope:.2f}")
        if last_adx is not None and last_adx >= 20:
            parts.append(f"ADX {last_adx:.1f} — trend")
        evidence = " · ".join(parts) if parts else "Not enough recent indicator history."
        return {"label": label, "evidence": evidence, "rsi_slope": (round(rsi_slope, 2) if rsi_slope is not None else None), "macd_hist_slope": (round(hist_slope, 2) if hist_slope is not None else None)}

    def _build_muse_forecast(self, item: Dict[str, Any], series: List[Dict[str, Any]], cfg: Dict[str, Any]) -> Dict[str, Any]:
        """Forecast fields for one universe item, from its real daily bars."""
        signal = ((item.get("signal") or {}).get("combined_signal") or "").upper()
        close = item.get("close")
        pivots = ((item.get("daily_pivots") or {}).get("classic") or {})
        nxt = self._next_level(close, pivots, signal)
        closes = [b["close"] for b in series if b.get("close")]
        avg_move = None
        if len(closes) >= 2:
            tail = closes[-21:]
            moves = [abs(tail[i] / tail[i - 1] - 1.0) * 100.0 for i in range(1, len(tail)) if tail[i - 1] > 0]
            avg_move = round(sum(moves) / len(moves), 2) if moves else None
        days_to_level = None
        if nxt["pct"] is not None and avg_move:
            days_to_level = round(abs(nxt["pct"]) / avg_move, 1)
        fut_eligible = bool(item.get("is_futures_eligible"))
        # Idea 9 (v1.3.106): basis input — current front-contract basis
        # bucket with backtested ready returns after past sessions in
        # the same bucket. None when no usable futures basis history.
        basis = None
        if fut_eligible:
            try:
                from psx_app.services.positioning13106 import basis_odds
                basis = basis_odds(self.db_path, item.get("symbol"))
            except Exception:
                basis = None
        buy_th = int(cfg.get("signal_buy_threshold", 3))
        sell_th = int(cfg.get("signal_sell_threshold", -2))
        short_th = int(cfg.get("signal_short_threshold", -5))
        odds = None
        odds_note = None
        if signal and signal != "INSUFFICIENT DATA":
            odds = self._backtest_signal_odds(series, signal, fut_eligible, buy_th, sell_th, short_th)
            if (odds.get("10") or {}).get("n", 0) < 10:
                odds_note = f"Too few past signals like this one (n={odds['10']['n']} at 10 sessions) — no percentage shown."
        return {
            "as_of": item.get("latest_date"),
            "current_signal": signal,
            "next_level": nxt,
            "avg_daily_move_pct": avg_move,
            "days_to_level": days_to_level,
            "odds": odds,
            "odds_note": odds_note,
            "basis": basis,
            "bias": self._bias_label(series),
            "method": "Counts past sessions where the same 9-factor signal fired, then the close change 5/10/20 sessions later. Futures eligibility uses today's status for all past bars. Overlapping daily samples, not independent trades; past signals do not guarantee future moves.",
        }

    @persisted_result
    def get_muse_forecast(
        self,
        scope: str = "core36",
        search: Optional[str] = None,
        signal_filter: Optional[str] = None,
        symbols: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Muse Forecast: the 36-ticker universe plus per-stock forecast fields.

        Reuses get_universe_summary for the base items, then enriches each with
        next pivot level, days-to-level, backtested odds for the current signal
        and a short-term bias label, all from the real imported daily bars.
        No price is predicted; odds are counts of past same-signal outcomes.
        """
        cfg = self.repo.get_settings()
        uni = self.get_universe_summary(scope=scope, search=search, signal_filter=signal_filter, symbols=symbols)
        items: List[Dict[str, Any]] = []
        as_of = None
        for item in uni["items"]:
            sym = item["symbol"]
            full = self._get_full_ticker_analysis(sym)
            series = full.get("series") or []
            item = dict(item)
            item["forecast"] = self._build_muse_forecast(item, series, cfg)
            if item["forecast"]["as_of"]:
                as_of = item["forecast"]["as_of"]
            items.append(item)
        return {
            "scope": scope,
            "count": len(items),
            "signal_counts": uni.get("signal_counts", {}),
            "as_of": as_of,
            "items": items,
        }
