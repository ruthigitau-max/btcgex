"""
Institutional BTC Directional Model — Positioning & Liquidity logic.
Implements the 4-step checklist and scenario detection as requested.
"""

import pandas as pd
import numpy as np

def compute_directional_model(options_df, spot_price, key_levels, gex_profile, skew_data, pcr_data):
    """
    Evaluates the 4 MAIN SIGNALS and detects institutional scenarios.
    
    STEP 1: Skew (Sentiment)
    STEP 2: PCR (Fear/Greed)
    STEP 3: IV (Volatility State)
    STEP 4: OI Levels (Magnets)
    """
    if options_df.empty or spot_price <= 0:
        return None

    # --- Step 1: Skew Analysis ---
    skew_val = skew_data.get("skew", 0)
    skew_bias = "Bearish" if skew_val > 2 else ("Bullish" if skew_val < -2 else "Neutral")
    
    # --- Step 2: Put/Call Analysis ---
    pcr_val = pcr_data.get("vol_pcr", 1.0)
    # Institutional logic: Low PCR (<0.7) = Greed/Top, High PCR (>1.1) = Fear/Bottom
    pcr_signal = "Extreme Fear (BUY)" if pcr_val > 1.2 else ("Greed (SELL)" if pcr_val < 0.6 else "Neutral")
    
    # --- Step 3: IV State (Expected Movement) ---
    # We use median IV as a proxy for the 'current' volatility state
    current_iv = options_df["mark_iv"].median() * 100
    # Simple heuristic: BTC IVs usually baseline around 40-50%. > 60% is high.
    iv_state = "High (Big move expected)" if current_iv > 60 else ("Low (Consolidation)" if current_iv < 40 else "Normal")

    # --- Step 4: Magnet Identification ---
    # Look for the largest OI concentrations outside of the current spot
    # Identify Call Wall and Put Wall as the primary magnets
    magnets = [
        {"price": key_levels["call_wall"], "type": "Resistance / Squeeze Target", "label": "Call Wall"},
        {"price": key_levels["put_wall"], "type": "Support / Crash Zone", "label": "Put Wall"},
        {"price": key_levels["max_gamma_strike"], "type": "Price Magnet", "label": "Max Gamma"}
    ]

    # --- Scenario Detection ---
    scenarios = []
    
    # Scenario 1: Bullish Squeeze (High put buying, price not dropping)
    # Logic: Bearish Skew (high puts) + High IV + Price > Gamma Flip
    if skew_val > 5 and current_iv > 55 and spot_price > key_levels["zero_gamma"]:
        scenarios.append({
            "name": "🔥 Bullish Squeeze Potential",
            "desc": "Smart money is heavily hedged (high puts) and IV is rising, but price is holding above the flip. Dealers are forced to buy as price rises.",
            "action": "Look for LONG on breakout"
        })
        
    # Scenario 2: Momentum Continuation (Call buying increase, IV rising, Price accelerating)
    # Logic: Bullish Skew (negative) + Price > Call Wall or accelerating
    if skew_val < -3 and spot_price > key_levels["zero_gamma"]:
        scenarios.append({
            "name": "🚀 Momentum Continuation",
            "desc": "Traders are chasing calls (negative skew) and momentum is positive. Gamma squeeze in progress.",
            "action": "Trend Following (LONG)"
        })
        
    # Scenario 3: Range-Bound (Heavy OI both sides, Low IV)
    if current_iv < 45 and abs(skew_val) < 2:
        scenarios.append({
            "name": "↔️ Dealer Range / Pinning",
            "desc": "Low volatility and balanced positioning. Dealers are hedging both sides, trapping price in a range.",
            "action": "Mean Reversion / Sell Vol"
        })

    # Final Interpretation Checklist
    checklist = [
        {"label": "Skew (25d)", "value": f"{skew_val:+.1f}%", "bias": skew_bias, "signal": skew_data["status"]},
        {"label": "Put/Call Ratio", "value": f"{pcr_val:.2f}", "bias": pcr_signal, "signal": "Contrarian Indicator"},
        {"label": "Implied Vol", "value": f"{current_iv:.1f}%", "bias": iv_state, "signal": "Expected Expansion"},
        {"label": "Magnet Zone", "value": f"${key_levels['max_gamma_strike']:,.0f}", "bias": "Attractor", "signal": "Dealer Pin Level"}
    ]

    return {
        "checklist": checklist,
        "scenarios": scenarios,
        "magnets": magnets,
        "overall_bias": skew_bias,
        "iv_pct": current_iv
    }
