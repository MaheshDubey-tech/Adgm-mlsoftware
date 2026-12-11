import React from 'react';

interface StatusBadgeProps {
  status: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const isStrong =
    status.toLowerCase().includes('validated') ||
    status.toLowerCase().includes('measured') ||
    status.toLowerCase() === 'active';

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded text-[11px] font-semibold border ${
        isStrong
          ? 'bg-[#111111] text-[#FFFFFF] border-[#111111]'
          : 'bg-[#EFECE4] text-[#111111] border-[#C9C0B0]'
      }`}
    >
      {status}
    </span>
  );
};
