import React from 'react';
import { DashboardData } from '../types/market';
import CascadeRiskChart from '../components/CascadeRiskChart';
import GaugeMeter from '../components/GaugeMeter';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const MicroView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="flex flex-col gap-2 h-full overflow-y-auto">
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-2">
      <div className="flex flex-col gap-2">
        <GaugeMeter
          value={data.vpin?.vpin || 0}
          label={data.vpin?.label || 'NEUTRAL'}
          color={data.vpin?.color || 'var(--text-muted)'}
          title="Flow Toxicity (V-PIN)"
          subtitle="Volume-Synchronized Probability of Informed Trading"
        />
        <div className="glass-panel p-4 flex-1">
          <h4 className="text-xs font-bold text-white mb-2 uppercase tracking-widest">Microstructure Analysis</h4>
          <p className="text-[11px] text-gray-400 leading-relaxed">
            <strong className="text-signal-orange">V-PIN Insight:</strong> {data.vpin?.status || 'Neutral flow'}.
            High toxicity indicates informed players are aggressively consuming liquidity,
            often preceding a sharp volatility expansion or reversal.
          </p>
          <div className="mt-4 p-2 bg-black/30 border border-border/50 rounded">
            <div className="text-[9px] text-gray-500 uppercase font-bold mb-1">Buy/Sell Imbalance</div>
            <div className="h-1.5 w-full bg-gray-900 rounded-full overflow-hidden flex">
              <div className="h-full bg-signal-green" style={{ width: '55%' }} />
              <div className="h-full bg-signal-red" style={{ width: '45%' }} />
            </div>
          </div>
        </div>
      </div>
      
      <div className="terminal-card p-0 overflow-hidden min-h-[350px]">
        <div className="terminal-header">Liquidation Cascade Risk Forecast</div>
        <CascadeRiskChart data={data.cascade_risk} spotPrice={data.spot_price} theme={theme} />
      </div>
    </div>
  </div>
);

export default React.memo(MicroView);
