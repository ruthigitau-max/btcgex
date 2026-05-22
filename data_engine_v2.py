"""
Data Engine V2 — New data fetchers for dashboard enhancements.
Covers: candlestick data, futures metrics, extended funding history,
detailed instrument greeks, and liquidation data.
"""

import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta


# ─── Binance Candlestick Data ───────────────────────────────────────────────

def get_btc_klines(interval: str = "1h", limit: int = 168) -> pd.DataFrame:
    """
    Fetch BTC/USDT candlestick data from Binance.
    Default: hourly candles for 7 days (168 candles).
    Returns DataFrame with: time, open, high, low, close, volume.
    """
    url = "https://api.binance.com/api/v3/klines"
    try:
        resp = requests.get(url, params={
            "symbol": "BTCUSDT",
            "interval": interval,
            "limit": limit,
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Binance Klines] Error: {e}")
        return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])

    if not data:
        return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])

    df = pd.DataFrame(data, columns=[
        "time", "open", "high", "low", "close", "volume",
        "close_time", "quote_vol", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore",
    ])
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df[["time", "open", "high", "low", "close", "volume"]].copy()


# ─── Binance Futures Open Interest ──────────────────────────────────────────

def get_futures_oi() -> dict:
    """
    Fetch current BTCUSDT futures open interest from Binance.
    Returns dict with: oi_value, oi_quantity, timestamp.
    """
    url = "https://fapi.binance.com/fapi/v1/openInterest"
    try:
        resp = requests.get(url, params={"symbol": "BTCUSDT"}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return {
            "oi_quantity": float(data.get("openInterest", 0)),
            "timestamp": datetime.utcnow(),
        }
    except Exception:
        return {"oi_quantity": 0, "timestamp": datetime.utcnow()}


def get_futures_oi_history(period: str = "5m", limit: int = 100) -> pd.DataFrame:
    """
    Fetch open interest history from Binance Futures.
    Returns DataFrame with: timestamp, oi (sum open interest).
    """
    url = "https://fapi.binance.com/futures/data/openInterestHist"
    try:
        resp = requests.get(url, params={
            "symbol": "BTCUSDT",
            "period": period,
            "limit": limit,
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Binance OI History] Error: {e}")
        return pd.DataFrame(columns=["timestamp", "oi"])

    if not data:
        return pd.DataFrame(columns=["timestamp", "oi"])

    df = pd.DataFrame(data)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    df["oi"] = pd.to_numeric(df["sumOpenInterest"], errors="coerce")
    return df[["timestamp", "oi"]].copy()


# ─── Binance Long/Short Ratio ──────────────────────────────────────────────

def get_long_short_ratio(period: str = "5m", limit: int = 50) -> pd.DataFrame:
    """
    Fetch top trader long/short ratio from Binance Futures.
    Returns DataFrame with: timestamp, long_ratio, short_ratio, ls_ratio.
    """
    url = "https://fapi.binance.com/futures/data/topLongShortAccountRatio"
    try:
        resp = requests.get(url, params={
            "symbol": "BTCUSDT",
            "period": period,
            "limit": limit,
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Binance L/S Ratio] Error: {e}")
        return pd.DataFrame(columns=["timestamp", "long_ratio", "short_ratio", "ls_ratio"])

    if not data:
        return pd.DataFrame(columns=["timestamp", "long_ratio", "short_ratio", "ls_ratio"])

    df = pd.DataFrame(data)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    df["long_ratio"] = pd.to_numeric(df["longAccount"], errors="coerce")
    df["short_ratio"] = pd.to_numeric(df["shortAccount"], errors="coerce")
    df["ls_ratio"] = pd.to_numeric(df["longShortRatio"], errors="coerce")
    return df[["timestamp", "long_ratio", "short_ratio", "ls_ratio"]].copy()


# ─── Extended Funding Rate History ──────────────────────────────────────────

def get_funding_rate_history(limit: int = 100) -> pd.DataFrame:
    """
    Fetch extended funding rate history from Binance Futures.
    Returns DataFrame with: timestamp, rate.
    """
    url = "https://fapi.binance.com/fapi/v1/fundingRate"
    try:
        resp = requests.get(url, params={
            "symbol": "BTCUSDT",
            "limit": limit,
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return pd.DataFrame(columns=["timestamp", "rate"])

    if not data:
        return pd.DataFrame(columns=["timestamp", "rate"])

    df = pd.DataFrame(data)
    df["timestamp"] = pd.to_datetime(df["fundingTime"], unit="ms")
    df["rate"] = pd.to_numeric(df["fundingRate"], errors="coerce")
    return df[["timestamp", "rate"]].copy()


# ─── Deribit Detailed Instrument Data (with Greeks) ─────────────────────────

def get_deribit_instruments_detailed() -> pd.DataFrame:
    """
    Fetch detailed BTC option data from Deribit including greeks.
    Uses get_book_summary_by_currency for the full dataset.
    Returns DataFrame with: instrument_name, strike, type, expiry,
    open_interest, volume, mark_price, mark_iv, delta, gamma, vega, theta.
    """
    url = "https://www.deribit.com/api/v2/public/get_book_summary_by_currency"
    params = {"currency": "BTC", "kind": "option"}

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json().get("result", [])
    except Exception as e:
        print(f"[Deribit Detailed] Error: {e}")
        return pd.DataFrame()

    if not data:
        return pd.DataFrame()

    df = pd.DataFrame(data)

    # Parse instrument name
    parts = df["instrument_name"].str.split("-", expand=True)
    df["strike"] = parts[2].astype(float)
    df["type"] = parts[3]
    df["expiry_str"] = parts[1]
    df["expiry"] = pd.to_datetime(df["expiry_str"], format="%d%b%y", errors="coerce")

    # Numeric conversions
    for col in ["open_interest", "volume", "mark_price", "mark_iv"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Greeks from Deribit (if available in the summary)
    for col in ["delta", "gamma", "vega", "theta"]:
        if col not in df.columns:
            df[col] = 0.0
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    keep = [
        "instrument_name", "strike", "type", "expiry", "expiry_str",
        "open_interest", "volume", "mark_price", "mark_iv",
        "delta", "gamma", "vega", "theta", "underlying_price",
    ]
    return df[[c for c in keep if c in df.columns]].copy()


# ─── CoinGlass Liquidation Data ─────────────────────────────────────────────

def get_coinglass_liquidations() -> pd.DataFrame:
    """
    Attempt to fetch real liquidation data from CoinGlass.
    Falls back to empty DataFrame if API is unavailable (requires API key for full access).
    Returns DataFrame with: price, long_liq, short_liq.
    """
    url = "https://open-api.coinglass.com/public/v2/liquidation/info"
    headers = {"accept": "application/json"}

    try:
        resp = requests.get(url, params={"symbol": "BTC", "time_type": 2},
                            headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == "0" and data.get("data"):
                # Parse CoinGlass format
                liq_data = data["data"]
                rows = []
                for item in liq_data:
                    rows.append({
                        "price": float(item.get("price", 0)),
                        "long_liq": float(item.get("longVolUsd", 0)),
                        "short_liq": float(item.get("shortVolUsd", 0)),
                    })
                return pd.DataFrame(rows)
    except Exception as e:
        print(f"[CoinGlass] API unavailable: {e}")

    # Return empty — caller should fallback to synthetic
    return pd.DataFrame(columns=["price", "long_liq", "short_liq"])


# ─── Intraday Klines (with taker buy volume for CVD) ────────────────────────

def get_btc_klines_intraday(interval: str = "5m", limit: int = 288) -> pd.DataFrame:
    """
    Fetch BTC/USDT 5-minute candlestick data from Binance.
    Default: 288 candles = 24 hours of 5m bars.
    Includes taker_buy_base for CVD computation.
    Returns DataFrame with: time, open, high, low, close, volume, taker_buy_base.
    """
    url = "https://api.binance.com/api/v3/klines"
    try:
        resp = requests.get(url, params={
            "symbol": "BTCUSDT",
            "interval": interval,
            "limit": limit,
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Binance Intraday Klines] Error: {e}")
        return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume", "taker_buy_base"])

    if not data:
        return pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume", "taker_buy_base"])

    df = pd.DataFrame(data, columns=[
        "time", "open", "high", "low", "close", "volume",
        "close_time", "quote_vol", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore",
    ])
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    for col in ["open", "high", "low", "close", "volume", "taker_buy_base"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df[["time", "open", "high", "low", "close", "volume", "taker_buy_base"]].copy()


# --- Order Book Depth (Anti-Spoof Averaged) --------------------------------

def get_btc_order_book(samples: int = 2, delay: float = 1.0) -> dict:
    """
    Fetch BTC/USDT order book depth from Binance, averaged over multiple samples
    to filter out spoofed (fake) liquidity.

    Based on Easley & O'Hara (2024): instantaneous depth is noisy; averaging
    over short windows provides a more accurate picture of "real" resting liquidity.

    Default: 2 samples with 1s delay (~2s total vs previous ~6s).
    Still effective for spoof detection while dramatically reducing load time.

    Returns dict with:
        bids: list of [price, avg_qty] sorted descending by price
        asks: list of [price, avg_qty] sorted ascending by price
    """
    import time as _time

    url = "https://api.binance.com/api/v3/depth"
    all_bids = {}  # price -> list of quantities across samples
    all_asks = {}

    for i in range(samples):
        try:
            resp = requests.get(url, params={"symbol": "BTCUSDT", "limit": 100}, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            for price_str, qty_str in data.get("bids", []):
                p = float(price_str)
                q = float(qty_str)
                all_bids.setdefault(p, []).append(q)

            for price_str, qty_str in data.get("asks", []):
                p = float(price_str)
                q = float(qty_str)
                all_asks.setdefault(p, []).append(q)

        except Exception as e:
            print(f"[Order Book] Sample {i+1} failed: {e}")

        if i < samples - 1:
            _time.sleep(delay)

    # Average quantities across samples (levels that disappear get lower avg)
    avg_bids = [[p, sum(qs) / samples] for p, qs in sorted(all_bids.items(), reverse=True)]
    avg_asks = [[p, sum(qs) / samples] for p, qs in sorted(all_asks.items())]

    return {"bids": avg_bids, "asks": avg_asks}


# --- Binance Aggregate Trades (for V-PIN) ---------------------------------

def get_binance_agg_trades(symbol: str = "BTCUSDT", limit: int = 1000) -> pd.DataFrame:
    """
    Fetch recent aggregated trades from Binance.
    Aggregated trades compress multiple trades at the same price & time into one.
    
    Returns DataFrame with: time, price, quantity, was_buyer_maker.
    """
    url = "https://api.binance.com/api/v3/aggTrades"
    try:
        resp = requests.get(url, params={"symbol": symbol, "limit": limit}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Binance AggTrades] Error: {e}")
        return pd.DataFrame(columns=["time", "price", "qty", "is_buyer_maker"])

    if not data:
        return pd.DataFrame(columns=["time", "price", "qty", "is_buyer_maker"])

    df = pd.DataFrame(data)
    df = df.rename(columns={
        "T": "time",
        "p": "price",
        "q": "qty",
        "m": "is_buyer_maker"
    })
    
    df["time"] = pd.to_datetime(df["time"], unit="ms")
    for col in ["price", "qty"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        
    return df[["time", "price", "qty", "is_buyer_maker"]].copy()

# --- Deribit Options Flow Scanner -----------------------------------------

def get_deribit_options_flow(limit: int = 50) -> pd.DataFrame:
    """
    Fetch recent options trades from Deribit to act as a flow scanner.
    Identifies 'Blocks' and 'Sweeps' (large trades).
    """
    url = "https://www.deribit.com/api/v2/public/get_last_trades_by_currency"
    try:
        resp = requests.get(url, params={
            "currency": "BTC",
            "kind": "option",
            "count": limit
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[Deribit Flow] Error: {e}")
        return pd.DataFrame()

    trades = data.get("result", {}).get("trades", [])
    if not trades:
        return pd.DataFrame()

    df = pd.DataFrame(trades)
    
    # Clean up and feature engineering
    df["time"] = pd.to_datetime(df["timestamp"], unit="ms")
    df["price_usd"] = df["index_price"] * df["price"] # Option price in BTC * Spot price
    df["notional"] = df["amount"] * df["index_price"]
    
    # Tagging
    df["type"] = df["instrument_name"].apply(lambda x: "CALL" if x.endswith("-C") else "PUT")
    df["strike"] = df["instrument_name"].apply(lambda x: float(x.split("-")[-2]))
    
    # Logic for Block vs Sweep (simplified: blocks usually via RPC, sweeps via book)
    # On Deribit, 'block_trade_id' presence confirms a Block.
    df["flow_type"] = df["block_trade_id"].apply(lambda x: "BLOCK" if pd.notnull(x) else "SWEEP")
    
    # Side detection (Deribit provides 'direction')
    # buy = taker bought, sell = taker sold
    df["side"] = df["direction"].apply(lambda x: "BUY" if x == "buy" else "SELL")
    
    return df[[
        "time", "instrument_name", "type", "strike", 
        "side", "amount", "price_usd", "notional", "flow_type"
    ]].copy()
