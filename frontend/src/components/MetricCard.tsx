import React from 'react';

interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  status?: 'green' | 'red' | 'orange' | 'blue' | 'gold' | 'default';
  borderColor?: string;
}

const statusMap: Record<string, string> = {
  green: 'var(--signal-green)',
  red: 'var(--signal-red)',
  orange: 'var(--signal-orange)',
  blue: 'var(--signal-blue)',
  gold: 'var(--signal-gold)',
  default: 'var(--text-primary)',
};

const MetricCard: React.FC<MetricCardProps> = ({
  title, value, subtitle, status = 'default', borderColor
}) => {
  const color = statusMap[status];
  
  return (
    <div
      className="terminal-card flex flex-col gap-1 relative overflow-hidden"
      style={borderColor ? { borderTopColor: borderColor, borderTopWidth: 2 } : {}}
    >
      <div className="text-[9px] font-bold text-gray-500 uppercase tracking-widest">{title}</div>
      <div className="text-xl font-mono font-bold leading-none" style={{ color }}>{value}</div>
      {subtitle && (
        <div className="text-[10px] text-gray-500 mt-0.5">{subtitle}</div>
      )}
    </div>
  );
};

export default React.memo(MetricCard);
