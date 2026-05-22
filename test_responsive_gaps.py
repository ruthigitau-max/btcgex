import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta, timezone

def fetch_historical_klines(symbol="BTCUSDT", interval="1h", days=360):
    url = "https://api.binance.com/api/v3/klines"
    limit = 1000
    end_time = int(datetime.now(timezone.utc).timestamp() * 1000)
    start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)
    
    all_data = []
    import time
    
    while start_time < end_time:
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit
        }
        max_retries = 3
        for retry in range(max_retries):
            try:
                resp = requests.get(url, params=params, timeout=15)
                resp.raise_for_status()
                data = resp.json()
                break # On success, exit retry loop
            except Exception as e:
                print(f"Fetch error (retry {retry+1}/{max_retries}): {e}")
                time.sleep(2)
        else:
            print("Failed to fetch data after retries.")
            break
            
        if not data:
            break
            
        all_data.extend(data)
        new_start_time = data[-1][6] + 1
        if new_start_time <= start_time:
            break
        start_time = new_start_time
        time.sleep(0.5)
        
    df = pd.DataFrame(all_data, columns=[
        "time", "open", "high", "low", "close", "volume",
        "close_time", "quote_vol", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore",
    ])
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col])
        
    return df[["time", "open", "high", "low", "close", "volume"]].drop_duplicates("time").sort_values("time").reset_index(drop=True)

def calculate_daily_volume_profile(df, date, bin_size=50):
    day_df = df[df['time'].dt.date == date]
    if day_df.empty:
        return None, None, None
        
    min_price = int(day_df['low'].min() // bin_size) * bin_size
    max_price = int(day_df['high'].max() // bin_size + 1) * bin_size
    bins = np.arange(min_price, max_price + bin_size, bin_size)
    
    profile = {b: 0.0 for b in bins}
    for _, row in day_df.iterrows():
        candle_min = int(row['low'] // bin_size) * bin_size
        candle_max = int(row['high'] // bin_size) * bin_size
        covered_bins = np.arange(candle_min, candle_max + bin_size, bin_size)
        if len(covered_bins) > 0:
            vol_per_bin = row['volume'] / len(covered_bins)
            for b in covered_bins:
                if b in profile:
                    profile[b] += vol_per_bin
                    
    profile_series = pd.Series(profile)
    if profile_series.sum() == 0:
        return None, None, None
        
    poc = profile_series.idxmax()
    total_vol = profile_series.sum()
    target_vol = total_vol * 0.68
    
    current_vol = profile_series[poc]
    vah_idx = np.where(profile_series.index == poc)[0][0]
    val_idx = vah_idx
    
    while current_vol < target_vol:
        up_idx = vah_idx + 1 if vah_idx + 1 < len(profile_series) else None
        down_idx = val_idx - 1 if val_idx - 1 >= 0 else None
        
        up_vol = profile_series.iloc[up_idx] if up_idx is not None else -1
        down_vol = profile_series.iloc[down_idx] if down_idx is not None else -1
        
        if up_vol == -1 and down_vol == -1:
            break
            
        if up_vol >= down_vol:
            vah_idx = up_idx
            current_vol += up_vol
        else:
            val_idx = down_idx
            current_vol += down_vol
            
    vah = profile_series.index[vah_idx]
    val = profile_series.index[val_idx]
    return vah, val, poc

def run_responsive_gaps_deep_dive():
    print("Fetching 360 days of 1H data for BTCUSDT...")
    df = fetch_historical_klines(days=360)
    df['date'] = df['time'].dt.date
    df['prev_date'] = df['date'] - timedelta(days=1)
    
    dates = df['date'].unique()
    va_data = {}
    
    for d in dates:
        vah, val, poc = calculate_daily_volume_profile(df, d)
        va_data[d] = {"VAH": vah, "VAL": val, "POC": poc}
        
    trades = []
    
    in_trade = False
    trade_start_idx = 0
    trade_info = {}
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        
        # If in a trade, check exit conditions
        if in_trade:
            # Track MAE (Max Adverse Excursion) and MFE (Max Favorable Excursion)
            if trade_info['dir'] == 1:
                trade_info['max_adverse'] = min(trade_info['max_adverse'], row['low'])
                trade_info['max_favorable'] = max(trade_info['max_favorable'], row['high'])
                
                # Check targets
                # Hit Edge of Vaue Area (VAL)
                if row['high'] >= trade_info['val_target'] and trade_info['hit_edge_hour'] == -1:
                    trade_info['hit_edge_hour'] = int((row['time'] - trade_info['entry_time']).total_seconds() / 3600)
                
                # Hit POC
                if row['high'] >= trade_info['poc_target'] and trade_info['hit_poc_hour'] == -1:
                    trade_info['hit_poc_hour'] = int((row['time'] - trade_info['entry_time']).total_seconds() / 3600)
                
                # Stop loss
                if row['low'] <= trade_info['stop_loss'] and trade_info['exit_reason'] == "":
                    trade_info['exit_reason'] = "Stop Loss"
                    trade_info['exit_time'] = row['time']
                    trade_info['exit_price'] = trade_info['stop_loss']
                    
            elif trade_info['dir'] == -1:
                trade_info['max_adverse'] = max(trade_info['max_adverse'], row['high'])
                trade_info['max_favorable'] = min(trade_info['max_favorable'], row['low'])
                
                if row['low'] <= trade_info['vah_target'] and trade_info['hit_edge_hour'] == -1:
                    trade_info['hit_edge_hour'] = int((row['time'] - trade_info['entry_time']).total_seconds() / 3600)
                    
                if row['low'] <= trade_info['poc_target'] and trade_info['hit_poc_hour'] == -1:
                    trade_info['hit_poc_hour'] = int((row['time'] - trade_info['entry_time']).total_seconds() / 3600)
                    
                if row['high'] >= trade_info['stop_loss'] and trade_info['exit_reason'] == "":
                    trade_info['exit_reason'] = "Stop Loss"
                    trade_info['exit_time'] = row['time']
                    trade_info['exit_price'] = trade_info['stop_loss']
            
            # Close trade if hit targets or end of day
            if trade_info['exit_reason'] != "":
                trades.append(trade_info)
                in_trade = False
            elif row['time'].hour == 23:
                trade_info['exit_reason'] = "EOD Close"
                trade_info['exit_time'] = row['time']
                trade_info['exit_price'] = row['close']
                trades.append(trade_info)
                in_trade = False
                
            continue

        # Signal Entry (Only at 00:00 Daily Open)
        if row['time'].hour == 0:
            yest_va = va_data.get(row['prev_date'])
            if not yest_va or not yest_va['VAH']:
                continue
                
            VAH, VAL, POC = yest_va['VAH'], yest_va['VAL'], yest_va['POC']
            gap_threshold = 0.005 # 0.5% Gap Out of Value Area
            
            if row['open'] > VAH * (1 + gap_threshold):
                in_trade = True
                trade_info = {
                    'entry_time': row['time'],
                    'entry_price': row['open'],
                    'dir': -1,
                    'type': "Gap Up Short",
                    'vah_target': VAH,
                    'val_target': VAL,
                    'poc_target': POC,
                    'stop_loss': row['open'] * 1.02, # 2% hard stop
                    'max_adverse': row['high'],
                    'max_favorable': row['low'],
                    'hit_edge_hour': -1,
                    'hit_poc_hour': -1,
                    'exit_reason': "",
                    'gap_pct': (row['open'] - VAH) / VAH * 100
                }
            elif row['open'] < VAL * (1 - gap_threshold):
                in_trade = True
                trade_info = {
                    'entry_time': row['time'],
                    'entry_price': row['open'],
                    'dir': 1,
                    'type': "Gap Down Long",
                    'val_target': VAL,
                    'vah_target': VAH,
                    'poc_target': POC,
                    'stop_loss': row['open'] * 0.98,
                    'max_adverse': row['low'],
                    'max_favorable': row['high'],
                    'hit_edge_hour': -1,
                    'hit_poc_hour': -1,
                    'exit_reason': "",
                    'gap_pct': (VAL - row['open']) / VAL * 100
                }
                
    if not trades:
        print("No trades found.")
        return
        
    tdf = pd.DataFrame(trades)
    
    # Calculate Adverse/Favorable % 
    tdf['mae_pct'] = np.where(tdf['dir'] == 1, 
                              (tdf['max_adverse'] - tdf['entry_price']) / tdf['entry_price'] * 100,
                              (tdf['entry_price'] - tdf['max_adverse']) / tdf['entry_price'] * 100)
                              
    
    # Win Rates
    hit_edge = (tdf['hit_edge_hour'] != -1).mean() * 100
    hit_poc = (tdf['hit_poc_hour'] != -1).mean() * 100
    
    print("-" * 60)
    print("DEEP DIVE: RESPONSIVE OPEN GAPS (360 Days)")
    print(f"Total Gap Trades: {len(tdf)}")
    print(f"Gap Up Shorts: {len(tdf[tdf['type'] == 'Gap Up Short'])}")
    print(f"Gap Down Longs: {len(tdf[tdf['type'] == 'Gap Down Long'])}")
    print("\n-- Win Rates --")
    print(f"Returned to Value Area Edge (VAH/VAL): {hit_edge:.2f}%")
    print(f"Returned to Point of Control (POC): {hit_poc:.2f}%")
    
    # Time to Target
    edge_times = tdf[tdf['hit_edge_hour'] != -1]['hit_edge_hour']
    poc_times = tdf[tdf['hit_poc_hour'] != -1]['hit_poc_hour']
    
    print("\n-- Time to Target (Hours) --")
    print(f"Average time to hit VA Edge: {edge_times.mean():.1f} hours (Median: {edge_times.median():.0f}h)")
    if len(poc_times) > 0:
        print(f"Average time to hit POC: {poc_times.mean():.1f} hours (Median: {poc_times.median():.0f}h)")
        
    print("\n-- Drawdown (Maximum Adverse Excursion) --")
    print(f"Average Drawdown before reaching target/exit: {tdf['mae_pct'].mean():.2f}%")
    print(f"Max Drawdown experienced in a trade: {tdf['mae_pct'].min():.2f}%")
    
    print("\n-- Gap Size Correlation --")
    print(f"Average Gap Size: {tdf['gap_pct'].mean():.2f}%")
    
    # Split gap sizes to see if big gaps are less likely to fill
    median_gap = tdf['gap_pct'].median()
    small_gaps = tdf[tdf['gap_pct'] <= median_gap]
    big_gaps = tdf[tdf['gap_pct'] > median_gap]
    
    sg_edge = (small_gaps['hit_edge_hour'] != -1).mean() * 100
    bg_edge = (big_gaps['hit_edge_hour'] != -1).mean() * 100
    
    print(f"Win Rate (Edge hit) for Gaps <= {median_gap:.2f}%: {sg_edge:.2f}%")
    print(f"Win Rate (Edge hit) for Gaps > {median_gap:.2f}%: {bg_edge:.2f}%")
    
    print("-" * 60)

if __name__ == "__main__":
    run_responsive_gaps_deep_dive()
