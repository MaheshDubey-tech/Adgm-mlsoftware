import React from 'react';

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  accent?: 'cyan' | 'blue' | 'emerald' | 'amber' | 'rose';
  icon?: React.ReactNode;
}

const ACCENT_MAP = {
  cyan: 'text-cyan-300 border-cyan-500/25',
  blue: 'text-blue-300 border-blue-500/25',
  emerald: 'text-emerald-300 border-emerald-500/25',
  amber: 'text-amber-300 border-amber-500/25',
  rose: 'text-rose-300 border-rose-500/25',
};

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  sublabel,
  accent = 'cyan',
  icon,
}) => {
  return (
    <div className={`aero-card rounded-xl p-4 border ${ACCENT_MAP[accent]} transition-transform duration-150 hover:-translate-y-0.5`}>
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-mono uppercase tracking-wider text-slate-400">{label}</span>
        {icon && <span className={ACCENT_MAP[accent].split(' ')[0]}>{icon}</span>}
      </div>
      <div className="mt-2 text-2xl font-bold font-mono tracking-tight text-white">{value}</div>
      {sublabel && <div className="mt-1 text-xs text-slate-400 truncate">{sublabel}</div>}
    </div>
  );
};
