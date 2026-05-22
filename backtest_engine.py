"""
Historical Backtesting Engine.
Simulates the Bias Engine logic over the last X days to generate an equity curve.
Due to public API limitations (Deribit only provides snapshot open interest),
we proxy the historical 'Gamma Flip' as a smoothed moving average of price.
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from data_engine_v2 import get_btc_klines, get_funding_rate_history
from visualizations import COLORS, DARK_LAYOUT, _apply_grid, _empty_figure

def run_historical_bias_backtest(days: int = 30) -> pd.DataFrame:
    """
    Run a simplified daily backtest of the bias engine.
    Uses 1D klines and historical funding rates.
    """
    klines = get_btc_klines(interval="1d", limit=days + 15)
    if klines.empty:
        return pd.DataFrame()
        
    # Proxy historical Gamma Flip using a 7-day SMA 
    # (Since actual historical GEX requires tick-level options databases)
    klines['SMA_7'] = klines['close'].rolling(window=7).mean()
    klines['proxy_zero_gamma'] = klines['SMA_7']
    
    # Map funding to daily average
    funding = get_funding_rate_history(limit=days * 3 + 10)
    if not funding.empty:
        funding['date'] = funding['timestamp'].dt.date
        daily_funding = funding.groupby('date')['rate'].mean().reset_index()
        daily_funding['date'] = pd.to_datetime(daily_funding['date'])
    else:
        daily_funding = pd.DataFrame(columns=['date', 'rate'])
        
    klines['date'] = klines['time'].dt.normalize()
    df = pd.merge(klines, daily_funding, on='date', how='left')
    df['rate'] = df['rate'].fillna(0)
    
    # ── Simulate Bias Score Logic ──
    df['daily_score'] = 0
    # Spot vs Gamma Flip Proxy
    df.loc[df['close'] > df['proxy_zero_gamma'], 'daily_score'] += 1
    df.loc[df['close'] < df['proxy_zero_gamma'], 'daily_score'] -= 1
    
    # Funding Rate Contrarian
    df.loc[df['rate'] > 0.0005, 'daily_score'] -= 1  # High funding -> Bearish
    df.loc[df['rate'] < -0.0005, 'daily_score'] += 1 # Negative funding -> Bullish
    
    # Generate Actionable Signal
    # >= 1 -> Long (1), <= -1 -> Short (-1), else Flat (0)
    df['signal'] = np.where(df['daily_score'] >= 1, 1, 
                   np.where(df['daily_score'] <= -1, -1, 0))
                   
    # Shift position by 1 day (trade tomorrow based on today's close)
    df['position'] = df['signal'].shift(1).fillna(0)
    
    # Calculate returns
    df['daily_return'] = df['close'].pct_change()
    df['strategy_return'] = df['position'] * df['daily_return']
    
    # Drop NaNs from rolling/shifting
    df = df.dropna(subset=['strategy_return', 'SMA_7']).copy()
    
    # Cumulative PnL (Equity Curve), starting at 100
    df['cumulative_market'] = (1 + df['daily_return']).cumprod() * 100
    df['cumulative_strategy'] = (1 + df['strategy_return']).cumprod() * 100
    
    return df


def create_backtest_chart(df: pd.DataFrame) -> go.Figure:
    """
    Line chart comparing Strategy Equity Curve vs Buy & Hold (Market).
    """
    if df.empty or 'cumulative_strategy' not in df.columns:
        return _empty_figure("No backtest data available.")

    fig = go.Figure()

    # Market Buy & Hold
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['cumulative_market'],
        mode='lines',
        name='BTC Buy & Hold',
        line=dict(color=COLORS['muted'], width=2, dash='dash'),
        hovertemplate='%{x|%b %d, %Y}<br>Buy & Hold: %{y:.1f}%<extra></extra>'
    ))

    # Strategy Equity Curve
    fig.add_trace(go.Scatter(
        x=df['date'],
        y=df['cumulative_strategy'],
        mode='lines',
        name='Bias Engine Strategy',
        line=dict(color=COLORS['green'], width=3),
        fill='tozeroy',
        fillcolor='rgba(0, 255, 173, 0.1)',
        hovertemplate='%{x|%b %d, %Y}<br>Strategy: %{y:.1f}%<extra></extra>'
    ))

    # Add final performance annotations
    final_market = df['cumulative_market'].iloc[-1] - 100
    final_strategy = df['cumulative_strategy'].iloc[-1] - 100
    
    fig.add_annotation(
        x=0.05, y=0.95, xref="paper", yref="paper",
        text=f"<b>Strategy Return: {final_strategy:+.2f}%</b><br>Market Return: {final_market:+.2f}%",
        showarrow=False,
        font=dict(color=COLORS['white'], size=14),
        bgcolor=COLORS['card_bg'],
        borderpad=6
    )

    fig.update_layout(
        **DARK_LAYOUT,
        title=dict(text="30-Day Bias Engine Backtest (Equity Curve)", font=dict(size=18)),
        xaxis_title="Date",
        yaxis_title="Cumulative Return (Base 100)",
        height=550,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    _apply_grid(fig)
    
    return fig

