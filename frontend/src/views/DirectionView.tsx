import React from 'react';
import { DashboardData } from '../types/market';
import GexChart from '../components/GexChart';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const DirectionView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="flex flex-col gap-2 h-full overflow-y-auto">
    <div className="terminal-card">
      <div className="terminal-header mb-3 uppercase text-[10px] tracking-widest text-gray-500">Directional Confluence Score</div>
      <div className="p-4">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="glass-panel p-5 text-center">
            <div className="text-[9px] text-gray-600 uppercase font-bold mb-3">Gamma Regime</div>
            <div className={`text-xl font-bold tracking-tighter ${
              data.regime?.regime?.includes('Positive') ? 'text-signal-green' : 'text-signal-red'
            }`}>
              {data.regime?.regime?.includes('Positive') ? 'STABILIZED' : 'ACCELERATIVE'}
            </div>
            <div className="text-[8px] text-gray-500 mt-1 uppercase font-mono">{data.regime?.regime}</div>
          </div>
          
          <div className="glass-panel p-5 text-center">
            <div className="text-[9px] text-gray-600 uppercase font-bold mb-3">Flow Toxicity</div>
            <div className="text-xl font-bold tracking-tighter" style={{ color: data.vpin?.color || 'var(--text-muted)' }}>
              {data.vpin?.label || 'NEUTRAL'}
            </div>
            <div className="text-[8px] text-gray-500 mt-1 uppercase font-mono">V-PIN: {data.vpin?.vpin?.toFixed(2)}</div>
          </div>
          
          <div className="glass-panel p-5 text-center">
            <div className="text-[9px] text-gray-600 uppercase font-bold mb-3">Funding Trend</div>
            <div className={`text-xl font-bold tracking-tighter ${
              data.funding?.trend === 'bullish_crowd' ? 'text-signal-red' :
              data.funding?.trend === 'bearish_crowd' ? 'text-signal-green' : 'text-signal-gold'
            }`}>
              {data.funding?.trend?.replace('_', ' ').toUpperCase() || '—'}
            </div>
            <div className="text-[8px] text-gray-500 mt-1 uppercase font-mono">Ratio Analysis</div>
          </div>
          
          <div className="glass-panel p-5 text-center">
            <div className="text-[9px] text-gray-600 uppercase font-bold mb-3">Net Signal</div>
            <div className={`text-xl font-bold tracking-tighter ${
              data.bias?.daily === 'bullish' ? 'text-signal-green' :
              data.bias?.daily === 'bearish' ? 'text-signal-red' : 'text-signal-gold'
            }`}>
              {data.bias?.daily?.toUpperCase() || '—'}
            </div>
            <div className="text-[8px] text-gray-500 mt-1 uppercase font-mono">Bias Confluence</div>
          </div>
        </div>
      </div>
    </div>
    
    <div className="terminal-card p-0 overflow-hidden flex-1 min-h-[400px]">
      <div className="terminal-header">Full GEX Profile with Key Magnet Levels</div>
      <GexChart
        data={data.gex_profile}
        spotPrice={data.spot_price}
        callWall={data.key_levels.call_wall}
        putWall={data.key_levels.put_wall}
        zeroGamma={data.key_levels.zero_gamma}
        theme={theme}
      />
    </div>
  </div>
);

export default React.memo(DirectionView);
