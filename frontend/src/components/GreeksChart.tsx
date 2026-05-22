import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { GexPoint } from '../types/market';

interface GreeksChartProps {
  vanna: GexPoint[];
  charm: GexPoint[];
  spotPrice: number;
  theme?: string;
}

const GreeksChart: React.FC<GreeksChartProps> = ({ vanna, charm, spotPrice, theme = 'dark' }) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!vanna?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const chartColors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      grid: isLight ? '#e1e4e8' : '#1a1a1a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
    };

    const strikes = vanna.map(d => d.strike);

    const vannaTrace: Partial<Plotly.PlotData> = {
      x: strikes,
      y: vanna.map(d => d.value),
      type: 'scatter',
      mode: 'lines',
      name: 'Vanna (ΔVEGA/ΔSPOT)',
      line: { color: '#a855f7', width: 2 },
      fill: 'tozeroy',
      fillcolor: 'rgba(168, 85, 247, 0.1)',
    };

    const charmTrace: Partial<Plotly.PlotData> = {
      x: strikes,
      y: charm.map(d => d.value),
      type: 'scatter',
      mode: 'lines',
      name: 'Charm (ΔDELTA/ΔTIME)',
      line: { color: '#ffd60a', width: 2 },
      yaxis: 'y2',
    };

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: chartColors.bg,
      plot_bgcolor: chartColors.bg,
      font: { color: chartColors.text, family: 'Inter', size: 10 },
      showlegend: true,
      legend: { orientation: 'h', y: -0.2, font: { size: 9 } },
      margin: { l: 50, r: 50, t: 30, b: 60 },
      xaxis: {
        gridcolor: chartColors.grid,
        tickfont: { size: 9, color: chartColors.muted },
        title: { text: 'Strike', font: { size: 10 } }
      },
      yaxis: {
        gridcolor: chartColors.grid,
        tickfont: { size: 9, color: '#a855f7' },
        title: { text: 'Vanna Exposure', font: { size: 9, color: '#a855f7' } }
      },
      yaxis2: {
        overlaying: 'y',
        side: 'right',
        showgrid: false,
        tickfont: { size: 9, color: '#ffd60a' },
        title: { text: 'Charm Exposure', font: { size: 9, color: '#ffd60a' } }
      },
      shapes: [{
        type: 'line', xref: 'x', x0: spotPrice, x1: spotPrice, yref: 'paper', y0: 0, y1: 1,
        line: { color: '#00b4d8', width: 1.5, dash: 'dash' }
      }]
    };

    Plotly.react(chartRef.current, [vannaTrace, charmTrace], layout, { responsive: true, displayModeBar: false });
  }, [vanna, charm, spotPrice, theme]);

  return (
    <div className="terminal-card">
      <div className="terminal-header">Greeks Sensitivity (Vanna & Charm)</div>
      <div ref={chartRef} className="w-full h-[300px]" />
    </div>
  );
};

export default React.memo(GreeksChart);
