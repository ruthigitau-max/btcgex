"""
Unified Dashboard Router — Returns ALL dashboard data in a single API call.
This mirrors the Streamlit `load_all_data()` pattern but as a REST endpoint.
Includes an in-memory TTL cache to avoid redundant exchange API calls.
"""
from fastapi import APIRouter, HTTPException
import pandas as pd
import numpy as np
import time as _time
from data_engine import get_deribit_options, get_btc_price, get_funding_rate
from data_engine_v2 import (
    get_btc_klines,
    get_futures_oi_history,
    get_long_short_ratio,
    get_funding_rate_history,
    get_deribit_instruments_detailed,
    get_btc_klines_intraday,
    get_btc_order_book,
    get_binance_agg_trades,
    get_deribit_options_flow,
)
from gamma_calc import (
    compute_gex_profile,
    find_key_levels,
    compute_dealer_flow,
    determine_regime,
    compute_daily_weekly_bias,
    compute_strike_stability,
    compute_gex_by_expiry,
    compute_gex_heatmap,
)
from greeks_calc import (
    compute_vanna_exposure,
    compute_charm_exposure,
    detect_unusual_activity,
    compute_vol_term_structure,
    compute_pcr_history,
)
from microstructure_calc import calculate_vpin, forecast_cascade_risk
from intraday_calc import (
    compute_0dte_gex,
    compute_vwap,
    compute_cvd,
    compute_gamma_squeeze_velocity,
    compute_liq_bubbles,
    compute_rv_iv_ratio,
    compute_trading_zones,
    compute_volume_profile,
)

from advanced_quant import (
    compute_garch_forecast,
    compute_funding_heatmap,
    compute_cross_exchange_oi,
    compute_dealer_gamma_pnl,
)

router = APIRouter(prefix="/api", tags=["Dashboard"])

# ═══════════════════════════════════════════════════════════════
# TTL Cache — avoids re-fetching identical data every 15s
# ═══════════════════════════════════════════════════════════════
from backend.services.cache import cache_store

def cached_fetch(key: str, fetcher, ttl_seconds: int = 30):
    """Fetch data from cache if fresh, otherwise call fetcher and cache result."""
    return cache_store.cached_fetch(key, fetcher, ttl_seconds)

def _series_to_list(s: pd.Series) -> list:
    """Convert a pandas Series (strike->value) to [{strike, value}] for JSON."""
    if s is None or s.empty:
        return []
    return [{"strike": float(k), "value": float(v)} for k, v in s.items()]

def _df_to_list(df: pd.DataFrame, cols=None) -> list:
    """Convert a DataFrame to a list of dicts for JSON."""
    if df is None or df.empty:
        return []
    df = df.copy()  # Avoid mutating the cached source DataFrame
    if cols:
        df = df[cols] if all(c in df.columns for c in cols) else df
    # Convert timestamps to strings
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            df[c] = df[c].dt.strftime('%Y-%m-%dT%H:%M:%S')
    return df.to_dict(orient="records")

@router.get("/dashboard")
async def get_full_dashboard(tf: str = "5m"):
    """
    Single endpoint returning the entire dashboard state.
    Called every 10-15s by the React frontend.
    tf: timeframe for intraday klines (1m, 5m, 15m, 1h, 4h, 1d)
    """
    try:
        # ── Core Market Data (cached) ──
        options_df = cached_fetch("deribit_options", get_deribit_instruments_detailed, ttl_seconds=30)
        if options_df.empty:
            options_df = cached_fetch("deribit_options_fallback", get_deribit_options, ttl_seconds=30)
        spot_price = cached_fetch("btc_price", get_btc_price, ttl_seconds=5)
        funding = cached_fetch("funding_rate", get_funding_rate, ttl_seconds=300)

        # ── GEX Calculations ──
        gex_profile = compute_gex_profile(options_df)
        gex_by_expiry = compute_gex_by_expiry(options_df)
        key_levels = find_key_levels(options_df, gex_profile)
        dealer_flow = compute_dealer_flow(gex_profile, spot_price)
        regime = determine_regime(spot_price, key_levels["zero_gamma"])
        bias = compute_daily_weekly_bias(spot_price, key_levels["zero_gamma"], funding, options_df)

        # ── Greeks ──
        vanna = compute_vanna_exposure(options_df, spot_price)
        charm = compute_charm_exposure(options_df, spot_price)
        unusual_activity = detect_unusual_activity(options_df)
        vol_term = compute_vol_term_structure(options_df)
        pcr = compute_pcr_history(options_df)

        # ── Intraday (cached) ──
        # Cache key depends on timeframe
        klines_5m = cached_fetch(f"klines_{tf}", lambda: get_btc_klines_intraday(interval=tf), ttl_seconds=30)
        gex_0dte = compute_0dte_gex(options_df, gex_by_expiry)
        vwap_data = compute_vwap(klines_5m)
        cvd_data = compute_cvd(klines_5m)
        squeeze = compute_gamma_squeeze_velocity(klines_5m, key_levels["zero_gamma"])
        liq_bubbles = compute_liq_bubbles(klines_5m)
        rv_iv = compute_rv_iv_ratio(klines_5m, options_df, spot_price)
        vol_profile = compute_volume_profile(klines_5m)

        # ── Microstructure (cached) ──
        order_book = cached_fetch(
            "order_book",
            lambda: get_btc_order_book(samples=1, delay=0.1),
            ttl_seconds=10
        )
        stability_map = compute_strike_stability(gex_profile, order_book, spot_price)
        recent_trades = cached_fetch(
            "agg_trades",
            lambda: get_binance_agg_trades(limit=1000),
            ttl_seconds=15
        )
        vpin = calculate_vpin(recent_trades)
        cascade_risk = forecast_cascade_risk(
            gex_profile, stability_map, vpin["vpin"],
            spot_price, key_levels["zero_gamma"]
        )

        # ── Futures Context (cached) ──
        klines = cached_fetch("klines_1h", get_btc_klines, ttl_seconds=60)
        oi_hist = cached_fetch("oi_history", get_futures_oi_history, ttl_seconds=60)
        ls_ratio = cached_fetch("ls_ratio", get_long_short_ratio, ttl_seconds=60)
        funding_hist = cached_fetch("funding_history", get_funding_rate_history, ttl_seconds=60)

        # ── Advanced Quant ──
        garch_vol = compute_garch_forecast(klines_5m)
        funding_heatmap = compute_funding_heatmap(funding_hist)
        oi_comparison = compute_cross_exchange_oi(options_df, oi_hist, spot_price)
        dealer_pnl = compute_dealer_gamma_pnl(gex_profile, klines_5m, spot_price, key_levels["zero_gamma"])
        # --- Heatmap & Flow (cached) ---
        gex_heatmap = cached_fetch("gex_heatmap", lambda: compute_gex_heatmap(options_df), ttl_seconds=60)
        options_flow = cached_fetch("options_flow", get_deribit_options_flow, ttl_seconds=15)

        # ── Build Response ──
        return {
            "spot_price": spot_price,
            "key_levels": key_levels,
            "dealer_flow": dealer_flow,
            "regime": regime,
            "bias": bias,
            "funding": funding,
            "gex_heatmap": gex_heatmap,
            "options_flow": options_flow.to_dict(orient="records") if not options_flow.empty else [],

            "gex_profile": _series_to_list(gex_profile),
            "gex_0dte": _series_to_list(gex_0dte),
            
            "vanna": _series_to_list(vanna),
            "charm": _series_to_list(charm),
            "unusual_activity": _df_to_list(unusual_activity),
            "vol_term": vol_term if isinstance(vol_term, list) else [],
            "pcr": pcr if isinstance(pcr, dict) else {"put_call_ratio": 1.0},

            "vpin": vpin,
            "cascade_risk": _df_to_list(cascade_risk) if isinstance(cascade_risk, pd.DataFrame) else [],
            "stability_map": stability_map,

            "squeeze": squeeze if isinstance(squeeze, dict) else {"velocity": 0},
            "rv_iv": rv_iv if isinstance(rv_iv, dict) else {"ratio": 0},
            "cvd": _df_to_list(cvd_data) if isinstance(cvd_data, pd.DataFrame) else [],
            "vwap": _df_to_list(vwap_data) if isinstance(vwap_data, pd.DataFrame) else [],
            "vol_profile": _df_to_list(vol_profile) if isinstance(vol_profile, pd.DataFrame) else [],
            "liq_bubbles": _df_to_list(liq_bubbles) if isinstance(liq_bubbles, pd.DataFrame) else [],

            "klines": _df_to_list(klines),
            "klines_5m": _df_to_list(klines_5m),
            "oi_hist": _df_to_list(oi_hist),
            "ls_ratio": _df_to_list(ls_ratio),
            "funding_hist": _df_to_list(funding_hist),

            # New Advanced Features
            "garch_vol": garch_vol,
            "funding_heatmap": funding_heatmap,
            "oi_comparison": oi_comparison,
            "dealer_pnl": dealer_pnl
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
