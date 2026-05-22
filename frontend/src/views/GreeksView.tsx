import React from 'react';
import { DashboardData } from '../types/market';
import GreeksChart from '../components/GreeksChart';

interface ViewProps {
  data: DashboardData;
  theme: string;
}

const GreeksView: React.FC<ViewProps> = ({ data, theme }) => (
  <div className="flex flex-col gap-2 overflow-y-auto h-full">
    <GreeksChart vanna={data.vanna} charm={data.charm} spotPrice={data.spot_price} theme={theme} />
    
    {data.unusual_activity?.length > 0 && (
      <div className="terminal-card">
        <div className="terminal-header mb-2 uppercase text-[10px] tracking-widest text-gray-500">Unusual Options Activity</div>
        <div className="overflow-auto max-h-[350px]">
          <table className="w-full text-[11px]">
            <thead>
              <tr className="text-gray-600 text-[9px] uppercase border-b border-border">
                <th className="text-left py-2 px-2">Strike</th>
                <th className="text-left py-2">Type</th>
                <th className="text-right py-2">Volume</th>
                <th className="text-right py-2">OI</th>
                <th className="text-right py-2 px-2">IV</th>
              </tr>
            </thead>
            <tbody>
              {data.unusual_activity.slice(0, 20).map((a, i) => (
                <tr key={i} className="border-b border-border/30 hover:bg-white/[0.02] transition-colors">
                  <td className="py-2 px-2 font-mono font-bold text-white">${a.strike?.toLocaleString()}</td>
                  <td className={a.type === 'call' ? 'text-signal-green font-bold' : 'text-signal-red font-bold'}>
                    {a.type?.toUpperCase()}
                  </td>
                  <td className="text-right font-mono text-gray-300">{a.volume?.toLocaleString()}</td>
                  <td className="text-right font-mono text-gray-500">{a.open_interest?.toLocaleString()}</td>
                  <td className="text-right px-2 font-mono text-signal-blue">{(a.iv * 100)?.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    )}
  </div>
);

export default React.memo(GreeksView);
