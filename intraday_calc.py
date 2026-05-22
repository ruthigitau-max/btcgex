"""
Intraday Calculations — NY Session focused tools.
Covers: 0DTE GEX isolation, NY session OI delta, VWAP bands,
CVD (Cumulative Volume Delta), Gamma Squeeze velocity, and
Liquidation bubble estimation.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta, timezone


# ═══════════════════════════════════════════════════════════════════════════════
# 1. 0DTE / 1DTE GEX ISOLATION
# ═══════════════════════════════════════════════════════════════════════════════

def compute_0dte_gex(df: pd.DataFrame, gex_by_expiry: dict) -> pd.Series:
    """
    Filter GEX profile to ONLY include options expiring today or tomorrow.
    These short-dated options have the highest gamma impact for dealers
    and create the strongest intraday pin levels.
    
    Returns a GEX profile Series (strike -> net GEX) for 0DTE/1DTE only.
    """
    if not gex_by_expiry or df.empty:
        return pd.Series(dtype=float)

    now = datetime.utcnow()
    # Deribit uses non-zero-padded days: "7APR26" not "07APR26"
    today_str = f"{now.day}{now.strftime('%b%y').upper()}"
    tomorrow = now + timedelta(days=1)
    tomorrow_str = f"{tomorrow.day}{tomorrow.strftime('%b%y').upper()}"

    combined = pd.Series(dtype=float)
    for expiry_str, profile in gex_by_expiry.items():
        # Deribit format: "28MAR25" — compare uppercase
        if expiry_str.upper() in (today_str, tomorrow_str):
            combined = combined.add(profile, fill_value=0)

    return combined


# ═══════════════════════════════════════════════════════════════════════════════
# 2. NY SESSION CHANGE TRACKER
# ═══════════════════════════════════════════════════════════════════════════════

def compute_ny_session_delta(
    current_df: pd.DataFrame,
    ny_open_snapshot_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Compare current options OI to an 8:00 AM EST snapshot.
    Shows where institutional players built positions DURING the NY session.
    
    Returns DataFrame: strike, type, oi_now, oi_at_open, oi_change.
    """
    if current_df.empty or ny_open_snapshot_df.empty:
        return pd.DataFrame()

    curr = current_df.groupby(["strike", "type"])["open_interest"].sum().reset_index()
    snap = ny_open_snapshot_df.groupby(["strike", "type"])["open_interest"].sum().reset_index()

    merged = pd.merge(
        curr, snap, on=["strike", "type"], how="outer",
        suffixes=("_now", "_open"),
    ).fillna(0)
    merged["oi_change"] = merged["open_interest_now"] - merged["open_interest_open"]

    # Only keep meaningful changes
    significant = merged[merged["oi_change"].abs() > 0].copy()
    return significant.sort_values("oi_change", ascending=False)


# ═══════════════════════════════════════════════════════════════════════════════
# 3. VWAP + BANDS
# ═══════════════════════════════════════════════════════════════════════════════

def compute_vwap(klines_df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute Volume Weighted Average Price with ±1σ and ±2σ bands.
    Input: DataFrame with time, open, high, low, close, volume columns.
    Returns the same DataFrame with added columns:
        vwap, upper_1, lower_1, upper_2, lower_2.
    """
    if klines_df.empty:
        return klines_df

    df = klines_df.copy()
    # Typical price
    df["tp"] = (df["high"] + df["low"] + df["close"]) / 3.0
    df["tp_vol"] = df["tp"] * df["volume"]
    df["cum_vol"] = df["volume"].cumsum()
    df["cum_tp_vol"] = df["tp_vol"].cumsum()

    df["vwap"] = df["cum_tp_vol"] / df["cum_vol"]

    # Standard deviation bands
    df["sq_diff"] = ((df["tp"] - df["vwap"]) ** 2) * df["volume"]
    df["cum_sq_diff"] = df["sq_diff"].cumsum()
    df["std"] = np.sqrt(df["cum_sq_diff"] / df["cum_vol"])

    df["upper_1"] = df["vwap"] + df["std"]
    df["lower_1"] = df["vwap"] - df["std"]
    df["upper_2"] = df["vwap"] + 2 * df["std"]
    df["lower_2"] = df["vwap"] - 2 * df["std"]

    keep = ["time", "open", "high", "low", "close", "volume",
            "vwap", "upper_1", "lower_1", "upper_2", "lower_2"]
    return df[[c for c in keep if c in df.columns]].copy()


# ═══════════════════════════════════════════════════════════════════════════════
# 4. CVD (CUMULATIVE VOLUME DELTA)
# ═══════════════════════════════════════════════════════════════════════════════

def compute_cvd(klines_df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute Cumulative Volume Delta from Binance kline data.
    Binance klines include 'taker_buy_base' volume. The sell volume is
    total_volume - taker_buy_base.
    
    Delta per bar = buy_volume - sell_volume
    CVD = cumulative sum of delta
    
    Returns DataFrame: time, close, delta, cvd.
    """
    if klines_df.empty or "taker_buy_base" not in klines_df.columns:
        return pd.DataFrame(columns=["time", "close", "delta", "cvd"])

    df = klines_df.copy()
    df["buy_vol"] = pd.to_numeric(df["taker_buy_base"], errors="coerce").fillna(0)
    df["sell_vol"] = df["volume"] - df["buy_vol"]
    df["delta"] = df["buy_vol"] - df["sell_vol"]
    df["cvd"] = df["delta"].cumsum()

    return df[["time", "close", "delta", "cvd"]].copy()


# ═══════════════════════════════════════════════════════════════════════════════
# 5. GAMMA SQUEEZE VELOCITY
# ═══════════════════════════════════════════════════════════════════════════════

def compute_gamma_squeeze_velocity(
    klines_df: pd.DataFrame,
    zero_gamma: float,
) -> dict:
    """
    Measure how fast — and in what direction — price is approaching/leaving
    the Gamma Flip level.  A fast approach on volume signals a potential
    gamma squeeze.

    Returns dict:
        velocity   – price change per bar (last 6 bars) toward flip
        direction  – 'APPROACHING' | 'RETREATING' | 'AT_FLIP'
        alert      – 'SQUEEZE' | 'WARNING' | 'CALM'
        pct_away   – percentage distance from flip
        bars_to_flip – estimated bars until contact at current speed
    """
    fallback = {
        "velocity": 0, "direction": "UNKNOWN", "alert": "CALM",
        "pct_away": 0, "bars_to_flip": 999,
    }
    if klines_df.empty or zero_gamma <= 0:
        return fallback

    df = klines_df.tail(12).copy()
    if len(df) < 6:
        return fallback

    latest_price = float(df["close"].iloc[-1])
    price_6_bars_ago = float(df["close"].iloc[-6])

    distance_now = latest_price - zero_gamma
    distance_before = price_6_bars_ago - zero_gamma

    pct_away = abs(distance_now) / zero_gamma * 100

    # Velocity toward/away from flip (positive = approaching)
    velocity = abs(distance_before) - abs(distance_now)  # positive = closing gap

    # Direction
    if pct_away < 0.3:
        direction = "AT_FLIP"
    elif velocity > 0:
        direction = "APPROACHING"
    else:
        direction = "RETREATING"

    # Estimated bars to reach flip at current velocity
    if velocity > 0:
        bars_to_flip = max(1, int(abs(distance_now) / velocity))
    else:
        bars_to_flip = 999

    # Alert level
    if direction == "AT_FLIP":
        alert = "SQUEEZE"
    elif direction == "APPROACHING" and pct_away < 1.5:
        alert = "SQUEEZE"
    elif direction == "APPROACHING" and pct_away < 3:
        alert = "WARNING"
    else:
        alert = "CALM"

    return {
        "velocity": round(velocity, 2),
        "direction": direction,
        "alert": alert,
        "pct_away": round(pct_away, 2),
        "bars_to_flip": bars_to_flip,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 6. LIQUIDATION BUBBLE ESTIMATION
# ═══════════════════════════════════════════════════════════════════════════════

def compute_liq_bubbles(klines_df: pd.DataFrame) -> pd.DataFrame:
    """
    Estimate liquidation clusters from price action micro-structure.
    
    Heuristic: A bar with an unusually long wick (relative to body) AND
    above-average volume likely triggered stop-loss / liquidation cascades.
    
    Returns DataFrame: time, price (wick tip), size (relative), side ('long'/'short').
    """
    if klines_df.empty:
        return pd.DataFrame(columns=["time", "price", "size", "side"])

    df = klines_df.copy()
    df["body"] = (df["close"] - df["open"]).abs()
    df["upper_wick"] = df["high"] - df[["open", "close"]].max(axis=1)
    df["lower_wick"] = df[["open", "close"]].min(axis=1) - df["low"]
    df["range"] = df["high"] - df["low"]

    # Avoid zero division
    df["range"] = df["range"].replace(0, 0.01)

    # Volume z-score (how unusual is this bar's volume?)
    vol_mean = df["volume"].mean()
    vol_std = df["volume"].std()
    if vol_std == 0:
        vol_std = 1
    df["vol_z"] = (df["volume"] - vol_mean) / vol_std

    # Wick ratio: how much of the bar is wick vs body
    df["upper_wick_ratio"] = df["upper_wick"] / df["range"]
    df["lower_wick_ratio"] = df["lower_wick"] / df["range"]

    rows = []

    # Short liquidations (price spikes up, upper wick): price crashed up,
    # shorts got liquidated at the top
    upper_liq = df[(df["upper_wick_ratio"] > 0.4) & (df["vol_z"] > 0.8)]
    for _, row in upper_liq.iterrows():
        rows.append({
            "time": row["time"],
            "price": row["high"],
            "size": row["vol_z"] * 10,  # scale for bubble size
            "side": "short",
        })

    # Long liquidations (price crashes down, lower wick): longs got stopped out
    lower_liq = df[(df["lower_wick_ratio"] > 0.4) & (df["vol_z"] > 0.8)]
    for _, row in lower_liq.iterrows():
        rows.append({
            "time": row["time"],
            "price": row["low"],
            "size": row["vol_z"] * 10,
            "side": "long",
        })

    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["time", "price", "size", "side"])


# ═══════════════════════════════════════════════════════════════════════════════
# 7. REALIZED vs IMPLIED VOLATILITY RATIO
# ═══════════════════════════════════════════════════════════════════════════════

def compute_rv_iv_ratio(
    klines_df: pd.DataFrame,
    options_df: pd.DataFrame,
    spot_price: float,
) -> dict:
    """
    Compare Realized Volatility (from price data) to Implied Volatility
    (from ATM options near the nearest expiry).

    RV = annualized std dev of log returns
    IV = ATM mark_iv from Deribit

    Returns dict:
        rv          – realized vol (annualized %)
        iv          – implied vol (%)
        ratio       – IV / RV  (>1.3 = expensive, <0.8 = cheap)
        regime      – 'VOL_CRUSH' | 'FAIR_VALUE' | 'SQUEEZE_RISK'
        regime_color – hex color for display
        description  – human-readable interpretation
    """
    fallback = {
        "rv": 0, "iv": 0, "ratio": 1.0,
        "regime": "UNKNOWN", "regime_color": "#6c757d",
        "description": "Insufficient data.",
    }

    # ── Realized Volatility from 5-min returns ──
    if klines_df.empty or len(klines_df) < 20:
        return fallback

    df = klines_df.copy()
    df["log_ret"] = np.log(df["close"] / df["close"].shift(1))
    df = df.dropna(subset=["log_ret"])

    if df.empty:
        return fallback

    # Annualize: 288 five-minute bars per day, 365 days
    bars_per_year = 288 * 365
    rv = float(df["log_ret"].std()) * np.sqrt(bars_per_year) * 100

    # ── Implied Volatility from ATM options ──
    if options_df.empty or "mark_iv" not in options_df.columns:
        return {**fallback, "rv": round(rv, 2)}

    opts = options_df[options_df["mark_iv"] > 0].copy()
    if opts.empty:
        return {**fallback, "rv": round(rv, 2)}

    # Find nearest expiry
    if "expiry" in opts.columns:
        now = pd.Timestamp.utcnow().tz_localize(None)
        opts = opts[opts["expiry"] > now]
        if opts.empty:
            return {**fallback, "rv": round(rv, 2)}
        nearest_expiry = opts["expiry"].min()
        opts = opts[opts["expiry"] == nearest_expiry]

    # ATM = strikes closest to spot
    opts["dist"] = (opts["strike"] - spot_price).abs()
    atm_options = opts.nsmallest(4, "dist")
    iv = float(atm_options["mark_iv"].median())

    if iv <= 0 or rv <= 0:
        return {**fallback, "rv": round(rv, 2), "iv": round(iv, 2)}

    ratio = iv / rv

    # Regime classification
    if ratio > 1.3:
        regime = "VOL_CRUSH"
        regime_color = "#00b4d8"  # blue
        description = ("Options are EXPENSIVE vs reality. Dealers over-hedged. "
                       "Expect mean reversion — fade moves at Gamma Walls.")
    elif ratio < 0.8:
        regime = "SQUEEZE_RISK"
        regime_color = "#ff3e3e"  # red
        description = ("Options are CHEAP — market is complacent! Dealers under-hedged. "
                       "A volatility EXPLOSION is likely — trade breakouts.")
    else:
        regime = "FAIR_VALUE"
        regime_color = "#00ffad"  # green
        description = ("Options fairly priced. Normal hedging dynamics. "
                       "Trade the gamma levels as support/resistance.")

    return {
        "rv": round(rv, 2),
        "iv": round(iv, 2),
        "ratio": round(ratio, 3),
        "regime": regime,
        "regime_color": regime_color,
        "description": description,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 8. 0DTE STRIKE DETAILS (IV + VOLUME PER STRIKE)
# ═══════════════════════════════════════════════════════════════════════════════

def get_0dte_strike_details(
    options_df: pd.DataFrame,
    spot_price: float,
) -> pd.DataFrame:
    """
    Extract IV and Volume for each strike in 0DTE / 1DTE options.
    Returns DataFrame: strike, type, open_interest, volume, mark_iv,
                       net_gex (calls positive, puts negative).
    Only includes strikes within ±15% of spot for readability.
    """
    if options_df.empty or "expiry_str" not in options_df.columns:
        return pd.DataFrame()

    now = datetime.utcnow()
    # Deribit uses non-zero-padded days: "7APR26" not "07APR26"
    today_str = f"{now.day}{now.strftime('%b%y').upper()}"
    tomorrow = now + timedelta(days=1)
    tomorrow_str = f"{tomorrow.day}{tomorrow.strftime('%b%y').upper()}"

    # Filter to 0DTE / 1DTE
    df = options_df[options_df["expiry_str"].str.upper().isin([today_str, tomorrow_str])].copy()
    if df.empty:
        return pd.DataFrame()

    # Focus around spot ±15%
    lower = spot_price * 0.85
    upper = spot_price * 1.15
    df = df[(df["strike"] >= lower) & (df["strike"] <= upper)]

    if df.empty:
        return pd.DataFrame()

    # Ensure numeric columns
    for col in ["open_interest", "volume", "mark_iv"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Add net GEX column
    df["net_gex"] = np.where(df["type"] == "C", df["open_interest"], -df["open_interest"])

    keep = ["strike", "type", "open_interest", "volume", "mark_iv", "net_gex"]
    return df[[c for c in keep if c in df.columns]].sort_values(["strike", "type"]).copy()


# ═══════════════════════════════════════════════════════════════════════════════
# 9. AUTO BUY / SELL ZONES (QUANTITATIVE ALGO LOGIC)
# ═══════════════════════════════════════════════════════════════════════════════

def compute_trading_zones(vwap_df: pd.DataFrame, call_wall: float, put_wall: float) -> dict:
    """
    Identifies high-probability trade zones based on confluence.
    Sell Zone: Area between the Call Wall and the +1σ VWAP band.
    Buy Zone: Area between the Put Wall and the -1σ VWAP band.
    """
    if vwap_df.empty or "upper_2" not in vwap_df.columns:
        return {}

    latest_upper = float(vwap_df["upper_2"].iloc[-1])
    latest_lower = float(vwap_df["lower_2"].iloc[-1])

    sell_zone = None
    if call_wall > 0:
        sell_zone = {
            "top": max(call_wall, latest_upper),
            "bottom": min(call_wall, latest_upper)
        }

    buy_zone = None
    if put_wall > 0:
        buy_zone = {
            "top": max(put_wall, latest_lower),
            "bottom": min(put_wall, latest_lower)
        }

    return {"sell_zone": sell_zone, "buy_zone": buy_zone}


# ═══════════════════════════════════════════════════════════════════════════════
# 10. FUTURES VOLUME PROFILE
# ═══════════════════════════════════════════════════════════════════════════════

def compute_volume_profile(klines_df: pd.DataFrame, bins: int = 50) -> pd.DataFrame:
    """
    Computes a simplified Volume Profile (volume traded at price levels).
    Returns DataFrame: price, volume.
    """
    if klines_df.empty:
        return pd.DataFrame()

    df = klines_df.copy()
    # Use Typical Price to represent the bar's mean execution price
    df["tp"] = (df["high"] + df["low"] + df["close"]) / 3.0

    min_p = df["low"].min()
    max_p = df["high"].max()

    if min_p == max_p:
        return pd.DataFrame([{"price": min_p, "volume": df["volume"].sum()}])

    # Bin the typical prices and sum the volumes
    df["bin"] = pd.cut(df["tp"], bins=bins)
    vol_profile = df.groupby("bin", observed=False)["volume"].sum().reset_index()
    vol_profile["price"] = vol_profile["bin"].apply(lambda x: x.mid if pd.notnull(x) else 0)

    # Clean and sort
    vol_profile = vol_profile.dropna(subset=["price"]).sort_values("price")
    return vol_profile[["price", "volume"]].copy()
