"""
Advanced Microstructure Calculations — V-PIN & Liquidation Cascade Forecasting.
Based on research by Easley & O'Hara (2012, 2024).
"""

import pandas as pd
import numpy as np

def calculate_vpin(trades_df: pd.DataFrame, num_buckets: int = 10) -> dict:
    """
    Calculate the Volume-Synchronized Probability of Informed Trading (V-PIN).
    
    A high V-PIN suggests that 'Informed' traders are consuming liquidity,
    often leading to a spike in toxicity and a subsequent volatility event.
    """
    if trades_df.empty or len(trades_df) < 100:
        return {"vpin": 0.5, "label": "NEUTRAL", "color": "#6c757d"}

    # Sort and split into volume buckets
    df = trades_df.sort_values("time").copy()
    
    # In Binance aggTrades: is_buyer_maker=True means the SELL side was the aggressor
    # (maker was buyer), hence it's a SELL trade.
    # is_buyer_maker=False means the BUY side was the aggressor, hence it's a BUY trade.
    df["buy_vol"] = np.where(df["is_buyer_maker"] == False, df["qty"], 0)
    df["sell_vol"] = np.where(df["is_buyer_maker"] == True, df["qty"], 0)

    total_vol = df["qty"].sum()
    bucket_vol = total_vol / num_buckets

    # Group trades into buckets by cumulative volume
    df["cum_vol"] = df["qty"].cumsum()
    df["bucket"] = (df["cum_vol"] // bucket_vol).clip(upper=num_buckets-1)

    # Calculate absolute imbalance per bucket
    bucket_stats = df.groupby("bucket").agg({"buy_vol": "sum", "sell_vol": "sum"})
    bucket_stats["imbalance"] = (bucket_stats["buy_vol"] - bucket_stats["sell_vol"]).abs()
    
    # Result is average imbalance / bucket_vol
    vpin = bucket_stats["imbalance"].sum() / total_vol
    
    # Classification
    if vpin > 0.7:
        label = "EXTREME TOXICITY"
        color = "#ff3e3e" # Red
    elif vpin > 0.5:
        label = "HIGH TOXICITY"
        color = "#ff9f1c" # Orange
    elif vpin > 0.3:
        label = "MODERATE"
        color = "#ffd166" # Yellow
    else:
        label = "LOW / STABLE"
        color = "#00ffad" # Green

    return {
        "vpin": round(vpin, 3),
        "label": label,
        "status": label,
        "color": color
    }


def forecast_cascade_risk(gex_profile: pd.Series, stability_map: dict, vpin: float, 
                           spot_price: float, zero_gamma: float) -> pd.DataFrame:
    """
    Predict the probability of a liquidation cascade at each strike.
    
    Risk Factors:
      1. Price is below Gamma Flip (Negative Gamma Zone).
      2. Strike has high Negative GEX (Dealer Accelerant).
      3. Strike has LEAKY stability (Weak Order Book Brakes).
      4. V-PIN is high (Toxic/Predatory Flow).
    """
    if gex_profile.empty or not stability_map:
        return pd.DataFrame()

    results = []
    
    # Pre-compute once outside the loop (was O(n²) before)
    max_abs = gex_profile.abs().max()
    if max_abs <= 0:
        max_abs = 1
    
    # Only relevant for Negative Gamma zones (below Flip)
    for strike, gex_val in gex_profile.items():
        # Cascade risk focuses on price levels BELOW the current spot if we are in neg gamma
        # Or generally where dealers would be forced to sell into a drop.
        if strike > spot_price * 1.1 or strike < spot_price * 0.8:
            continue
            
        is_neg_gamma_zone = strike < zero_gamma
        
        # Base Intensity: how big is the GEX wall
        abs_gex = abs(gex_val)
        
        # Stability Friction (FIRM=1, HARD=0.5, LEAKY=2.0)
        stab = stability_map.get(strike, {"label": "FIRM"})
        friction_map = {"HARD": 0.5, "FIRM": 1.0, "LEAKY": 2.5, "N/A": 1.0}
        friction = friction_map.get(stab["label"], 1.0)
        
        # Risk Score Logic:
        # If GEX is negative and we are in a negative gamma regime, risk is high.
        # If order book is LEAKY and toxicity (V-PIN) is high, risk is multiplicatively higher.
        
        # Normalized GEX weight (relative to max)
        gex_weight = abs_gex / max_abs
        
        risk_score = gex_weight * friction * (vpin + 0.5)
        
        # Only flag if in Negative Gamma Zone
        if not is_neg_gamma_zone:
            risk_score *= 0.2 # significantly lower risk in positive gamma
            
        results.append({
            "strike": strike,
            "risk_score": round(min(risk_score * 10, 100), 1), # Scale 0-100
            "status": stab["label"],
            "gex": gex_val
        })

    df = pd.DataFrame(results).sort_values("strike", ascending=False)
    return df
