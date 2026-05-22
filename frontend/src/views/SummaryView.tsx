import React from 'react';
import { DashboardData } from '../types/market';
import PriceChart from '../components/PriceChart';
import MetricCard from '../components/MetricCard';
import GaugeMeter from '../components/GaugeMeter';
import { Cpu } from 'lucide-react';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const SummaryView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="flex flex-col gap-2 h-full overflow-y-auto">
    <section className="flex-[3] terminal-card p-0 overflow-hidden min-h-[400px]">
      <div className="terminal-header flex justify-between">
        <span>BTC/USD — Price Action & GEX Levels</span>
        <span className="text-signal-orange text-[9px] animate-pulse">Live Feed</span>
      </div>
      <PriceChart
        klines={data.klines_5m}
        spotPrice={data.spot_price}
        callWall={data.key_levels.call_wall}
        putWall={data.key_levels.put_wall}
        zeroGamma={data.key_levels.zero_gamma}
        stabilityMap={data.stability_map}
        liqBubbles={data.liq_bubbles}
        vwapData={data.vwap}
        volProfile={data.vol_profile}
        cvdData={data.cvd}
        theme={theme}
      />
    </section>
    
    <aside className="flex-1 flex flex-col md:flex-row gap-2 min-h-[150px]">
      <div className="terminal-card flex-1 flex flex-col">
        <div className="terminal-header">Market Regime</div>
        <div className="p-4 flex-1">
          <div className="text-signal-blue font-bold mb-2 uppercase text-sm flex items-center gap-2">
            <Cpu className="w-4 h-4" /> {data.regime?.regime}
          </div>
          <p className="text-gray-400 text-[11px] leading-relaxed">{data.regime?.description}</p>
        </div>
      </div>
      
      <div className="terminal-card flex-1 flex flex-col">
        <div className="terminal-header">V-PIN Toxicity</div>
        <div className="p-3 flex-1 flex flex-col justify-center">
          <GaugeMeter
            value={data.vpin?.vpin || 0}
            label={data.vpin?.label || 'NEUTRAL'}
            color={data.vpin?.color || 'var(--text-muted)'}
            title=""
          />
        </div>
      </div>
      
      <div className="terminal-card flex-1 flex flex-col">
        <div className="terminal-header">Squeeze Velocity</div>
        <div className="p-4 flex-1 flex flex-col justify-center">
          <div className="text-2xl font-mono font-bold text-signal-gold">
            {typeof data.squeeze?.velocity === 'number' ? data.squeeze.velocity.toFixed(2) : '0.00'}
          </div>
          <div className="text-[10px] text-gray-500 mt-1 uppercase">
            {data.squeeze?.label || 'Normal range'}
          </div>
        </div>
      </div>
    </aside>
  </div>
);

export default React.memo(SummaryView);
