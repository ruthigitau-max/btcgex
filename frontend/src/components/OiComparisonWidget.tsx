import React from 'react';
import { OiComparison } from '../types/market';
import { Info } from 'lucide-react';

interface OiProps {
  data?: OiComparison;
}

const OiComparisonWidget: React.FC<OiProps> = ({ data }) => {
  if (!data) return null;

  const getDivergenceColor = (div: string) => {
    if (div === 'OPTIONS_LEADING') return 'var(--signal-purple)';
    if (div === 'FUTURES_LEADING') return 'var(--signal-orange)';
    return 'var(--signal-blue)';
  };

  const deribitPct = (data.deribit_total_oi / (data.deribit_total_oi + data.binance_futures_oi)) * 100;
  const binancePct = 100 - deribitPct;

  return (
    <div className="terminal-card">
      <div className="flex items-center justify-between mb-4">
        <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">Cross-Exchange OI Divergence</div>
        <div className="badge" style={{ 
          backgroundColor: `${getDivergenceColor(data.divergence)}15`,
          color: getDivergenceColor(data.divergence),
          border: `1px solid ${getDivergenceColor(data.divergence)}30`
        }}>
          {data.divergence}
        </div>
      </div>

      <div className="flex flex-col gap-4">
        {/* Progress Bar Visualization */}
        <div className="space-y-1">
          <div className="flex justify-between text-[9px] font-mono text-gray-500 uppercase">
            <span>Deribit Options</span>
            <span>Binance Futures</span>
          </div>
          <div className="h-2 w-full bg-gray-900 rounded-full flex overflow-hidden">
            <div className="h-full bg-signal-purple transition-all duration-500" style={{ width: `${deribitPct}%` }} />
            <div className="h-full bg-signal-orange transition-all duration-500" style={{ width: `${binancePct}%` }} />
          </div>
          <div className="flex justify-between text-[11px] font-mono font-bold">
            <span className="text-signal-purple">{data.deribit_total_oi.toLocaleString()} BTC</span>
            <span className="text-signal-orange">{data.binance_futures_oi.toLocaleString()} BTC</span>
          </div>
        </div>

        {/* Metrics Grid */}
        <div className="grid grid-cols-2 gap-3 pt-2 border-t border-border">
          <div>
            <div className="text-[9px] text-gray-500 uppercase">OI Ratio (Opt/Fut)</div>
            <div className="text-lg font-mono font-bold">{data.oi_ratio.toFixed(3)}</div>
          </div>
          <div>
            <div className="text-[9px] text-gray-500 uppercase">Options Notional</div>
            <div className="text-lg font-mono font-bold text-gray-300">
              ${(data.deribit_notional_usd / 1e9).toFixed(2)}B
            </div>
          </div>
        </div>

        {/* Interpretation */}
        <div className="bg-elevated p-3 rounded-md border border-border flex gap-3">
          <Info size={14} className="shrink-0 text-signal-blue mt-0.5" />
          <p className="text-[10px] leading-relaxed text-gray-400">
            {data.interpretation}
          </p>
        </div>
      </div>
    </div>
  );
};

export default React.memo(OiComparisonWidget);
