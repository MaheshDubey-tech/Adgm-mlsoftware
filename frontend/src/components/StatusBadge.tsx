import React from 'react';

interface StatusBadgeProps {
  status: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const norm = status.toLowerCase();
  let cls = 'bg-slate-800 text-slate-300 border-slate-700';

  if (
    norm.includes('normal') ||
    norm.includes('operational') ||
    norm.includes('success') ||
    norm.includes('improved') ||
    norm.includes('laminar') ||
    norm === 'active'
  ) {
    cls = 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35';
  } else if (
    norm.includes('interference') ||
    norm.includes('warning') ||
    norm.includes('transitional') ||
    norm.includes('pending')
  ) {
    cls = 'bg-amber-500/15 text-amber-300 border-amber-500/35';
  } else if (
    norm.includes('anomaly') ||
    norm.includes('error') ||
    norm.includes('regressed')
  ) {
    cls = 'bg-rose-500/15 text-rose-300 border-rose-500/35';
  } else if (
    norm.includes('turbulent') ||
    norm.includes('synthetic') ||
    norm.includes('training')
  ) {
    cls = 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35';
  } else if (norm.includes('experimental') || norm.includes('manual') || norm.includes('mixed')) {
    cls = 'bg-blue-500/15 text-blue-300 border-blue-500/35';
  }

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-mono border ${cls}`}>
      {status}
    </span>
  );
};
