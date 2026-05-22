import React from 'react';
import { DashboardData } from '../types/market';
import { Cpu, TrendingUp, TrendingDown } from 'lucide-react';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const MacroView: React.FC<ViewProps> = ({ data }) => (
  <div className="flex flex-col gap-2 h-full overflow-y-auto">
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-2">
      <div className="terminal-card">
        <div className="terminal-header mb-3">Market Regime Analysis</div>
        <div className="p-2">
          <div className="text-signal-blue font-bold mb-3 uppercase text-lg flex items-center gap-2">
            <Cpu className="w-5 h-5" /> {data.regime?.regime}
          </div>
          <p className="text-gray-400 text-sm leading-relaxed">{data.regime?.description}</p>
          <div className="mt-4 grid grid-cols-2 gap-2">
            <div className="glass-panel p-4">
              <div className="text-[9px] text-gray-500 uppercase font-bold mb-1">Daily Bias</div>
              <div className={`text-lg font-bold uppercase ${
                data.bias?.daily === 'bullish' ? 'text-signal-green' :
                data.bias?.daily === 'bearish' ? 'text-signal-red' : 'text-signal-gold'
              }`}>{data.bias?.daily || '—'}</div>
            </div>
            <div className="glass-panel p-4">
              <div className="text-[9px] text-gray-500 uppercase font-bold mb-1">Weekly Bias</div>
              <div className={`text-lg font-bold uppercase ${
                data.bias?.weekly === 'bullish' ? 'text-signal-green' :
                data.bias?.weekly === 'bearish' ? 'text-signal-red' : 'text-signal-gold'
              }`}>{data.bias?.weekly || '—'}</div>
            </div>
          </div>
        </div>
      </div>
      
      <div className="terminal-card">
        <div className="terminal-header mb-3">Dealer Positioning & Flow</div>
        <div className="p-2">
          <div className={`text-lg font-bold mb-3 uppercase flex items-center gap-2 ${
            data.dealer_flow?.zone === 'Long Gamma' ? 'text-signal-green' : 'text-signal-red'
          }`}>
            {data.dealer_flow?.zone === 'Long Gamma' ?
              <TrendingDown className="w-5 h-5" /> : <TrendingUp className="w-5 h-5" />}
            {data.dealer_flow?.zone}
          </div>
          <p className="text-gray-400 text-sm leading-relaxed">
            {data.dealer_flow?.zone === 'Long Gamma'
              ? 'Dealers are long gamma — they sell rallies and buy dips. Price is typically range-bound, and volatility is suppressed. Mean-reversion strategies are statistically favored.'
              : 'Dealers are short gamma — they buy rallies and sell dips. This amplifies volatility and can lead to explosive breakouts. Trend-following and momentum strategies are favored.'}
          </p>
          <div className="mt-4 glass-panel p-4">
            <div className="text-[9px] text-gray-500 uppercase font-bold mb-1">Current Funding Rate</div>
            <div className="text-2xl font-mono font-bold text-white">
              {data.funding ? `${(data.funding.current * 100).toFixed(4)}%` : '—'}
            </div>
            <div className="text-[10px] text-gray-500 mt-1 font-mono">
              24h Average: {data.funding ? `${(data.funding.avg_24h * 100).toFixed(4)}%` : '—'}
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
);

export default React.memo(MacroView);
