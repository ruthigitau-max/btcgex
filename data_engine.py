"""
Data Engine — Fetches live BTC options and spot data from Deribit & Binance.
"""

import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta


# ─── Deribit Options Data ────────────────────────────────────────────────────

def get_deribit_options() -> pd.DataFrame:
    """
    Fetch BTC option book summaries from Deribit public API.
    Returns a DataFrame with columns: instrument_name, strike, type, expiry,
    open_interest, volume, bid_price, ask_price, mark_price, underlying_price.
    """
    url = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency"
    params = {"currency": "BTC", "kind": "option"}

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json().get("result", [])
    except Exception as e:
        print(f"[Deribit] Error fetching options: {e}")
        return _fallback_options_df()

    if not data:
        return _fallback_options_df()

    df = pd.DataFrame(data)

    # Parse instrument name  →  BTC-28MAR25-70000-C
    parts = df["instrument_name"].str.split("-", expand=True)
    df["strike"] = parts[2].astype(float)
    df["type"] = parts[3]  # C or P
    df["expiry_str"] = parts[1]

    # Parse expiry date
    df["expiry"] = pd.to_datetime(df["expiry_str"], format="%d%b%y", errors="coerce")

    # Keep useful columns
    keep = [
        "instrument_name", "strike", "type", "expiry", "expiry_str",
        "open_interest", "volume", "bid_price", "ask_price",
        "mark_price", "underlying_price",
    ]
    df = df[[c for c in keep if c in df.columns]].copy()
    df["open_interest"] = pd.to_numeric(df["open_interest"], errors="coerce").fillna(0)
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(0)

    return df


def _fallback_options_df() -> pd.DataFrame:
    """Return an empty DataFrame that matches expected schema."""
    return pd.DataFrame(columns=[
        "instrument_name", "strike", "type", "expiry", "expiry_str",
        "open_interest", "volume", "bid_price", "ask_price",
        "mark_price", "underlying_price",
    ])


# ─── Binance Spot Price ─────────────────────────────────────────────────────

def get_btc_price() -> float:
    """Fetch current BTC/USDT price from Binance."""
    url = "https://api.binance.com/api/v3/ticker/price"
    try:
        resp = requests.get(url, params={"symbol": "BTCUSDT"}, timeout=10)
        resp.raise_for_status()
        return float(resp.json()["price"])
    except Exception:
        return 0.0


# ─── Binance Funding Rate ───────────────────────────────────────────────────

def get_funding_rate() -> dict:
    """
    Fetch latest and recent historical funding rates from Binance Futures.
    Returns dict with keys: current, avg_24h, trend (bullish/bearish/neutral),
    and history (list of {time, rate}).
    """
    url = "https://fapi.binance.com/fapi/v1/fundingRate"
    try:
        resp = requests.get(url, params={"symbol": "BTCUSDT", "limit": 10}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return {"current": 0.0, "avg_24h": 0.0, "trend": "neutral", "history": []}

    if not data:
        return {"current": 0.0, "avg_24h": 0.0, "trend": "neutral", "history": []}

    rates = [float(d["fundingRate"]) for d in data]
    history = [
        {"time": datetime.fromtimestamp(d["fundingTime"] / 1000), "rate": float(d["fundingRate"])}
        for d in data
    ]

    current = rates[-1] if rates else 0.0
    avg_24h = np.mean(rates[-3:]) if len(rates) >= 3 else np.mean(rates)  # ~24h = 3 periods

    # Trend: are rates rising or falling?
    if len(rates) >= 3:
        recent_slope = rates[-1] - rates[-3]
        if recent_slope > 0.0001:
            trend = "bullish_crowd"   # crowd is long → contrarian bearish
        elif recent_slope < -0.0001:
            trend = "bearish_crowd"   # crowd is short → contrarian bullish
        else:
            trend = "neutral"
    else:
        trend = "neutral"

    return {
        "current": current,
        "avg_24h": avg_24h,
        "trend": trend,
        "history": history,
    }


# ─── Synthetic Liquidation Estimates ────────────────────────────────────────

def get_liquidation_estimates(spot_price: float) -> pd.DataFrame:
    """
    Generate synthetic liquidation clusters around the current spot price.
    Models leveraged positions at common leverage tiers.
    Returns DataFrame with columns: price, long_liq, short_liq.
    """
    if spot_price <= 0:
        return pd.DataFrame(columns=["price", "long_liq", "short_liq"])

    leverages = [5, 10, 25, 50, 100]
    rows = []

    for lev in leverages:
        # Liquidation distance ≈ 1/leverage (simplified)
        dist = 1.0 / lev

        # Longs get liquidated BELOW spot
        long_liq_price = round(spot_price * (1 - dist), -2)  # round to nearest 100
        # Shorts get liquidated ABOVE spot
        short_liq_price = round(spot_price * (1 + dist), -2)

        # Higher leverage = more volume (degens)
        magnitude = lev ** 1.5 * 100

        rows.append({"price": long_liq_price, "long_liq": magnitude, "short_liq": 0})
        rows.append({"price": short_liq_price, "long_liq": 0, "short_liq": magnitude})

    df = pd.DataFrame(rows)
    df = df.groupby("price").sum().reset_index().sort_values("price")
    return df
