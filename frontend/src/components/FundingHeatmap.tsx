import React from 'react';
import { FundingHeatmapEntry } from '../types/market';

interface FundingHeatmapProps {
  data?: FundingHeatmapEntry[];
}

const FundingHeatmap: React.FC<FundingHeatmapProps> = ({ data }) => {
  if (!data || data.length === 0) return null;

  // Group by date
  const days: Record<string, FundingHeatmapEntry[]> = {};
  data.forEach(entry => {
    if (!days[entry.date]) days[entry.date] = [];
    days[entry.date].push(entry);
  });

  const sortedDates = Object.keys(days).sort().reverse().slice(0, 7); // Last 7 days

  const getColor = (intensity: number) => {
    if (intensity > 0) {
      // Green scale
      const opacity = Math.min(0.1 + intensity * 0.8, 0.9);
      return `rgba(0, 255, 173, ${opacity})`;
    } else if (intensity < 0) {
      // Red scale
      const opacity = Math.min(0.1 + Math.abs(intensity) * 0.8, 0.9);
      return `rgba(255, 62, 62, ${opacity})`;
    }
    return '#111';
  };

  return (
    <div className="terminal-card">
      <div className="flex items-center justify-between mb-4">
        <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">Funding Rate Heatmap (7D)</div>
        <div className="flex gap-2 text-[8px] text-gray-600 font-mono">
          <span className="flex items-center gap-1"><div className="w-2 h-2 rounded-sm bg-signal-green" /> Longs Pay</span>
          <span className="flex items-center gap-1"><div className="w-2 h-2 rounded-sm bg-signal-red" /> Shorts Pay</span>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-1 mb-1">
        <div className="text-[8px] text-gray-600 uppercase font-mono">Date</div>
        <div className="text-[8px] text-gray-600 uppercase font-mono text-center">00:00</div>
        <div className="text-[8px] text-gray-600 uppercase font-mono text-center">08:00</div>
        <div className="text-[8px] text-gray-600 uppercase font-mono text-center">16:00</div>
      </div>

      <div className="flex flex-col gap-1">
        {sortedDates.map(date => {
          const entries = days[date];
          const row = [0, 1, 2].map(p => entries.find(e => e.period === p));

          return (
            <div key={date} className="grid grid-cols-4 gap-1">
              <div className="text-[9px] font-mono text-gray-400 py-1">{date.slice(5)}</div>
              {row.map((entry, i) => (
                <div
                  key={i}
                  className="rounded-sm flex items-center justify-center text-[9px] font-mono font-bold transition-all duration-300 hover:scale-105 cursor-help"
                  style={{
                    backgroundColor: entry ? getColor(entry.intensity) : '#0a0a0a',
                    color: entry ? (Math.abs(entry.intensity) > 0.4 ? '#000' : '#fff') : 'transparent',
                    height: '24px',
                    border: entry ? 'none' : '1px solid #1a1a1a'
                  }}
                  title={entry ? `${entry.rate_pct.toFixed(4)}%` : 'No Data'}
                >
                  {entry ? `${entry.rate_pct.toFixed(3)}` : ''}
                </div>
              ))}
            </div>
          );
        })}
      </div>

      <div className="mt-4 pt-3 border-t border-border flex justify-between items-center">
        <div className="text-[9px] text-gray-500">
          <span className="font-bold text-gray-400">Crowding Signal:</span> {
            Math.abs(data[data.length-1].intensity) > 0.6 ? 'EXTREME' : 'NORMAL'
          }
        </div>
        <div className="text-[9px] text-signal-gold font-mono">
          Avg: {(data.reduce((a, b) => a + b.rate_pct, 0) / data.length).toFixed(4)}%
        </div>
      </div>
    </div>
  );
};

export default React.memo(FundingHeatmap);
