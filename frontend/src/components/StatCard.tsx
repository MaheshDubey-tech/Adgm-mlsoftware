import React from 'react';

interface StatCardProps {
  label: string;
  value: string | number;
  sublabel?: string;
  accent?: string;
  icon?: React.ReactNode;
}

export const StatCard: React.FC<StatCardProps> = ({ label, value, sublabel, icon }) => {
  return (
    <div className="bg-[#FFFFFF] border border-[#DDD6C7] border-t-2 border-t-[#111111] rounded-xl p-4 shadow-sm">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-[#57524A]">{label}</span>
        {icon && <span className="text-[#111111]">{icon}</span>}
      </div>
      <div className="mt-1.5 text-2xl font-bold font-mono tracking-tight text-[#111111]">{value}</div>
      {sublabel && <div className="mt-1 text-xs text-[#4A463F] truncate">{sublabel}</div>}
    </div>
  );
};
