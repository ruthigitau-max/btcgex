"""
Advanced Greeks & Sentiment Calculations
Covers: Vanna, Charm, Unusual Volume/OI Activity, Options Flow changes,
Volatility Term Structure, and Put/Call Ratios.
"""

import pandas as pd
import numpy as np


def compute_vanna_exposure(df: pd.DataFrame, spot_price: float) -> pd.Series:
    """
    Approximate Dealer Net Vanna Exposure.
    Vanna = dDelta / dVol. How delta changes as implied volatility changes.
    Dealers are short options -> short vanna.
    For simplicity, if strict Deribit greeks aren't available, we approximate
    based on OI and distance to spot. If `vega` is available, we use that as a proxy weight.
    """
    if df.empty:
        return pd.Series(dtype=float)

    df = df.copy()

    # If Deribit vanna was provided, use it, else approximate
    if "vega" in df.columns and df["vega"].abs().sum() > 0:
        # Vanna is highly correlated with Vega near ATM but flips sign. 
        # A rough proxy for institutional "Vanna Wall" chart:
        df["vanna_proxy"] = np.where(
            df["type"] == "C",
            df["open_interest"] * df["vega"] * 0.1,  # Calls
            df["open_interest"] * df["vega"] * -0.1  # Puts
        )
    else:
        # Fallback approximation based on distance to spot
        distances = (df["strike"] - spot_price) / spot_price
        df["vanna_proxy"] = np.where(
            df["type"] == "C",
            df["open_interest"] * np.exp(-10 * distances**2),
            -df["open_interest"] * np.exp(-10 * distances**2)
        )

    profile = df.groupby("strike")["vanna_proxy"].sum().sort_index()
    return profile


def compute_charm_exposure(df: pd.DataFrame, spot_price: float) -> pd.Series:
    """
    Approximate Dealer Net Charm Exposure.
    Charm = dDelta / dTime (gamma bleed).
    Affects end-of-day dealer hedging as options decay.
    """
    if df.empty:
        return pd.Series(dtype=float)

    df = df.copy()
    
    # If theta is available, we use it as a proxy for time decay intensity
    if "theta" in df.columns and df["theta"].abs().sum() > 0:
        df["charm_proxy"] = np.where(
            df["type"] == "C",
            df["open_interest"] * abs(df["theta"]) * 0.05,
            -df["open_interest"] * abs(df["theta"]) * 0.05
        )
    else:
        # Fallback: OTM options lose delta over time, ITM gain delta
        distances = (df["strike"] - spot_price) / spot_price
        df["charm_proxy"] = np.where(
            df["type"] == "C",
            df["open_interest"] * distances,  # simplified
            -df["open_interest"] * distances
        )

    profile = df.groupby("strike")["charm_proxy"].sum().sort_index()
    return profile


def detect_unusual_activity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identifies strikes with unusually high volume relative to their OI.
    Signals smart money or urgent hedging.
    Returns DataFrame: strike, type, volume, open_interest, vol_oi_ratio.
    """
    if df.empty:
        return pd.DataFrame()

    df = df.copy()
    # To avoid dividing by zero
    df["oi_safe"] = df["open_interest"].replace(0, 1)
    df["vol_oi_ratio"] = df["volume"] / df["oi_safe"]

    # Filter for meaningful volume (e.g., > 100 contracts) to reduce noise
    meaningful = df[df["volume"] > 100].copy()
    
    if meaningful.empty:
        return pd.DataFrame()

    # Find outliers (> 90th percentile ratio)
    threshold = meaningful["vol_oi_ratio"].quantile(0.90)
    outliers = meaningful[meaningful["vol_oi_ratio"] >= threshold].copy()
    
    res = outliers[["strike", "type", "volume", "open_interest", "vol_oi_ratio"]].sort_values("vol_oi_ratio", ascending=False)
    return res


def compute_oi_change(current_df: pd.DataFrame, previous_df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates change in Open Interest between two snapshots.
    Useful for seeing where new positions are being built (Flow Scanner).
    """
    if current_df.empty or previous_df.empty:
        return pd.DataFrame()

    # Group by instrument to get strict comparison
    curr = current_df.groupby(["strike", "type"])["open_interest"].sum().reset_index()
    prev = previous_df.groupby(["strike", "type"])["open_interest"].sum().reset_index()

    merged = pd.merge(curr, prev, on=["strike", "type"], how="outer", suffixes=("_curr", "_prev")).fillna(0)
    merged["oi_change"] = merged["open_interest_curr"] - merged["open_interest_prev"]
    
    return merged[merged["oi_change"] != 0].copy()


def compute_vol_term_structure(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculates Average Implied Volatility (IV) per Expiry Date.
    Shows the Volatility Term Structure (Contango vs Backwardation).
    """
    if df.empty or "mark_iv" not in df.columns or "expiry" not in df.columns:
        return pd.DataFrame()

    df = df[df["mark_iv"] > 0].copy()
    
    if df.empty:
        return pd.DataFrame()

    # Volume-weighted or median IV per expiry
    grouped = df.groupby("expiry").agg({
        "mark_iv": "median",  # Median avoids extreme OTM outliers
        "volume": "sum"
    }).reset_index()
    
    # Calculate Days to Expiry (DTE)
    now = pd.Timestamp.utcnow().tz_localize(None)
    grouped["dte"] = (grouped["expiry"] - now).dt.total_seconds() / (24 * 3600)
    
    grouped = grouped[grouped["dte"] > 0].sort_values("dte")
    return grouped


def compute_pcr_history(df: pd.DataFrame) -> dict:
    """
    Computes current Put/Call Ratio (Volume and OI).
    Returns dict: oi_pcr, vol_pcr.
    """
    if df.empty:
        return {"oi_pcr": 1.0, "vol_pcr": 1.0}

    calls = df[df["type"] == "C"]
    puts = df[df["type"] == "P"]

    call_oi = calls["open_interest"].sum()
    put_oi = puts["open_interest"].sum()
    oi_pcr = (put_oi / call_oi) if call_oi > 0 else 1.0

    call_vol = calls["volume"].sum()
    put_vol = puts["volume"].sum()
    vol_pcr = (put_vol / call_vol) if call_vol > 0 else 1.0

    return {
        "oi_pcr": round(oi_pcr, 4),
        "vol_pcr": round(vol_pcr, 4)
    }


def compute_25d_skew(df: pd.DataFrame) -> dict:
    """
    Calculates the 25-delta Skew.
    Skew = IV(25d Put) - IV(25d Call)
    
    We look for instruments closest to 0.25 delta (Calls) and -0.25 delta (Puts).
    To be representative, we prioritize the front-month major expiry or 
    the expiry with the highest volume.
    """
    if df.empty or "delta" not in df.columns or "mark_iv" not in df.columns:
        return {"skew": 0.0, "put_iv": 0.0, "call_iv": 0.0, "status": "No data"}

    # Filter for options with meaningful IV and delta
    df = df[(df["mark_iv"] > 0) & (df["delta"].notnull())].copy()
    if df.empty:
        return {"skew": 0.0, "put_iv": 0.0, "call_iv": 0.0, "status": "No valid IV/Delta"}

    # Find the most liquid expiry (proxy for institutional focus)
    if "volume" in df.columns and df["volume"].sum() > 0:
        main_expiry = df.groupby("expiry")["volume"].sum().idxmax()
    else:
        main_expiry = df["expiry"].min() # nearest

    expiry_df = df[df["expiry"] == main_expiry]
    
    # Calls near 0.25 delta
    calls = expiry_df[expiry_df["type"] == "C"]
    if not calls.empty:
        # Find instrument with delta closest to 0.25
        call_25 = calls.iloc[(calls["delta"] - 0.25).abs().argmin()]
        call_iv = call_25["mark_iv"]
    else:
        call_iv = 0.0

    # Puts near -0.25 delta
    puts = expiry_df[expiry_df["type"] == "P"]
    if not puts.empty:
        # Find instrument with delta closest to -0.25
        put_25 = puts.iloc[(puts["delta"] + 0.25).abs().argmin()]
        put_iv = put_25["mark_iv"]
    else:
        put_iv = 0.0

    skew = (put_iv - call_iv) * 100 # In percentage points
    
    status = "Bearish Hedging" if skew > 2 else ("Bullish Chasing" if skew < -2 else "Neutral")
    
    return {
        "skew": round(skew, 2),
        "put_iv": round(put_iv * 100, 2),
        "call_iv": round(call_iv * 100, 2),
        "expiry": main_expiry.strftime("%d %b %y") if hasattr(main_expiry, 'strftime') else str(main_expiry),
        "status": status
    }
