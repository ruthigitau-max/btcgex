# BTC GEX Stream Terminal ⚡

A professional BTC Gamma Exposure (GEX) trading dashboard inspired by **SpotGamma**, **HedgePulse**, and **GEXStream**.

Built with **Streamlit** + **Plotly** — dark-mode, institutional-grade visualizations with live data.

## Features

| Visualization | Description |
|---|---|
| **Strike Magnet Heatmap** | Horizontal heatmap showing gamma intensity at each strike (red = resistance, green = support) |
| **Dealer Flow Gravity** | Zero-line oscillator showing cumulative dealer positioning (long vs short gamma) |
| **Liquidation & Gamma Ladder** | Vertical price profile with side-by-side GEX and liquidation histograms |
| **Daily/Weekly Bias Matrix** | Gauge indicators + regime detection for actionable trading bias |

## Data Sources

- **Deribit** — BTC option open interest & greeks (public API)
- **Binance** — Spot price + Funding rates (public API)
- **Liquidations** — Synthetic estimates based on leverage tiers

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the dashboard
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

## Usage

1. **GEX Profile tab** — Find your entry zones. Green bars = buy zones, Red bars = short zones.
2. **Dealer Flow tab** — See path of least resistance. Above zero = pinning, below = trending.
3. **Bias Engine tab** — Get today's and this week's trading bias with actionable signals.

## Key Concepts

- **Call Wall**: Strike with highest call OI — acts as resistance / short zone.
- **Put Wall**: Strike with highest put OI — acts as support / long zone.
- **Gamma Flip**: Price level where market shifts from pinning (mean-reversion) to trending (breakouts).
- **Positive Gamma**: Dealers hedge by buying dips/selling rips → range-bound.
- **Negative Gamma**: Dealers hedge by selling dips/buying rips → volatility expansion.
