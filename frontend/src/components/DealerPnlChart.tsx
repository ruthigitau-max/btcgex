import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { DealerPnl } from '../types/market';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface DealerPnlProps {
  data?: DealerPnl;
  theme?: string;
}

const DealerPnlChart: React.FC<DealerPnlProps> = ({ data, theme = 'dark' }) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.pnl_per_bar?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const chartColors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      grid: isLight ? '#e1e4e8' : '#1a1a1a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
    };

    const times = data.pnl_per_bar.map(d => d.time);
    const bars = data.pnl_per_bar.map(d => d.pnl);
    const cumulative = data.pnl_per_bar.map(d => d.cumulative);

    const barTrace: Partial<Plotly.PlotData> = {
      x: times,
      y: bars,
      type: 'bar',
      name: 'Per-Bar P&L',
      marker: {
        color: bars.map(v => v >= 0 ? 'rgba(0, 255, 173, 0.3)' : 'rgba(255, 62, 62, 0.3)'),
        line: { width: 0 }
      },
      yaxis: 'y2',
    };

    const lineTrace: Partial<Plotly.PlotData> = {
      x: times,
      y: cumulative,
      type: 'scatter',
      mode: 'lines',
      name: 'Cumulative P&L',
      line: { color: '#ffd60a', width: 2 },
    };

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: 'transparent',
      plot_bgcolor: 'transparent',
      font: { color: chartColors.text, family: 'Inter', size: 10 },
      showlegend: false,
      margin: { l: 50, r: 50, t: 10, b: 30 },
      xaxis: {
        gridcolor: chartColors.grid,
        tickfont: { size: 8, color: chartColors.muted },
        type: 'date'
      },
      yaxis: {
        gridcolor: chartColors.grid,
        tickformat: '$,.0f',
        tickfont: { size: 9, color: '#ffd60a' }
      },
      yaxis2: {
        overlaying: 'y',
        side: 'right',
        showgrid: false,
        tickformat: '$,.0f',
        tickfont: { size: 8, color: chartColors.muted }
      }
    };

    Plotly.react(chartRef.current, [barTrace, lineTrace], layout, { responsive: true, displayModeBar: false });
  }, [data, theme]);

  const ImpactIcon = () => {
    if (data?.regime_impact === 'DEALERS_PROFITING') return <TrendingUp className="text-signal-green" size={16} />;
    if (data?.regime_impact === 'DEALERS_BLEEDING') return <TrendingDown className="text-signal-red" size={16} />;
    return <Minus className="text-gray-500" size={16} />;
  };

  return (
    <div className="terminal-card">
      <div className="flex items-center justify-between mb-4">
        <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">Dealer Gamma P&L (24h)</div>
        <div className="flex items-center gap-2 px-2 py-1 bg-elevated rounded border border-border">
          <ImpactIcon />
          <span className={`text-[10px] font-bold ${
            data?.regime_impact === 'DEALERS_PROFITING' ? 'text-signal-green' : 
            data?.regime_impact === 'DEALERS_BLEEDING' ? 'text-signal-red' : 'text-gray-500'
          }`}>
            {data?.regime_impact?.replace('_', ' ')}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div>
          <div className="text-[9px] text-gray-500 uppercase">Est. 24h P&L</div>
          <div className={`text-xl font-mono font-bold ${
            (data?.estimated_pnl_24h || 0) >= 0 ? 'text-signal-green' : 'text-signal-red'
          }`}>
            {(data?.estimated_pnl_24h || 0) >= 0 ? '+' : ''}
            ${data?.estimated_pnl_24h?.toLocaleString()}
          </div>
        </div>
        <div>
          <div className="text-[9px] text-gray-500 uppercase">Avg Gamma at Spot</div>
          <div className="text-xl font-mono font-bold text-signal-blue">
            {data?.avg_gamma_at_spot?.toFixed(4)}
          </div>
        </div>
      </div>

      <div ref={chartRef} className="w-full h-[180px]" />
    </div>
  );
};

export default React.memo(DealerPnlChart);
