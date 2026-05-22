import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta, timezone

def fetch_historical_klines(symbol="BTCUSDT", interval="1h", days=180):
    url = "https://api.binance.com/api/v3/klines"
    limit = 1000
    # Use timezone-aware UTC datetime
    end_time = int(datetime.now(timezone.utc).timestamp() * 1000)
    start_time = int((datetime.now(timezone.utc) - timedelta(days=days)).timestamp() * 1000)
    
    all_data = []
    
    while start_time < end_time:
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit
        }
        resp = requests.get(url, params=params)
        data = resp.json()
        
        if not data:
            break
            
        all_data.extend(data)
        start_time = data[-1][6] + 1
        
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

def run_amt_backtest():
    print("Fetching 360 days of 1H data for BTCUSDT...")
    df = fetch_historical_klines(days=360)
    print(f"Fetched {len(df)} candles.")
    
    df['date'] = df['time'].dt.date
    df['vol_sma_20'] = df['volume'].rolling(20).mean()
    df['prev_date'] = df['date'] - timedelta(days=1)
    
    dates = df['date'].unique()
    va_data = {}
    
    print("Calculating daily volume profiles...")
    for d in dates:
        vah, val, poc = calculate_daily_volume_profile(df, d)
        va_data[d] = {"VAH": vah, "VAL": val, "POC": poc}
        
    print("Running Backtest Simulator...")
    
    current_position = 0
    entry_price = 0
    trade_type = ""
    stop_loss = 0
    take_profit = 0
    
    equity = 10000
    equity_curve = [equity]
    trade_rets = []
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        prev_row = df.iloc[i-1]
        
        yest_va = va_data.get(row['prev_date'])
        if not yest_va or not yest_va['VAH']:
            continue
            
        VAH = yest_va['VAH']
        VAL = yest_va['VAL']
        POC = yest_va['POC']
        
        # Position Management
        if current_position != 0:
            if current_position == 1:
                # Check for TP or SL
                if row['high'] >= take_profit:
                    trade_pct = (take_profit - entry_price) / entry_price
                    equity *= (1 + trade_pct)
                    trade_rets.append({"type": trade_type, "pct": trade_pct, "win": 1})
                    current_position = 0
                elif row['low'] <= stop_loss:
                    trade_pct = (stop_loss - entry_price) / entry_price
                    equity *= (1 + trade_pct)
                    trade_rets.append({"type": trade_type, "pct": trade_pct, "win": 0})
                    current_position = 0
            elif current_position == -1:
                if row['low'] <= take_profit:
                    trade_pct = (entry_price - take_profit) / entry_price
                    equity *= (1 + trade_pct)
                    trade_rets.append({"type": trade_type, "pct": trade_pct, "win": 1})
                    current_position = 0
                elif row['high'] >= stop_loss:
                    trade_pct = (entry_price - stop_loss) / entry_price
                    equity *= (1 + trade_pct)
                    trade_rets.append({"type": trade_type, "pct": trade_pct, "win": 0})
                    current_position = 0
            
            # Close trade at end of day to avoid overnight drift against VA rules
            if current_position != 0 and row['time'].hour == 23:
                # Close at the 23:00 close price (effectively midnight)
                if current_position == 1:
                    trade_pct = (row['close'] - entry_price) / entry_price
                else:
                    trade_pct = (entry_price - row['close']) / entry_price
                
                win = 1 if trade_pct > 0 else 0
                equity *= (1 + trade_pct)
                trade_rets.append({"type": trade_type + " (EOD Close)", "pct": trade_pct, "win": win})
                current_position = 0
                
            equity_curve.append(equity)
            continue # Wait for trade to resolve
            
        equity_curve.append(equity)
        
        # Signal Generation
        
        # 0. Daily Open Gap (Responsive to open)
        if row['time'].hour == 0:
            if row['open'] > VAH + (VAH * 0.005): # Over 0.5% gap
                # Overpriced -> Short back to POC
                current_position = -1
                entry_price = row['open']
                take_profit = VAH # Target return to Value Area High
                stop_loss = entry_price * 1.02 # 2% hard stop
                trade_type = "Open Gap Responsive Short"
                continue
            elif row['open'] < VAL - (VAL * 0.005):
                # Underpriced -> Long back to POC
                current_position = 1
                entry_price = row['open']
                take_profit = VAL # Target return to Value Area Low
                stop_loss = entry_price * 0.98
                trade_type = "Open Gap Responsive Long"
                continue
                
        # 1. Initiating (Acceptance Trend) -> Breakout with Volume
        # Price closes outside VA with volume > 1.5x average
        is_breakout_up = row['close'] > VAH and prev_row['close'] <= VAH
        is_breakout_down = row['close'] < VAL and prev_row['close'] >= VAL
        high_vol = row['volume'] > (row['vol_sma_20'] * 1.5)
        
        if is_breakout_up and high_vol:
            current_position = 1
            entry_price = row['close']
            take_profit = entry_price * 1.03 # 3% target
            stop_loss = VAH * 0.995 # Stop just below Value Area High
            trade_type = "Initiative Long"
            # Ensure R:R is reasonable
            if (take_profit - entry_price) < (entry_price - stop_loss) * 0.8:
                current_position = 0
            if current_position == 1: continue
                
        if is_breakout_down and high_vol:
            current_position = -1
            entry_price = row['close']
            take_profit = entry_price * 0.97
            stop_loss = VAL * 1.005
            trade_type = "Initiative Short"
            if (entry_price - take_profit) < (stop_loss - entry_price) * 0.8:
                current_position = 0
            if current_position == -1: continue

        # 2. Failed Auction (V-shape Reversal)
        # Price wicks outside VA but definitively closes back inside.
        if row['high'] > VAH * 1.002 and row['close'] < VAH and prev_row['close'] <= VAH:
            current_position = -1
            entry_price = row['close']
            take_profit = POC
            stop_loss = row['high']
            trade_type = "Failed Breakout Short"
            if (entry_price - take_profit) < (stop_loss - entry_price) * 0.5:
                current_position = 0
            if current_position == -1: continue
                
        if row['low'] < VAL * 0.998 and row['close'] > VAL and prev_row['close'] >= VAL:
            current_position = 1
            entry_price = row['close']
            take_profit = POC
            stop_loss = row['low']
            trade_type = "Failed Breakout Long"
            if (take_profit - entry_price) < (entry_price - stop_loss) * 0.5:
                current_position = 0
            if current_position == 1: continue

    if len(trade_rets) == 0:
        print("No trades isolated.")
        return
        
    trades_df = pd.DataFrame(trade_rets)
    win_rate = trades_df['win'].mean() * 100
    total_trades = len(trades_df)
    ret = (equity - 10000) / 10000 * 100
    
    print("-" * 50)
    print("BACKTEST RESULTS (360 Days, Hourly)")
    print(f"Total Trades: {total_trades}")
    print(f"Win Rate: {win_rate:.2f}%")
    print(f"Total Return: {ret:.2f}% (Final Equity: ${equity:.2f})")
    print("\nTrades Breakdown:")
    breakdown = trades_df.groupby("type")['win'].agg(['count', 'mean']).rename(columns={'mean': 'win_rate'})
    print(breakdown)
    print("-" * 50)
    
if __name__ == "__main__":
    run_amt_backtest()
