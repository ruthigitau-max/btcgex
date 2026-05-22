"""
Macro-Regime Classifier for Bitcoin Volatility (Standalone Script)

Based on the SSRN Paper: 
"Regime-Switching in Bitcoin Volatility under Global Uncertainty"

This script downloads recent BTC, VIX, and DXY data, and classifies the current
market environment into one of two regimes:
 - REGIME 1: Stable/Expansion (Low VIX, Bitcoin correlates weakly with risk)
 - REGIME 2: Crisis/Volatility (High VIX, Dollar spiking, Bitcoin acts as contagion amplifier)

Run this daily to decide whether to trust Options Gamma walls (Regime 1), 
or prepare for breakouts and liquidation cascades (Regime 2).
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

try:
    import yfinance as yf
except ImportError:
    print("Error: 'yfinance' library required. Run: pip install yfinance")
    sys.exit(1)

try:
    import statsmodels.api as sm
    HAS_SM = True
except ImportError:
    HAS_SM = False
    print("Notice: 'statsmodels' not found. Falling back to heuristic SMA regime detection.")
    print("For full Markov-Switching math, run: pip install statsmodels\n")


def fetch_macro_data(days=365):
    """
    Fetch daily closes for BTC, VIX (Volatility Index), and DXY (US Dollar Index).
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    print(f"Fetching macro data for the past {days} days...")
    
    # yfinance tickers: BTC-USD, ^VIX, DX-Y.NYB
    tickers = ["BTC-USD", "^VIX", "DX-Y.NYB"]
    
    try:
        df = yf.download(tickers, start=start_date, end=end_date, interval="1d", progress=False)['Close']
        df.columns = ['BTC', 'DXY', 'VIX']  # Rename for simplicity
        df = df.dropna()
        return df
    except Exception as e:
        print(f"Failed to download data: {e}")
        sys.exit(1)

def run_markov_switching_model(df):
    """
    Fit a 2-State Markov-Switching Dynamic Regression model using VIX and DXY 
    to predict BTC Volatility Regimes.
    """
    import warnings
    warnings.filterwarnings("ignore")

    print("Fitting Markov-Switching Regime Model (Statsmodels)...")
    
    # Calculate daily returns and rolling volatility
    df = df.copy()
    df['BTC_Ret'] = df['BTC'].pct_change()
    df['BTC_Vol'] = df['BTC_Ret'].rolling(window=10).std() * np.sqrt(365) # Annualized
    
    df['VIX_Ret'] = df['VIX'].pct_change()
    df['DXY_Ret'] = df['DXY'].pct_change()
    
    model_data = df.dropna().copy()

    # The SSRN paper suggests volatility is dependent on macro factors.
    # We model BTC Volatility depending on VIX and DXY returns.
    endog = model_data['BTC_Vol']
    exog = sm.add_constant(model_data[['VIX', 'DXY']])
    
    try:
        # 2 Regimes, switching variances
        model = sm.tsa.MarkovRegression(endog, k_regimes=2, exog=exog, switching_variance=True)
        res = model.fit(disp=False)
        
        # Get the smoothed probabilities of being in Regime 1
        model_data['Prob_Regime_1'] = res.smoothed_marginal_probabilities[1]
        
        # Determine the current regime (Latest day)
        current_prob_r1 = model_data['Prob_Regime_1'].iloc[-1]
        current_regime = "CRISIS [RED]" if current_prob_r1 > 0.5 else "STABLE [GREEN]"
        
        print("\n" + "="*50)
        print("MARKOV-SWITCHING REGIME OUTPUT (True Statistical Model)")
        print("="*50)
        print(f"Latest Date: {model_data.index[-1].strftime('%Y-%m-%d')}")
        print(f"Current Regime Classification: {current_regime}")
        print(f"Probability of being in Crisis Regime: {current_prob_r1*100:.1f}%")
        print("\nModel Summary Interpretation:")
        print("If STABLE: Options walls (Gamma) are highly likely to hold. Mean-reversion trading is favored.")
        print("If CRISIS: Bitcoin acts as a contagion amplifier. High risk of walls breaking. Trend-following favored.")
        print("="*50 + "\n")
        
    except Exception as e:
        print(f"Markov Model failed to converge: {e}")
        run_heuristic_model(df)


def run_heuristic_model(df):
    """
    Fallback method using 20-day Simple Moving Average (SMA) logic based on the 
    parameters discussed in the SSRN paper (proxy method).
    """
    print("Running Lightweight Regime Proxy Model...")
    
    df = df.copy()
    df['VIX_SMA20'] = df['VIX'].rolling(window=20).mean()
    df['DXY_SMA20'] = df['DXY'].rolling(window=20).mean()
    
    latest = df.iloc[-1]
    
    # Crisis Rules: VIX is above its 20-day average AND DXY is strong
    vix_spiking = latest['VIX'] > latest['VIX_SMA20']
    dxy_strong = latest['DXY'] > latest['DXY_SMA20']
    
    if vix_spiking and dxy_strong:
        regime = "CRISIS REGIME [RED] (High Volatility, Contagion Risk)"
        advice = "Options walls are weak. Expected breakouts and liquidations. Do not fade the trend."
    elif vix_spiking and not dxy_strong:
        regime = "TRANSITION REGIME [YELLOW] (Elevated Uncertainty)"
        advice = "Volatility is rising, but Dollar is weak. Choppy price action expected. Reduce size."
    else:
        regime = "STABLE REGIME [GREEN] (Low Volatility, Mean-Reversion)"
        advice = "Options walls will act as hard boundaries. Safe to fade resistance and buy support."

    print("\n" + "="*50)
    print("MACRO REGIME OUTPUT (Heuristic Proxy)")
    print("="*50)
    print(f"Date: {df.index[-1].strftime('%Y-%m-%d')}")
    print(f"BTC Price: ${latest['BTC']:,.2f}")
    print(f"VIX Level: {latest['VIX']:.2f} (20d SMA: {latest['VIX_SMA20']:.2f})")
    print(f"DXY Level: {latest['DXY']:.2f} (20d SMA: {latest['DXY_SMA20']:.2f})")
    print("-"*50)
    print(f"STATE: {regime}")
    print(f"ADVICE: {advice}")
    print("="*50 + "\n")


if __name__ == "__main__":
    df_macro = fetch_macro_data(days=365)
    
    if HAS_SM:
        run_markov_switching_model(df_macro)
    else:
        run_heuristic_model(df_macro)
