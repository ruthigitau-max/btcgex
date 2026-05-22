from fastapi import APIRouter, HTTPException
import pandas as pd
from data_engine_v2 import get_btc_klines

router = APIRouter(prefix="/api", tags=["AMT"])

def calculate_va_metrics(df, bin_size=50):
    if df.empty:
        return {"vah": 0, "val": 0, "poc": 0}
        
    import numpy as np
    min_price = int(df['low'].min() // bin_size) * bin_size
    max_price = int(df['high'].max() // bin_size + 1) * bin_size
    bins = np.arange(min_price, max_price + bin_size, bin_size)
    
    profile = {b: 0.0 for b in bins}
    for _, row in df.iterrows():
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
        return {"vah": 0, "val": 0, "poc": 0}
        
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
            
    return {
        "vah": float(profile_series.index[vah_idx]),
        "val": float(profile_series.index[val_idx]),
        "poc": float(poc)
    }

@router.get("/amt")
async def get_amt_data():
    """Returns Auction Market Theory (AMT) Value Area metrics."""
    try:
        klines = get_btc_klines(interval="1h", limit=48)
        if klines.empty:
            return {"yesterday": None, "today": None}
            
        klines['date'] = klines['time'].dt.date
        dates = sorted(klines['date'].unique())
        
        results = {}
        if len(dates) >= 2:
            yest_date = dates[-2]
            today_date = dates[-1]
            yest_df = klines[klines['date'] == yest_date]
            today_df = klines[klines['date'] == today_date]
            results["yesterday"] = calculate_va_metrics(yest_df)
            results["today"] = calculate_va_metrics(today_df)
        else:
            results["yesterday"] = None
            results["today"] = calculate_va_metrics(klines)
            
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
