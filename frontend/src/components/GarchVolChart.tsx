import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { GarchVol } from '../types/market';

interface GarchVolChartProps {
  data?: GarchVol;
  theme?: string;
}

const GarchVolChart: React.FC<GarchVolChartProps> = ({ data, theme = 'dark' }) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.forecast_series?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const chartColors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      grid: isLight ? '#e1e4e8' : '#1a1a1a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
    };

    const hours = data.forecast_series.map(s => s.hour);
    const vols = data.forecast_series.map(s => s.vol);

    const trace: Partial<Plotly.PlotData> = {
      x: hours,
      y: vols,
      type: 'scatter',
      mode: 'lines+markers',
      name: 'GARCH Forecast',
      line: { color: '#a855f7', width: 2, shape: 'spline' },
      marker: { color: '#a855f7', size: 6 },
      fill: 'tozeroy',
      fillcolor: 'rgba(168, 85, 247, 0.1)',
      hovertemplate: 'Hour +%{x}h<br>Forecast Vol: %{y:.1f}%<extra></extra>',
    };

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: 'transparent',
      plot_bgcolor: 'transparent',
      font: { color: chartColors.text, family: 'Inter', size: 10 },
      showlegend: false,
      autosize: true,
      margin: { l: 40, r: 10, t: 10, b: 30 },
      xaxis: {
        gridcolor: chartColors.grid,
        zeroline: false,
        tickfont: { size: 9, color: chartColors.muted },
      },
      yaxis: {
        gridcolor: chartColors.grid,
        zeroline: false,
        tickfont: { size: 9, color: chartColors.text },
      },
      annotations: [
        {
          x: 0, xref: 'paper', xanchor: 'left',
          y: 1.1, yref: 'paper', yanchor: 'top',
          text: `Trend: <span style="color: ${data.vol_trend === 'EXPANDING' ? '#ff3e3e' : '#00ffad'}">${data.vol_trend}</span>`,
          showarrow: false,
          font: { size: 10, weight: 'bold' }
        }
      ]
    };

    Plotly.react(chartRef.current, [trace], layout, { responsive: true, displayModeBar: false });
  }, [data, theme]);

  return (
    <div className="terminal-card">
      <div className="flex items-center justify-between mb-3">
        <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">GARCH-LSTM Volatility Forecast</div>
        <div className="text-[9px] text-gray-600">λ=0.97 EWMA-GARCH Proxy</div>
      </div>
      
      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <div className="text-[9px] text-gray-500 uppercase">Current RV</div>
          <div className="text-xl font-mono font-bold text-signal-purple">{data?.current_rv?.toFixed(1)}%</div>
        </div>
        <div>
          <div className="text-[9px] text-gray-500 uppercase">24h Forecast</div>
          <div className="text-xl font-mono font-bold text-white">{data?.forecast_vol?.toFixed(1)}%</div>
        </div>
      </div>

      <div ref={chartRef} className="w-full h-[180px]" />
      
      <div className="mt-2 flex justify-between text-[8px] text-gray-600 font-mono">
        <span>Persistence: {data?.persistence}</span>
        <span>Half-life: {data?.half_life}h</span>
      </div>
    </div>
  );
};

export default React.memo(GarchVolChart);
