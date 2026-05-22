import React, { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import { GexPoint } from '../types/market';

interface GexChartProps {
  data: GexPoint[];
  spotPrice: number;
  callWall?: number;
  putWall?: number;
  zeroGamma?: number;
  title?: string;
  orientation?: 'h' | 'v';
  theme?: string;
}

const GexChart: React.FC<GexChartProps> = ({
  data, spotPrice, callWall, putWall, zeroGamma, title, orientation = 'h', theme = 'dark'
}) => {
  const chartRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!data?.length || !chartRef.current) return;

    const isLight = theme === 'light';
    const chartColors = {
      bg: isLight ? '#ffffff' : '#0a0a0a',
      grid: isLight ? '#e1e4e8' : '#1a1a1a',
      text: isLight ? '#1a1a1b' : '#e8eaed',
      muted: isLight ? '#586069' : '#6c757d',
      border: isLight ? '#d1d5da' : '#333333',
    };

    const strikes = data.map(d => d.strike);
    const values = data.map(d => d.value);
    const colors = values.map(v => v >= 0 ? '#00ffad' : '#ff3e3e');

    const trace: Partial<Plotly.PlotData> = {
      x: orientation === 'v' ? strikes : values,
      y: orientation === 'v' ? values : strikes,
      type: 'bar',
      orientation: orientation,
      marker: { color: colors, line: { width: 0 } },
      hovertemplate: 'Strike: $%{y}<br>GEX: %{x:,.2f}<extra></extra>',
    } as any;

    const shapes: Partial<Plotly.Shape>[] = [];
    const annotations: Partial<Plotly.Annotations>[] = [];

    const addLevel = (price: number | undefined, label: string, color: string) => {
      if (!price) return;
      shapes.push({
        type: 'line',
        xref: orientation === 'v' ? 'x' : 'paper',
        x0: orientation === 'v' ? price : 0,
        x1: orientation === 'v' ? price : 1,
        yref: orientation === 'v' ? 'paper' : 'y',
        y0: orientation === 'v' ? 0 : price,
        y1: orientation === 'v' ? 1 : price,
        line: { color, width: 1.5, dash: 'dash' },
        opacity: 0.8
      });
      annotations.push({
        x: orientation === 'v' ? price : 1,
        xref: orientation === 'v' ? 'x' : 'paper',
        y: orientation === 'v' ? 1 : price,
        yref: orientation === 'v' ? 'paper' : 'y',
        text: label,
        showarrow: false,
        font: { color: '#fff', size: 9 },
        bgcolor: color,
        borderpad: 2
      });
    };

    addLevel(spotPrice, 'SPOT', '#00b4d8');
    addLevel(callWall, 'CALL WALL', '#ff3e3e');
    addLevel(putWall, 'PUT WALL', '#00ffad');
    addLevel(zeroGamma, 'FLIP', '#ffd60a');

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: chartColors.bg,
      plot_bgcolor: chartColors.bg,
      font: { color: chartColors.text, family: 'Inter, sans-serif', size: 11 },
      showlegend: false,
      title: title ? { text: title, font: { size: 12 } } : undefined,
      margin: { l: 60, r: 20, t: title ? 40 : 10, b: 40 },
      xaxis: {
        gridcolor: chartColors.grid,
        zerolinecolor: chartColors.border,
        tickfont: { size: 10, color: chartColors.muted },
        title: orientation === 'v' ? { text: 'Strike', font: { size: 10 } } : undefined,
      },
      yaxis: {
        gridcolor: chartColors.grid,
        tickformat: 's',
        tickfont: { size: 10, color: chartColors.text },
        title: orientation === 'h' ? { text: 'Strike', font: { size: 10 } } : undefined,
      },
      shapes,
      annotations,
    };

    Plotly.react(chartRef.current, [trace], layout, { responsive: true, displayModeBar: false });
  }, [data, spotPrice, callWall, putWall, zeroGamma, title, orientation, theme]);

  return <div ref={chartRef} className="w-full h-full min-h-[300px]" />;
};

export default React.memo(GexChart);
