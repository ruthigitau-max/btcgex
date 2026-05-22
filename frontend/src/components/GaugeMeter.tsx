import React from 'react';

interface GaugeProps {
  value: number;        // 0-1 range
  label: string;
  color: string;
  title: string;
  subtitle?: string;
}

const GaugeMeter: React.FC<GaugeProps> = ({ value, label, color, title, subtitle }) => {
  const pct = Math.min(Math.max(value * 100, 0), 100);

  return (
    <div className="terminal-card">
      <div className="flex items-center justify-between mb-3">
        <div>
          <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">{title}</div>
          {subtitle && <div className="text-[9px] text-gray-600 mt-0.5">{subtitle}</div>}
        </div>
        <span className="badge" style={{
          background: `${color}18`,
          color: color,
          border: `1px solid ${color}40`,
        }}>
          {label}
        </span>
      </div>

      {/* Value Display */}
      <div className="text-3xl font-mono font-bold mb-3" style={{ color }}>
        {value.toFixed(3)}
      </div>

      {/* Track */}
      <div className="gauge-track">
        <div className="gauge-needle" style={{ left: `${pct}%` }} />
      </div>

      {/* Scale Labels */}
      <div className="flex justify-between mt-1.5 text-[8px] text-gray-600 font-mono">
        <span>0.0 STABLE</span>
        <span>0.5 HIGH</span>
        <span>1.0 EXTREME</span>
      </div>
    </div>
  );
};

export default React.memo(GaugeMeter);
