import React from 'react';
import { OptionsFlowTrade } from '../types/market';
import { Zap, Shield, Repeat } from 'lucide-react';

interface OptionsFlowScannerProps {
  trades: OptionsFlowTrade[];
}

const OptionsFlowScanner: React.FC<OptionsFlowScannerProps> = ({ trades }) => {
  return (
    <div className="terminal-card flex-1 flex flex-col min-h-[400px]">
      <div className="terminal-header flex justify-between">
        <span className="flex items-center gap-2">
          <Zap size={14} className="text-signal-orange" />
          Real-Time Options Flow Scanner
        </span>
        <span className="text-[9px] text-gray-500 font-mono">BTC-DERIBIT</span>
      </div>
      
      <div className="flex-1 overflow-auto">
        <table className="w-full text-[11px] border-collapse">
          <thead className="sticky top-0 bg-bg-card z-10">
            <tr className="text-text-muted text-[9px] uppercase border-b border-border">
              <th className="text-left py-2 px-3">Time</th>
              <th className="text-left py-2">Instrument</th>
              <th className="text-center py-2">Side</th>
              <th className="text-right py-2">Size</th>
              <th className="text-right py-2">Notional</th>
              <th className="text-center py-2 px-3">Type</th>
            </tr>
          </thead>
          <tbody>
            {trades.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-20 text-center text-text-muted animate-pulse">
                  Scanning for institutional flow...
                </td>
              </tr>
            ) : (
              trades.map((t, i) => (
                <tr key={i} className="border-b border-border/30 hover:bg-white/[0.02] transition-colors group">
                  <td className="py-2.5 px-3 text-text-muted font-mono">
                    {new Date(t.time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                  </td>
                  <td className="py-2.5">
                    <div className="flex flex-col">
                      <span className="font-bold text-text-primary tracking-tight">{t.instrument_name}</span>
                      <span className={`text-[8px] font-bold ${t.type === 'CALL' ? 'text-signal-green' : 'text-signal-red'}`}>
                        ${t.strike.toLocaleString()} {t.type}
                      </span>
                    </div>
                  </td>
                  <td className="py-2.5 text-center">
                    <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${
                      t.side === 'BUY' ? 'bg-signal-green/10 text-signal-green' : 'bg-signal-red/10 text-signal-red'
                    }`}>
                      {t.side}
                    </span>
                  </td>
                  <td className="py-2.5 text-right font-mono font-bold">{t.amount.toFixed(1)} BTC</td>
                  <td className="py-2.5 text-right font-mono text-text-primary font-bold">
                    ${(t.notional / 1000).toFixed(1)}k
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <div className="flex items-center justify-center gap-1">
                      {t.flow_type === 'BLOCK' ? (
                        <span className="flex items-center gap-1 text-signal-purple bg-signal-purple/10 px-1.5 py-0.5 rounded text-[8px] font-bold">
                          <Shield size={10} /> BLOCK
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-signal-blue bg-signal-blue/10 px-1.5 py-0.5 rounded text-[8px] font-bold">
                          <Repeat size={10} /> SWEEP
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default React.memo(OptionsFlowScanner);
