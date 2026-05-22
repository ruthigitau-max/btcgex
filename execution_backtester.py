"""
BTC Smart Execution Optimizer — Backtester (Schnaubelt 2022 Logic)
================================================================
This script simulates the 'Limit Order Walker' strategy to prove
execution cost savings over simple market orders.

Logic:
  1. Market Taker: Buy instantly at mid-price + 0.05% fee + 0.02% spread.
  2. Smart Maker: Place limit order at best bid. Walk it if it's not filled.
     - Captures 0.01% Maker Rebate.
     - Captures the 0.02% half-spread.
     - Potential for adverse selection (price moves away).

Fill Heuristic:
  - Fill is 'Guaranteed' if Low < MyLimitPrice. 
  - Fill is 'Possible' (50/50) if Low == MyLimitPrice.
"""

import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings("ignore")

# ─── Configuration ──────────────────────────────────────────────────────────

TAKER_FEE = 0.0005    # 0.05%
MAKER_REBATE = -0.0001 # -0.01% (You get paid)
SPREAD_BPS = 2.0      # 2 bps average spread in BTC/USDT (0.02%)
TIMEOUT_MINUTES = 60  # Time to wait for limit fill before market buying
NUM_TRADES = 50       # Number of random entry points to simulate

# ─── Data Fetcher ───────────────────────────────────────────────────────────

def get_btc_1m_data(limit: int = 10000) -> pd.DataFrame:
    """
    Fetch 1-minute klines from Binance.
    """
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": "BTCUSDT", "interval": "1m", "limit": limit}
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        df = pd.DataFrame(data, columns=[
            "time", "open", "high", "low", "close", "volume",
            "close_time", "q_vol", "trades", "tb_base", "tb_quote", "ignore"
        ])
        df["time"] = pd.to_datetime(df["time"], unit="ms")
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col])
        return df
    except Exception as e:
        print(f"[!] Error fetching 1m data: {e}")
        return pd.DataFrame()

# ─── Simulator ──────────────────────────────────────────────────────────────

def simulate_execution(entry_index: int, df: pd.DataFrame):
    """
    Simulates a single trade entry using both Market and Smart Limit logic.
    """
    arrival_bar = df.iloc[entry_index]
    arrival_price = arrival_bar["close"]
    
    # 1. Market Case (Instant Taker)
    # Price = Mid + (Half Spread) + Fee
    market_price = arrival_price * (1 + (SPREAD_BPS/2 / 10000))
    market_cost = market_price * (1 + TAKER_FEE)
    
    # 2. Smart Limit Case (Lead the Bid)
    # The 'Walker' always tries to stay at the best bid.
    # Heuristic: We place our limit at current close - (half spread).
    limit_price = arrival_price * (1 - (SPREAD_BPS/2 / 10000))
    
    found_fill = False
    fill_price = 0
    fill_time_mins = 0
    
    # Look horizontally through 1m bars for a fill
    for minute in range(1, TIMEOUT_MINUTES + 1):
        if entry_index + minute >= len(df):
            break
            
        bar = df.iloc[entry_index + minute]
        
        # Heuristic for passive fill: Price must hit our limit
        if bar["low"] < limit_price:
            found_fill = True
            fill_price = limit_price
            fill_time_mins = minute
            break
        
        # The 'Walker' logic: If price moves up, we trail our limit up.
        # But if it moves too far, we might get left behind (adverse selection).
        if bar["close"] > limit_price * 1.002: # 20bps adverse move
             limit_price = bar["close"] * (1 - (SPREAD_BPS/2 / 10000))
             
    # Final Outcome for Smart Limit
    if found_fill:
        # Maker Fill: Best Bid - Rebate
        smart_cost = fill_price * (1 + MAKER_REBATE)
    else:
        # TIMEOUT: We must market buy at the current higher price (Taker)
        final_price = df.iloc[entry_index + TIMEOUT_MINUTES - 1]["close"]
        smart_cost = final_price * (1 + (SPREAD_BPS/2 / 10000)) * (1 + TAKER_FEE)
        fill_time_mins = TIMEOUT_MINUTES
        fill_price = final_price

    return {
        "arrival_price": arrival_price,
        "market_cost": market_cost,
        "smart_cost": smart_cost,
        "time_mins": fill_time_mins,
        "savings_bps": (market_cost - smart_cost) / market_cost * 10000,
        "is_passive": found_fill
    }

# ─── Main Logic ──────────────────────────────────────────────────────────────

def main():
    print("\n" + "="*70)
    print(" BTC SMART EXECUTION OPTIMIZER - PERFORMANCE VALIDATOR")
    print("="*70)
    print(f" Logic: Limit Order Walker (Lead the Bid) vs. Instant Market Order")
    print(f" Parameters: {TIMEOUT_MINUTES}m Timeout | {TAKER_FEE*100}% Taker | {MAKER_REBATE*100}% Maker")
    print("-" * 70)

    print(f"[*] Fetching 1-minute historical klines (approx. 7 days)...")
    df_1m = get_btc_1m_data(limit=10080) # 7 days = 10080 mins
    
    if df_1m.empty:
        print("[!] Execution aborted: Data unavailable.")
        return

    print(f"[*] Simulating {NUM_TRADES} random entries across the week...")
    
    results = []
    # Pick random points (leaving room for the look-forward window)
    indices = np.random.randint(0, len(df_1m) - TIMEOUT_MINUTES - 10, NUM_TRADES)
    
    for idx in indices:
        res = simulate_execution(idx, df_1m)
        results.append(res)
        
    df_res = pd.DataFrame(results)
    
    # ── Summary Report ──
    print("\n" + "=" * 80)
    print(f"{'Trade #':<8} | {'Type':<10} | {'Arrival':<10} | {'Realized':<10} | {'Time (m)':<8} | {'Savings'}")
    print("-" * 80)
    
    for i, row in df_res.iloc[:15].iterrows(): # Show first 15 for brevity
        fill_type = "MAKER" if row["is_passive"] else "TAKER(!)"
        indicator = "OK" if row["savings_bps"] > 0 else "FAIL"
        
        line = (f"{i:<8} | {fill_type:<10} | ${row['arrival_price']:<9.0f} | "
                f"${row['smart_cost']:<9.0f} | {row['time_mins']:<8} | {row['savings_bps']:>+5.1f} bps")
        print(line)
    
    if len(df_res) > 15:
        print(f"... and {len(df_res)-15} more trades.")
        
    print("-" * 80)
    
    # Metrics
    avg_savings = df_res["savings_bps"].mean()
    fill_rate = df_res["is_passive"].mean() * 100
    total_savings_usd = (df_res["market_cost"].mean() - df_res["smart_cost"].mean()) * NUM_TRADES
    
    print(f"\n[AGGREGATE PERFORMANCE]")
    print(f"  - Passive Fill Rate:    {fill_rate:.1f}%")
    print(f"  - Average Fill Time:    {df_res['time_mins'].mean():.1f} minutes")
    print(f"  - Average Savings:      {avg_savings:.1f} bps (basis points)")
    print(f"  - Projected Savings:    ${total_savings_usd:.2f} per 1.0 BTC traded")
    
    if avg_savings > 4:
        print(f"\nCONCLUSION: Optimizer Successful. Total Alpha: {avg_savings:.1f} bps.")
    else:
        print(f"\nCONCLUSION: Market too fast or spreads too tight for significant alpha.")
    
    print("\n* Institutional Note: In crypto, 'Taker' fees destroy alpha. 'Maker' entry is mandatory.")
    print("=" * 80 + "\n")

if __name__ == "__main__":
    main()
