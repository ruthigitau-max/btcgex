import React, { useState, useEffect, useRef, useMemo } from 'react';
import Plotly from 'plotly.js-dist-min';
import { GexPoint, CascadeRisk, UnusualActivity } from '../types/market';
import { Layers, Zap, Activity, Flame } from 'lucide-react';

interface GexProfileWidgetProps {
  gexData: GexPoint[];
  vannaData: GexPoint[];
  charmData: GexPoint[];
  cascadeRiskData: CascadeRisk[];
  unusualActivityData: UnusualActivity[];
  spotPrice: number;
  callWall?: number;
  putWall?: number;
  zeroGamma?: number;
  theme?: string;
}

const GexProfileWidget: React.FC<GexProfileWidgetProps> = ({
  gexData, vannaData, charmData, cascadeRiskData, unusualActivityData,
  spotPrice, callWall, putWall, zeroGamma, theme = 'dark'
}) => {
  const chartRef = useRef<HTMLDivElement>(null);
  
  const [showVanna, setShowVanna] = useState(false);
  const [showCharm, setShowCharm] = useState(false);
  const [showLiq, setShowLiq] = useState(false);
  const [showVol, setShowVol] = useState(false);

  const isLight = theme === 'light';
  const chartColors = {
    bg: isLight ? '#ffffff' : '#0a0a0a',
    grid: isLight ? '#e1e4e8' : '#1a1a1a',
    text: isLight ? '#1a1a1b' : '#e8eaed',
    muted: isLight ? '#586069' : '#6c757d',
    border: isLight ? '#d1d5da' : '#333333',
  };

  useEffect(() => {
    if (!gexData?.length || !chartRef.current) return;

    const strikes = gexData.map(d => d.strike);
    const dataTraces: Partial<Plotly.PlotData>[] = [];

    // 1. Net GEX Bar Chart
    dataTraces.push({
      x: strikes,
      y: gexData.map(d => d.value),
      type: 'bar',
      name: 'Net Gamma',
      marker: {
        color: gexData.map(d => d.value >= 0 ? 'rgba(0, 255, 173, 0.6)' : 'rgba(255, 62, 62, 0.6)'),
        line: { width: 0 }
      },
      yaxis: 'y',
    } as any);

    // 2. Vanna Overlay (Secondary Axis)
    if (showVanna && vannaData?.length) {
      dataTraces.push({
        x: vannaData.map(d => d.strike),
        y: vannaData.map(d => d.value),
        type: 'scatter',
        mode: 'lines',
        name: 'Vanna',
        line: { color: '#a855f7', width: 1.5, dash: 'dot' },
        yaxis: 'y2',
      });
    }

    // 3. Charm Overlay
    if (showCharm && charmData?.length) {
      dataTraces.push({
        x: charmData.map(d => d.strike),
        y: charmData.map(d => d.value),
        type: 'scatter',
        mode: 'lines',
        name: 'Charm',
        line: { color: '#ffd60a', width: 1.5, dash: 'dot' },
        yaxis: 'y2',
      });
    }

    const shapes: Partial<Plotly.Shape>[] = [];
    const annotations: Partial<Plotly.Annotations>[] = [];

    const addLevel = (price: number | undefined, label: string, color: string) => {
      if (!price) return;
      shapes.push({
        type: 'line', xref: 'x', x0: price, x1: price, yref: 'paper', y0: 0, y1: 1,
        line: { color, width: 1.5, dash: 'dash' }, opacity: 0.8
      });
      annotations.push({
        x: price, xref: 'x', y: 1, yref: 'paper', text: label, showarrow: false,
        font: { color: '#fff', size: 9 }, bgcolor: color, borderpad: 2
      });
    };

    addLevel(spotPrice, 'SPOT', '#00b4d8');
    addLevel(callWall, 'CALL WALL', '#ff3e3e');
    addLevel(putWall, 'PUT WALL', '#00ffad');
    addLevel(zeroGamma, 'FLIP', '#ffd60a');

    const layout: Partial<Plotly.Layout> = {
      paper_bgcolor: chartColors.bg,
      plot_bgcolor: chartColors.bg,
      font: { color: chartColors.text, family: 'Inter, sans-serif', size: 10 },
      showlegend: false,
      autosize: true,
      margin: { l: 50, r: 50, t: 40, b: 40 },
      xaxis: {
        gridcolor: chartColors.grid,
        zerolinecolor: chartColors.border,
        tickfont: { size: 10, color: chartColors.muted },
        title: { text: 'Strike Price', font: { color: chartColors.muted, size: 10 } }
      },
      yaxis: {
        gridcolor: chartColors.grid,
        tickformat: 's',
        tickfont: { size: 10, color: chartColors.text },
        title: { text: 'Net Gamma', font: { size: 10 } }
      },
      yaxis2: {
        overlaying: 'y',
        side: 'right',
        showgrid: false,
        zeroline: false,
        tickfont: { size: 9, color: '#a855f7' },
        title: { text: 'Greeks Exposure', font: { size: 9, color: '#a855f7' } }
      },
      shapes,
      annotations,
    };

    Plotly.react(chartRef.current, dataTraces, layout, { responsive: true, displayModeBar: false });
  }, [gexData, vannaData, charmData, showVanna, showCharm, spotPrice, callWall, putWall, zeroGamma, theme]);

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between p-3 border-b border-border bg-card">
        <div className="flex items-center gap-2">
          <Layers className="text-signal-orange" size={16} />
          <span className="text-[11px] font-bold uppercase tracking-wider">Advanced Gamma Profile</span>
        </div>
        <div className="flex gap-2">
          <button 
            onClick={() => setShowVanna(!showVanna)}
            className={`px-2 py-1 rounded text-[9px] font-bold border transition-all ${
              showVanna ? 'bg-signal-purple border-signal-purple text-white' : 'border-border text-gray-500'
            }`}
          >
            VANNA
          </button>
          <button 
            onClick={() => setShowCharm(!showCharm)}
            className={`px-2 py-1 rounded text-[9px] font-bold border transition-all ${
              showCharm ? 'bg-signal-gold border-signal-gold text-black' : 'border-border text-gray-500'
            }`}
          >
            CHARM
          </button>
        </div>
      </div>
      <div ref={chartRef} className="flex-1 min-h-[400px]" />
    </div>
  );
};

export default React.memo(GexProfileWidget);
