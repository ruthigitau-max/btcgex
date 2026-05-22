import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { CascadeRisk } from '../types/market';

interface CascadeRiskChartProps {
  data: CascadeRisk[];
  spotPrice: number;
  theme?: string;
}

const CascadeRiskChart: React.FC<CascadeRiskChartProps> = ({ data, spotPrice, theme = 'dark' }) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const chartColors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      grid: isLight ? '#e1e4e8' : '#1a1a1a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
    };

    const prices = data.map(d => d.price);
    const risk = data.map(d => d.cascade_risk);
    const liqs = data.map(d => d.total_liq_volume);

    const riskTrace: Partial<Plotly.PlotData> = {
      x: prices,
      y: risk,
      type: 'scatter',
      mode: 'lines',
      name: 'Cascade Intensity',
      line: { color: '#ff3e3e', width: 2, shape: 'spline' },
      fill: 'tozeroy',
      fillcolor: 'rgba(255, 62, 62, 0.1)',
      yaxis: 'y',
    };

    const liqTrace: Partial<Plotly.PlotData> = {
      x: prices,
      y: liqs,
      type: 'bar',
      name: 'Est. Liquidation Vol',
      marker: { color: 'rgba(108, 117, 125, 0.2)', line: { width: 0 } },
      yaxis: 'y2',
    };

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: chartColors.bg,
      plot_bgcolor: chartColors.bg,
      font: { color: chartColors.text, family: 'Inter', size: 10 },
      showlegend: false,
      margin: { l: 50, r: 50, t: 10, b: 40 },
      xaxis: {
        gridcolor: chartColors.grid,
        tickfont: { size: 9, color: chartColors.muted },
        title: { text: 'Price', font: { size: 10 } }
      },
      yaxis: {
        gridcolor: chartColors.grid,
        tickfont: { size: 9, color: '#ff3e3e' },
        title: { text: 'Risk Intensity', font: { size: 9, color: '#ff3e3e' } }
      },
      yaxis2: {
        overlaying: 'y',
        side: 'right',
        showgrid: false,
        tickfont: { size: 8, color: chartColors.muted },
        title: { text: 'Liq Volume', font: { size: 8 } }
      },
      shapes: [{
        type: 'line', xref: 'x', x0: spotPrice, x1: spotPrice, yref: 'paper', y0: 0, y1: 1,
        line: { color: '#00b4d8', width: 1.5, dash: 'dash' }
      }]
    };

    Plotly.react(chartRef.current, [liqTrace, riskTrace], layout, { responsive: true, displayModeBar: false });
  }, [data, spotPrice, theme]);

  return <div ref={chartRef} className="w-full h-full min-h-[300px]" />;
};

export default React.memo(CascadeRiskChart);
