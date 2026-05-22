import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { Kline } from '../types/market';

interface PriceChartProps {
  klines: Kline[];
  spotPrice: number;
  callWall?: number;
  putWall?: number;
  zeroGamma?: number;
  stabilityMap?: Record<string, any>;
  liqBubbles?: any[];
  vwapData?: any[];
  volProfile?: any[];
  cvdData?: any[];
  theme?: string;
}

const PriceChart: React.FC<PriceChartProps> = ({
  klines, spotPrice, callWall, putWall, zeroGamma, stabilityMap,
  liqBubbles, vwapData, volProfile, cvdData, theme = 'dark'
}) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!klines?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const colors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      grid: isLight ? '#e1e4e8' : '#1a1a1a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
      border: isLight ? '#d1d5da' : '#333333',
    };

    const times = klines.map(k => k.time);
    const opens = klines.map(k => k.open);
    const highs = klines.map(k => k.high);
    const lows = klines.map(k => k.low);
    const closes = klines.map(k => k.close);

    const hasCvd = cvdData && cvdData.length > 0;
    const dataTraces: Partial<Plotly.PlotData>[] = [];

    // 1. Volume Profile Overlay
    if (volProfile && volProfile.length > 0) {
      dataTraces.push({
        x: volProfile.map(v => v.volume),
        y: volProfile.map(v => v.price),
        type: 'bar',
        orientation: 'h',
        name: 'Vol Profile',
        marker: { color: isLight ? 'rgba(108, 117, 125, 0.1)' : 'rgba(108, 117, 125, 0.15)', line: { width: 0 } },
        xaxis: 'x2',
        yaxis: 'y',
        hoverinfo: 'skip',
      } as any);
    }

    // 2. VWAP Shaded Bands
    if (vwapData && vwapData.length > 0) {
      const vTimes = vwapData.map(v => v.time);
      dataTraces.push({
        x: vTimes, y: vwapData.map(v => v.upper_2),
        type: 'scatter', mode: 'lines', line: { width: 0 },
        showlegend: false, hoverinfo: 'skip', yaxis: 'y',
      });
      dataTraces.push({
        x: vTimes, y: vwapData.map(v => v.lower_2),
        type: 'scatter', mode: 'lines', line: { width: 0 },
        fill: 'tonexty', fillcolor: 'rgba(0, 180, 216, 0.05)',
        name: 'VWAP ±2σ', hoverinfo: 'skip', yaxis: 'y',
      });
      dataTraces.push({
        x: vTimes, y: vwapData.map(v => v.vwap),
        type: 'scatter', mode: 'lines',
        line: { color: 'rgba(0, 180, 216, 0.6)', width: 1.5 },
        name: 'VWAP', yaxis: 'y',
      });
    }

    // 3. Main Candlestick Chart
    dataTraces.push({
      x: times, open: opens, high: highs, low: lows, close: closes,
      type: 'candlestick',
      increasing: { line: { color: '#00ffad', width: 1 }, fillcolor: 'rgba(0, 255, 173, 0.2)' },
      decreasing: { line: { color: '#ff3e3e', width: 1 }, fillcolor: 'rgba(255, 62, 62, 0.2)' },
      name: 'Price', hoverinfo: 'x+y', yaxis: 'y',
    } as any);

    // 4. CVD Panel
    if (hasCvd) {
      const cvdTimes = cvdData.map(d => d.time);
      const deltas = cvdData.map(d => d.delta);
      const cvdLine = cvdData.map(d => d.cvd);
      const deltaColors = deltas.map(d => d >= 0 ? 'rgba(0, 255, 173, 0.6)' : 'rgba(255, 62, 62, 0.6)');

      dataTraces.push({
        x: cvdTimes, y: deltas, type: 'bar', name: 'Delta',
        marker: { color: deltaColors, line: { width: 0 } },
        yaxis: 'y3', xaxis: 'x', hovertemplate: 'Δ: %{y:.2f} BTC<extra></extra>',
      } as any);

      dataTraces.push({
        x: cvdTimes, y: cvdLine, type: 'scatter', mode: 'lines',
        line: { color: '#ffd60a', width: 1.5 },
        name: 'CVD', yaxis: 'y4', xaxis: 'x', hovertemplate: 'CVD: %{y:.2f}<extra></extra>',
      } as any);
    }

    // Shapes & Annotations
    const shapes: Partial<Plotly.Shape>[] = [];
    const annotations: Partial<Plotly.Annotations>[] = [];

    const drawWall = (price: number | undefined, label: string, color: string) => {
      if (!price || price <= 0) return;
      const stab = stabilityMap && stabilityMap[price.toString()]?.label;
      const isHard = stab === 'HARD';
      shapes.push({
        type: 'line', xref: 'paper', x0: 0, x1: 1, yref: 'y', y0: price, y1: price,
        line: { color, width: isHard ? 2 : 1, dash: isHard ? 'solid' : 'dash' },
        opacity: 0.8
      });
      annotations.push({
        x: 1, xref: 'paper', xanchor: 'right', y: price, yref: 'y', yanchor: 'bottom',
        text: `<b>${label}</b>`, showarrow: false, font: { color, size: 10 },
        bgcolor: isLight ? 'rgba(255,255,255,0.9)' : 'rgba(0,0,0,0.7)', 
        bordercolor: color, borderwidth: 1, borderpad: 2
      });
    };

    drawWall(callWall, 'Call Wall', '#ff3e3e');
    drawWall(putWall, 'Put Wall', '#00ffad');
    drawWall(zeroGamma, 'Gamma Flip', '#ffd60a');

    const priceDomain: [number, number] = hasCvd ? [0.22, 1.0] : [0, 1.0];
    const cvdDomain: [number, number] = [0, 0.18];

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: colors.bg,
      plot_bgcolor: colors.bg,
      font: { color: colors.text, family: 'Inter', size: 11 },
      showlegend: false, autosize: true,
      margin: { l: 60, r: 20, t: 10, b: 30 },
      hovermode: 'x unified',
      xaxis: {
        gridcolor: colors.grid,
        tickfont: { size: 9, color: colors.muted },
        rangeslider: { visible: false }, type: 'date',
      },
      xaxis2: {
        overlaying: 'x', side: 'top', showgrid: false, zeroline: false,
        range: [0, (volProfile?.length ? Math.max(...volProfile.map(v => v.volume)) : 1) * 6],
        showticklabels: false,
      },
      yaxis: {
        domain: priceDomain, gridcolor: colors.grid,
        tickformat: '$,.0f', tickfont: { size: 10, color: colors.text }, side: 'right',
      },
      yaxis3: {
        domain: cvdDomain, gridcolor: colors.grid,
        tickfont: { size: 8, color: colors.muted }, showgrid: false,
      },
      yaxis4: {
        overlaying: 'y3', side: 'right', showgrid: false, zeroline: false,
        tickfont: { size: 8, color: '#ffd60a' },
      },
      shapes, annotations,
    };

    Plotly.react(chartRef.current, dataTraces, layout, { responsive: true, displayModeBar: false });
  }, [klines, spotPrice, callWall, putWall, zeroGamma, stabilityMap, liqBubbles, vwapData, volProfile, cvdData, theme]);

  return <div ref={chartRef} className="w-full h-full min-h-[450px]" />;
};

export default React.memo(PriceChart);
