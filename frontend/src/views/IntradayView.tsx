import React from 'react';
import { DashboardData } from '../types/market';
import GexChart from '../components/GexChart';
import GaugeMeter from '../components/GaugeMeter';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const IntradayView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="flex flex-col gap-2 h-full overflow-y-auto">
    <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
      <GaugeMeter
        value={data.squeeze?.velocity || 0}
        label={data.squeeze?.label || 'NORMAL'}
        color={data.squeeze?.velocity > 0.5 ? 'var(--signal-red)' : 'var(--signal-green)'}
        title="Gamma Squeeze Speed"
        subtitle="Accelerative hedging pressure"
      />
      
      <div className="terminal-card flex flex-col justify-center">
        <div className="text-[9px] font-bold text-gray-500 uppercase tracking-wider mb-2">
          Realized vs Implied Vol
        </div>
        <div className="text-3xl font-mono font-bold" style={{
          color: (data.rv_iv?.ratio || 0) > 1 ? 'var(--signal-red)' : 'var(--signal-green)'
        }}>
          {(data.rv_iv?.ratio || 0).toFixed(2)}x
        </div>
        <div className="text-[10px] text-gray-500 mt-1 uppercase">
          {(data.rv_iv?.ratio || 0) > 1 ? 'RV > IV (Expensive)' : 'IV > RV (Cheap)'}
        </div>
      </div>
      
      <div className="terminal-card flex flex-col justify-center">
        <div className="text-[9px] font-bold text-gray-500 uppercase tracking-wider mb-2">
          Put/Call Ratio (PCR)
        </div>
        <div className="text-3xl font-mono font-bold" style={{
          color: (data.pcr?.put_call_ratio || 0) > 1.2 ? 'var(--signal-red)' :
                 (data.pcr?.put_call_ratio || 0) < 0.8 ? 'var(--signal-green)' : 'var(--signal-gold)'
        }}>
          {(data.pcr?.put_call_ratio || 0).toFixed(2)}
        </div>
        <div className="text-[10px] text-gray-500 mt-1 uppercase font-mono">
          Ratio: {data.pcr?.put_vol?.toFixed(0)} P / {data.pcr?.call_vol?.toFixed(0)} C
        </div>
      </div>
    </div>
    
    <div className="terminal-card p-0 overflow-hidden flex-1 min-h-[400px]">
      <div className="terminal-header">0DTE / 1DTE GEX — Ultra Near-Term Gamma</div>
      <GexChart data={data.gex_0dte} spotPrice={data.spot_price} theme={theme} />
    </div>
  </div>
);

export default React.memo(IntradayView);
