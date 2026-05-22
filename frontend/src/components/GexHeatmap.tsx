import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { GexHeatmap as GexHeatmapType } from '../types/market';

interface GexHeatmapProps {
  data: GexHeatmapType;
  theme?: string;
}

const GexHeatmap: React.FC<GexHeatmapProps> = ({ data, theme = 'dark' }) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.values?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const colors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
    };

    const trace: Partial<Plotly.PlotData> = {
      z: data.values,
      x: data.strikes,
      y: data.expiries,
      type: 'heatmap',
      colorscale: [
        [0, '#ff3e3e'],    // Max Put GEX
        [0.45, '#333333'], // Near Zero
        [0.55, '#333333'], // Near Zero
        [1, '#00ffad']     // Max Call GEX
      ],
      showscale: true,
      colorbar: {
        thickness: 10,
        len: 0.8,
        tickfont: { size: 9, color: colors.muted },
        title: { text: 'GEX', font: { size: 9 } }
      },
      hovertemplate: 'Expiry: %{y}<br>Strike: $%{x}<br>GEX: %{z:,.0f}<extra></extra>'
    };

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: colors.bg,
      plot_bgcolor: colors.bg,
      font: { color: colors.text, family: 'Inter', size: 10 },
      margin: { l: 80, r: 20, t: 10, b: 40 },
      xaxis: {
        title: { text: 'Strike Price', font: { size: 10 } },
        gridcolor: isLight ? '#e1e4e8' : '#1a1a1a',
        tickfont: { size: 9 },
      },
      yaxis: {
        title: { text: 'Expiry', font: { size: 10 } },
        gridcolor: isLight ? '#e1e4e8' : '#1a1a1a',
        tickfont: { size: 9 },
        autorange: 'reversed'
      }
    };

    Plotly.react(chartRef.current, [trace], layout, { responsive: true, displayModeBar: false });
  }, [data, theme]);

  return (
    <div className="terminal-card flex-1 flex flex-col min-h-[350px]">
      <div className="terminal-header">GEX Concentration Heatmap (Strike vs Expiry)</div>
      <div ref={chartRef} className="flex-1" />
    </div>
  );
};

export default React.memo(GexHeatmap);
