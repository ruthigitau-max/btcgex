"""
GEX Wall Performance Backtester (Institutional Microstructure Logic)
===================================================================
Based on: 
  - Easley & O'Hara (2012/2024) - V-PIN & Liquidity Provision.
  - Schnaubelt (2022) - Optimal Limit Order Placement.

This tool validates if the current GEX Walls (Institutional Pins) have
historically acted as Hard Support/Resistance over the last 30 days.

Stability Score (Gaussian Proximity Math):
  HARD (>1.5)  - OB provides more liquidity than dealer gamma needs.
  FIRM (0.5-1.5) - Balanced liquidity.
  LEAKY (<0.5) - Thin order book; vulnerable to breakouts/cascades.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
import os

# Suppress pandas performance warnings
warnings.filterwarnings("ignore")

# Import our local engine modules
try:
    from data_engine import get_deribit_options, get_btc_price
    from data_engine_v2 import get_btc_klines, get_btc_order_book
    from gamma_calc import compute_gex_profile, compute_strike_stability
except ImportError:
    print("\n[!] Error: Could not import core dashboard modules.")
    print("Ensure this script is run from the root of the 'btcgamma' project.\n")
    exit(1)

# ─── Configuration ──────────────────────────────────────────────────────────

LOOKBACK_DAYS = 30
BOUNCE_THRESHOLD_PCT = 1.5   # Gain needed to count a successful reversal
BREACH_THRESHOLD_PCT = 1.0   # Closing past the wall more than this % = failure
TOUCH_ZONE_PCT = 0.5         # Price must enter this band to count as a "Touch"
STOP_LOSS_PCT = 2.0          # Stop loss for the theoretical trade

# ─── Backtest Engine ────────────────────────────────────────────────────────

def run_wall_backtest(strike: float, side: str, klines: pd.DataFrame):
    """
    Simulates trades whenever price touches the strike.
    Side: 'C' (Resistance) | 'P' (Support)
    """
    results = {
        "touches": 0,
        "successful_bounces": 0,
        "breaches": 0,
        "pnl_pct": 0.0,
        "max_drawdown_pct": 0.0
    }
    
    if klines.empty:
        return results

    in_trade = False
    entry_price = 0
    trade_start_bar = 0

    # Zone boundaries
    upper_band = strike * (1 + TOUCH_ZONE_PCT/100)
    lower_band = strike * (1 - TOUCH_ZONE_PCT/100)

    for i in range(len(klines)):
        row = klines.iloc[i]
        curr_price = row["close"]
        high = row["high"]
        low = row["low"]
        
        if not in_trade:
            # Check for entry: price enters the touch zone
            touched = False
            if side == 'C' and high >= lower_band and high <= upper_band:
                touched = True
            elif side == 'P' and low <= upper_band and low >= lower_band:
                touched = True
            
            if touched:
                results["touches"] += 1
                in_trade = True
                entry_price = strike # Assumption: limit order at exact strike
                trade_start_bar = i
        else:
            # We are in a "Fade" trade (Shorting at Calls, Buying at Puts)
            if side == 'C': # Short
                pnl = (entry_price - curr_price) / entry_price * 100
                drawdown = (high - entry_price) / entry_price * 100
                
                # Success: Price reversed by threshold
                if pnl >= BOUNCE_THRESHOLD_PCT:
                    results["successful_bounces"] += 1
                    results["pnl_pct"] += pnl
                    in_trade = False
                
                # Failure: Price breached wall and closed above
                elif curr_price > strike * (1 + BREACH_THRESHOLD_PCT/100):
                    results["breaches"] += 1
                    results["pnl_pct"] -= BREACH_THRESHOLD_PCT
                    in_trade = False
                
                # Hard Stop Loss
                elif drawdown > STOP_LOSS_PCT:
                    results["pnl_pct"] -= STOP_LOSS_PCT
                    in_trade = False

            else: # side == 'P' (Long)
                pnl = (curr_price - entry_price) / entry_price * 100
                drawdown = (entry_price - low) / entry_price * 100
                
                # Success
                if pnl >= BOUNCE_THRESHOLD_PCT:
                    results["successful_bounces"] += 1
                    results["pnl_pct"] += pnl
                    in_trade = False
                
                # Failure
                elif curr_price < strike * (1 - BREACH_THRESHOLD_PCT/100):
                    results["breaches"] += 1
                    results["pnl_pct"] -= BREACH_THRESHOLD_PCT
                    in_trade = False
                
                # Stop Loss
                elif drawdown > STOP_LOSS_PCT:
                    results["pnl_pct"] -= STOP_LOSS_PCT
                    in_trade = False
                    
            # Auto-exit after 48 hours to avoid stale trades
            if in_trade and (i - trade_start_bar) > 48:
                results["pnl_pct"] += pnl
                in_trade = False

    return results

# ─── Main Execution ─────────────────────────────────────────────────────────

def main():
    print("\n" + "="*70)
    print(" BTC GEX WALL PERFORMANCE BACKTESTER (Research-Grade)")
    print("="*70)
    print(f" Period: Last {LOOKBACK_DAYS} Days (1h Data)")
    print(f" Model: Gaussian Stability + Level Rejection (Easley & O'Hara)")
    print("-"*70)

    # 1. Fetch live structure
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        print("[1/4] Fetching current GEX profile (Deribit)...")
        options = get_deribit_options()
        spot = get_btc_price()
        gex_profile = compute_gex_profile(options)

        print("[2/4] Sampling Order Book anti-spoof depth (Binance)...")
        ob = get_btc_order_book(samples=3, delay=1.0)
        stability_map = compute_strike_stability(gex_profile, ob, spot)

        print(f"[3/4] Downloading {LOOKBACK_DAYS}d historical price data...")
        klines = get_btc_klines(interval="1h", limit=LOOKBACK_DAYS * 24)

    print("[4/4] Simulating level rejections across all strikes...")
    
    # Filter to top strikes near spot
    relevant_strikes = gex_profile.index[
        (gex_profile.index >= spot * 0.90) & (gex_profile.index <= spot * 1.10)
    ]
    
    backtest_data = []
    for strike in relevant_strikes:
        # Determine side (If GEX > 0, usually implies Call Wall dynamics for dealers)
        # However, Deribit labels often have both. We check which one is dominant.
        side = 'C' if gex_profile.loc[strike] > 0 else 'P'
        
        stab = stability_map.get(strike, {"score": 0, "label": "N/A"})
        perf = run_wall_backtest(strike, side, klines)
        
        if perf["touches"] > 0:
            success_rate = (perf["successful_bounces"] / perf["touches"]) * 100
            backtest_data.append({
                "Strike": f"${strike:,.0f}",
                "Stability": f"{stab['label']}",
                "Score": f"{stab['score']}x",
                "Touches": perf["touches"],
                "Bounces": perf["successful_bounces"],
                "Breaches": perf["breaches"],
                "Win %": f"{success_rate:.1f}%",
                "Total PnL": f"{perf['pnl_pct']:+.2f}%"
            })

    # 2. Print Summary Table
    df_res = pd.DataFrame(backtest_data)
    
    if df_res.empty:
        print("\n[!] No strikes near current spot price were touched in the last 30 days.")
        print("    Market may be in price discovery mode.")
    else:
        print("\n" + "="*110)
        # Manual column padding for non-Rich terminals
        header = f"{'Strike':<10} | {'Status':<8} | {'Score':<8} | {'Touch':<6} | {'Bounce':<6} | {'Breach':<6} | {'Win %':<8} | {'PnL'}"
        print(header)
        print("-" * 110)
        
        for _, row in df_res.iterrows():
            # Manual indicator for Windows terminal
            indicator = "[H]" if row["Stability"] == "HARD" else ("[L]" if row["Stability"] == "LEAKY" else "[F]")
            line = f"{row['Strike']:<10} | {indicator} {row['Stability']:<6} | {row['Score']:<8} | {row['Touches']:<6} | {row['Bounces']:<6} | {row['Breaches']:<6} | {row['Win %']:<8} | {row['Total PnL']}"
            print(line)
        print("="*110)

    # 3. Final Conclusion Logic
    print("\n[RESEARCH CONCLUSION]")
    hard_wins = df_res[df_res["Stability"] == "HARD"]["Win %"].str.rstrip('%').astype(float).mean() if not df_res.empty else 0
    leaky_wins = df_res[df_res["Stability"] == "LEAKY"]["Win %"].str.rstrip('%').astype(float).mean() if not df_res.empty else 0
    
    if hard_wins > leaky_wins:
        print(f"  OK Validation Successful: HARD walls have a {hard_wins:.1f}% win rate vs LEAKY at {leaky_wins:.1f}%.")
        print("  Institutional Liquidity Provision (HARD) acts as a superior barrier.")
    else:
        print("  Anomaly Detected: Leaky walls performed better or insufficient data points.")
    
    print("\n* Strategy Note: Only fade [HARD] walls. Trade the breakouts on [LEAK] walls.\n")

if __name__ == "__main__":
    main()
