"""
Gamma Calculations — GEX profile, key levels, regime detection, and bias engine.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def compute_gex_profile(df: pd.DataFrame) -> pd.Series:
    """
    Compute Net Gamma Exposure per strike.
    Calls contribute positive gamma, puts contribute negative gamma.

    Since Deribit's book summary doesn't provide per-instrument gamma,
    we apply a Gaussian ATM-proximity weight as a gamma proxy:
      gamma_proxy = exp(-0.5 * (distance_from_spot / sigma)^2)
    This ensures ATM options dominate the profile (as they should),
    while far OTM options contribute near-zero.

    Returns a Series indexed by strike price.
    """
    if df.empty:
        return pd.Series(dtype=float)

    df = df.copy()

    # Determine spot price from the data
    spot = df["underlying_price"].median() if "underlying_price" in df.columns else df["strike"].median()
    if spot <= 0:
        spot = df["strike"].median()

    # Gamma proxy: Gaussian decay from ATM (sigma=5% of spot)
    sigma = 0.05
    distance = (df["strike"] - spot) / spot
    gamma_weight = np.exp(-0.5 * (distance / sigma) ** 2)

    # If actual gamma is available and non-zero, prefer it
    if "gamma" in df.columns and df["gamma"].abs().sum() > 0:
        gamma_weight = df["gamma"].abs()
        # Normalize so max weight = 1
        max_g = gamma_weight.max()
        if max_g > 0:
            gamma_weight = gamma_weight / max_g

    df["gex"] = np.where(
        df["type"] == "C",
        df["open_interest"] * gamma_weight,
        -df["open_interest"] * gamma_weight,
    )
    profile = df.groupby("strike")["gex"].sum().sort_index()
    return profile



def compute_gex_heatmap(df: pd.DataFrame) -> dict:
    """
    Computes a heatmap of GEX exposure across strikes and expiries.
    Returns: {
        "strikes": [list of strikes],
        "expiries": [list of expiries],
        "values": [[2D matrix of GEX values]]
    }
    """
    if df.empty:
        return {"strikes": [], "expiries": [], "values": []}

    df = df.copy()
    spot = df["underlying_price"].median() if "underlying_price" in df.columns else df["strike"].median()
    
    # Simple GEX proxy for heatmap
    df["gex"] = np.where(df["type"] == "C", df["open_interest"], -df["open_interest"])
    
    # Filter strikes near ATM for better visualization (±25% range)
    strike_min = spot * 0.75
    strike_max = spot * 1.25
    df = df[(df["strike"] >= strike_min) & (df["strike"] <= strike_max)]
    
    # Group by expiry and strike
    matrix_df = df.groupby(["expiry_str", "strike"])["gex"].sum().unstack(fill_value=0)
    
    # Sort expiries chronologically (Deribit format: DDMMMYY)
    def parse_expiry(s):
        try:
            return datetime.strptime(s, "%d%b%y")
        except:
            return datetime.max
            
    expiries = sorted(matrix_df.index.tolist(), key=parse_expiry)
    matrix_df = matrix_df.loc[expiries]
    
    strikes = matrix_df.columns.tolist()
    values = matrix_df.values.tolist()

    
    return {
        "strikes": [float(s) for s in strikes],
        "expiries": expiries,
        "values": values
    }


def compute_gex_by_expiry(df: pd.DataFrame) -> dict:
    """
    Compute Net Gamma Exposure per strike, separated by expiry date.
    Returns a dict mapping expiry strings (e.g. '28MAR25') to a Series of GEX profile.
    """
    if df.empty or "expiry_str" not in df.columns:
        return {}

    df = df.copy()
    df["gex"] = np.where(
        df["type"] == "C",
        df["open_interest"],
        -df["open_interest"],
    )
    
    exposure_by_expiry = {}
    for expire_val in df["expiry_str"].unique():
        sub_df = df[df["expiry_str"] == expire_val]
        profile = sub_df.groupby("strike")["gex"].sum().sort_index()
        exposure_by_expiry[expire_val] = profile
        
    return exposure_by_expiry
def find_key_levels(df: pd.DataFrame, gex_profile: pd.Series) -> dict:
    """
    Identify key trading levels from the options data.
    Returns dict with: call_wall, put_wall, zero_gamma, max_gamma_strike.
    """
    result = {
        "call_wall": 0.0,
        "put_wall": 0.0,
        "zero_gamma": 0.0,
        "max_gamma_strike": 0.0,
    }

    if df.empty or gex_profile.empty:
        return result

    # Call Wall = strike with highest call open interest
    calls = df[df["type"] == "C"]
    if not calls.empty:
        call_oi = calls.groupby("strike")["open_interest"].sum()
        result["call_wall"] = call_oi.idxmax()

    # Put Wall = strike with highest put open interest
    puts = df[df["type"] == "P"]
    if not puts.empty:
        put_oi = puts.groupby("strike")["open_interest"].sum()
        result["put_wall"] = put_oi.idxmax()

    # Zero Gamma (Gamma Flip) = strike where cumulative GEX crosses zero
    cumulative = gex_profile.cumsum()
    if len(cumulative) > 1:
        # Find where sign changes
        sign_changes = cumulative * cumulative.shift(1)
        crossings = sign_changes[sign_changes < 0]
        if not crossings.empty:
            result["zero_gamma"] = crossings.index[len(crossings) // 2]
        else:
            # Fallback: strike closest to zero cumulative GEX
            result["zero_gamma"] = cumulative.abs().idxmin()

    # Max Gamma Strike = strike with largest absolute GEX
    result["max_gamma_strike"] = gex_profile.abs().idxmax()

    return result


def compute_dealer_flow(gex_profile: pd.Series, spot_price: float) -> dict:
    """
    Compute a dealer flow oscillator value.
    Positive = dealers are long gamma (suppressing volatility).
    Negative = dealers are short gamma (amplifying volatility).
    Returns dict with: value, normalized (-100 to 100), zone label.
    """
    if gex_profile.empty or spot_price <= 0:
        return {"value": 0, "normalized": 0, "zone": "Neutral"}

    # Use cumulative GEX to match the Zero-Line Oscillator chart
    cumulative_gex = gex_profile.cumsum()
    
    # Find cumulative GEX at the strike closest to spot price
    closest_strike = cumulative_gex.index[np.abs(cumulative_gex.index - spot_price).argmin()]
    spot_flow = cumulative_gex.loc[closest_strike]
    
    # Normalize to -100..+100 range based on max peak/trough
    max_abs_flow = cumulative_gex.abs().max()
    if max_abs_flow > 0:
        normalized = (spot_flow / max_abs_flow) * 100
    else:
        normalized = 0
        
    normalized = max(-100, min(100, normalized))

    # Zone classification
    if normalized > 30:
        zone = "Strong Long Gamma"
    elif normalized > 10:
        zone = "Mild Long Gamma"
    elif normalized > -10:
        zone = "Neutral"
    elif normalized > -30:
        zone = "Mild Short Gamma"
    else:
        zone = "Strong Short Gamma"

    return {"value": round(spot_flow, 2), "normalized": round(normalized, 2), "zone": zone}


def determine_regime(spot_price: float, zero_gamma: float) -> dict:
    """
    Determine current gamma regime based on spot vs gamma flip level.
    Returns dict with: regime, description, color, trade_style.
    """
    if zero_gamma <= 0 or spot_price <= 0:
        return {
            "regime": "Unknown",
            "description": "Insufficient data to determine regime.",
            "color": "#6c757d",
            "trade_style": "Wait for data.",
        }

    if spot_price > zero_gamma:
        return {
            "regime": "Positive Gamma (PINNING)",
            "description": "Dealers are long gamma — they BUY dips and SELL rips. "
                           "Market tends to stay range-bound near magnet levels.",
            "color": "#00ffad",
            "trade_style": "Mean Reversion — Fade the walls. "
                           "Short at Call Wall, Long at Put Wall.",
        }
    else:
        return {
            "regime": "Negative Gamma (TRENDING)",
            "description": "Dealers are short gamma — they SELL into dips and BUY into rips. "
                           "Market tends to accelerate moves and break levels.",
            "color": "#ff3e3e",
            "trade_style": "Momentum — Trade the breakouts. "
                           "Follow the direction of the break through gamma flip.",
        }


def compute_daily_weekly_bias(
    spot_price: float,
    zero_gamma: float,
    funding: dict,
    df: pd.DataFrame,
) -> dict:
    """
    Compute Daily and Weekly trading bias signals.
    Returns dict with: daily_bias, weekly_bias, combined_signal, daily_score, weekly_score.
    """
    daily_score = 0
    weekly_score = 0

    # ── Daily Bias ──
    # Factor 1: Spot vs Gamma Flip
    if zero_gamma > 0:
        if spot_price > zero_gamma:
            daily_score += 1  # Price above flip = supportive
        else:
            daily_score -= 1  # Price below flip = vulnerable

    # Factor 2: Funding Rate (contrarian)
    fr = funding.get("current", 0)
    if fr > 0.0005:
        daily_score -= 1  # Very high funding = crowded longs → bearish signal
    elif fr < -0.0005:
        daily_score += 1  # Negative funding = crowded shorts → bullish signal

    # Factor 3: Distance to walls
    if zero_gamma > 0:
        dist_to_flip_pct = (spot_price - zero_gamma) / zero_gamma * 100
        if dist_to_flip_pct > 3:
            daily_score += 1  # Comfortably above flip
        elif dist_to_flip_pct < -3:
            daily_score -= 1  # Well below flip

    # ── Weekly Bias ──
    # Factor 1: Friday expiry OI concentration
    if not df.empty and "expiry" in df.columns:
        now = datetime.utcnow()
        # Find the nearest Friday expiry
        upcoming = df[df["expiry"] >= now].copy()
        if not upcoming.empty:
            weekly_oi = upcoming.groupby("strike")["open_interest"].sum()
            if not weekly_oi.empty:
                dominant_strike = weekly_oi.idxmax()
                if spot_price > dominant_strike:
                    weekly_score += 1
                else:
                    weekly_score -= 1

    # Factor 2: Funding trend
    trend = funding.get("trend", "neutral")
    if trend == "bearish_crowd":
        weekly_score += 1  # Shorts crowded → squeeze potential
    elif trend == "bullish_crowd":
        weekly_score -= 1  # Longs crowded → dump potential

    # Factor 3: Total gamma tilt
    if not df.empty:
        call_oi_total = df[df["type"] == "C"]["open_interest"].sum()
        put_oi_total = df[df["type"] == "P"]["open_interest"].sum()
        pcr = put_oi_total / call_oi_total if call_oi_total > 0 else 1
        if pcr > 1.2:
            weekly_score += 1  # High put/call ratio = hedged → bullish
        elif pcr < 0.7:
            weekly_score -= 1  # Low put/call ratio = complacent → bearish

    # ── Classify ──
    daily_bias = _score_to_bias(daily_score)
    weekly_bias = _score_to_bias(weekly_score)

    # Combined signal
    d_bias = daily_bias.replace("STRONG ", "")
    w_bias = weekly_bias.replace("STRONG ", "")
    
    combos = {
        ("BULLISH", "BULLISH"): "🟢 Aggressive Longs",
        ("BULLISH", "BEARISH"): "🟡 Choppy — Reduce Size",
        ("BULLISH", "NEUTRAL"): "🟢 Lean Long",
        ("BEARISH", "BULLISH"): "🟡 Buy the Dip Opportunity",
        ("BEARISH", "BEARISH"): "🔴 Aggressive Shorts",
        ("BEARISH", "NEUTRAL"): "🔴 Lean Short",
        ("NEUTRAL", "BULLISH"): "🟢 Lean Long (Patient)",
        ("NEUTRAL", "BEARISH"): "🔴 Lean Short (Patient)",
        ("NEUTRAL", "NEUTRAL"): "⚪ Flat — Wait for Setup",
    }
    combined = combos.get((d_bias, w_bias), "⚪ No Clear Signal")
    
    # Elevate conviction if daily signal is strong
    if "STRONG" in daily_bias and "Aggressive" in combined:
        combined = combined.replace("Aggressive", "🔥 MAX CONVICTION")
    elif "STRONG" in daily_bias and "Lean" in combined:
        combined = combined.replace("Lean ", "Strong Lean ")

    return {
        "daily_bias": daily_bias,
        "weekly_bias": weekly_bias,
        "combined_signal": combined,
        "daily_score": daily_score,
        "weekly_score": weekly_score,
    }


def _score_to_bias(score: int) -> str:
    if score >= 2:
        return "STRONG BULLISH"
    elif score <= -2:
        return "STRONG BEARISH"
    elif score >= 1:
        return "BULLISH"
    elif score <= -1:
        return "BEARISH"
    else:
        return "NEUTRAL"


def compute_strike_stability(gex_profile: pd.Series, order_book: dict, spot_price: float,
                              depth_pct: float = 0.0025) -> dict:
    """
    Compute a 'Wall Stability Score' for each strike in the GEX profile.

    Based on Easley & O'Hara (2024): compare resting order-book liquidity
    against the dealer's gamma hedging obligation at each strike.

    Approach: The Binance spot order book covers a narrow range (~$200) around
    the current price. We compute total resting liquidity and distribute it
    proportionally — strikes near spot get full credit, distant strikes less.
    The score is the ratio of available depth to GEX concentration.

    Score thresholds (relative to median):
      > 1.5x median -> HARD   (well defended)
      > 0.5x median -> FIRM   (balanced)
      < 0.5x median -> LEAKY  (vulnerable)

    Returns:
        dict mapping strike -> {score, label, emoji}
    """
    if gex_profile.empty or not order_book.get("bids") or not order_book.get("asks"):
        return {}

    # Calculate total order book depth (both sides) in BTC
    total_bid_depth = sum(qty for _, qty in order_book.get("bids", []))
    total_ask_depth = sum(qty for _, qty in order_book.get("asks", []))
    total_depth_btc = total_bid_depth + total_ask_depth

    if total_depth_btc <= 0 or spot_price <= 0:
        return {}

    # Convert total depth to USD
    total_depth_usd = total_depth_btc * spot_price

    # For each strike: compute a "defensibility" score
    # = (proximity_weight * total_depth_usd) / (gex_concentration * spot_price)
    # proximity_weight decays as strike moves away from spot
    stability_map = {}
    raw_scores = {}

    for strike in gex_profile.index:
        abs_gex = abs(gex_profile.loc[strike])

        if abs_gex < 1:
            stability_map[strike] = {"score": 99.0, "label": "N/A", "emoji": ""}
            continue

        # Distance from spot as a fraction (0 = at spot, 1 = 100% away)
        dist_frac = abs(strike - spot_price) / spot_price

        # Gaussian proximity weight: peaks at spot, decays with distance
        # sigma=0.05 means strikes within ~5% of spot get meaningful weight
        proximity = np.exp(-0.5 * (dist_frac / 0.05) ** 2)

        # Effective depth available at this strike
        effective_depth = proximity * total_depth_usd

        # GEX obligation in USD terms
        gex_obligation = abs_gex * spot_price

        # Score: how well can the OB absorb dealer hedging at this strike
        score = effective_depth / gex_obligation if gex_obligation > 0 else 99.0

        raw_scores[strike] = score

    # Normalize scores relative to the median for intuitive thresholds
    if raw_scores:
        score_vals = [v for v in raw_scores.values() if v < 90]
        if score_vals:
            median_score = np.median(score_vals)
        else:
            median_score = 1.0
        if median_score <= 0:
            median_score = 1.0

        for strike, score in raw_scores.items():
            normalized = score / median_score

            if normalized >= 1.5:
                label = "HARD"
                emoji = "[HARD]"
            elif normalized >= 0.5:
                label = "FIRM"
                emoji = "[FIRM]"
            else:
                label = "LEAKY"
                emoji = "[LEAK]"

            # Cap display score at 9.9x for clean chart labels
            display_score = min(normalized, 9.9)

            stability_map[strike] = {
                "score": round(display_score, 1),
                "label": label,
                "emoji": emoji,
            }

    return stability_map

def compute_stressed_gex(gex_profile: pd.Series, spot_price: float, spot_shock_pct: float, iv_shock_pct: float) -> dict:
    """
    Simulate the new GEX profile under extreme market shocks.
    This provides an institutional-grade rough approximation of dealer positioning shifts.
    """
    if gex_profile.empty:
        return {"profile": pd.Series(), "new_spot": 0, "zero_gamma": 0, "call_wall": 0, "put_wall": 0}
        
    new_spot = spot_price * (1 + spot_shock_pct / 100)
    
    # 1. Spot Shock Effect
    # When spot moves, Gamma for options at the new spot increases, and moves away decrease.
    # We apply a Gaussian shift to approximate the "moneyness" shift across strikes.
    stressed_profile = gex_profile.copy()
    
    for strike in stressed_profile.index:
        dist_old = abs(strike - spot_price) / spot_price
        dist_new = abs(strike - new_spot) / new_spot
        
        # If strike is closer to new spot, Gamma increases. If further, it decays.
        # Max magnification ~2.5x near the money in a crash.
        shift_factor = np.exp(-0.5 * (dist_new / 0.05)**2) / (np.exp(-0.5 * (dist_old / 0.05)**2) + 0.01)
        
        # 2. IV Shock Effect
        # Higher IV flattens the distribution (lowers peak gamma but widens it).
        if iv_shock_pct > 0:
            iv_scale = 1 - min(0.5, iv_shock_pct / 200) # IV spikes squash the curve
        else:
            iv_scale = 1 + min(0.5, abs(iv_shock_pct) / 100) # IV crushes concentrate the curve
            
        final_multiplier = np.clip(shift_factor * iv_scale, 0.2, 3.0)
        
        # Directional impact
        if spot_shock_pct < 0 and strike > new_spot:
             # Dropping spot destroys far OTM call gamma
             final_multiplier *= 0.5
        elif spot_shock_pct > 0 and strike < new_spot:
             # Rising spot destroys far OTM put gamma
             final_multiplier *= 0.5
             
        stressed_profile[strike] *= final_multiplier

    # Find new key levels
    call_wall = stressed_profile[stressed_profile > 0].idxmax() if not stressed_profile[stressed_profile > 0].empty else 0
    put_wall = stressed_profile[stressed_profile < 0].idxmin() if not stressed_profile[stressed_profile < 0].empty else 0
    
    cumulative = stressed_profile.cumsum()
    zero_gamma = 0
    sign_changes = cumulative * cumulative.shift(1)
    crossings = sign_changes[sign_changes < 0]
    if not crossings.empty:
        zero_gamma = crossings.index[len(crossings) // 2]
    else:
        zero_gamma = cumulative.abs().idxmin()

    return {
        "profile": stressed_profile,
        "new_spot": new_spot,
        "zero_gamma": zero_gamma,
        "call_wall": call_wall,
        "put_wall": put_wall
    }
