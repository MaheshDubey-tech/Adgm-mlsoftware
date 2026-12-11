import React from 'react';
import {
  Activity,
  BarChart3,
  Cpu,
  FileText,
  Radio,
  ShieldCheck,
  Wind,
} from 'lucide-react';
import { PageId } from '../types';

interface SidebarProps {
  activePage: PageId;
  onSelectPage: (page: PageId) => void;
  systemStatus?: string;
}

const NAV_ITEMS: { id: PageId; label: string; subtitle: string; icon: React.ReactNode }[] = [
  {
    id: 'overview',
    label: 'Command Overview',
    subtitle: 'System telemetry & models',
    icon: <Activity className="w-4 h-4" />,
  },
  {
    id: 'sensors',
    label: 'Sensor Data Analytics',
    subtitle: 'Signal quality & anomalies',
    icon: <Radio className="w-4 h-4" />,
  },
  {
    id: 'aero',
    label: 'Aerodynamic Research Lab',
    subtitle: 'Wind-tunnel & drag ML',
    icon: <Wind className="w-4 h-4" />,
  },
  {
    id: 'ml-lab',
    label: 'Machine Learning Lab',
    subtitle: 'Train & version models',
    icon: <Cpu className="w-4 h-4" />,
  },
  {
    id: 'analytics',
    label: 'Performance Analytics',
    subtitle: 'Metrics & distributions',
    icon: <BarChart3 className="w-4 h-4" />,
  },
  {
    id: 'report',
    label: 'Research Report',
    subtitle: 'Export competition PDF',
    icon: <FileText className="w-4 h-4" />,
  },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onSelectPage,
  systemStatus = 'OPERATIONAL',
}) => {
  return (
    <aside className="w-full lg:w-72 shrink-0 bg-[#070D19] border-b lg:border-b-0 lg:border-r border-[#1E2D4A] flex flex-col justify-between">
      <div>
        <div className="p-5 border-b border-[#1E2D4A]">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-cyan-400/20 to-blue-600/30 border border-cyan-400/40 flex items-center justify-center shadow-[0_0_20px_rgba(0,212,255,0.18)]">
              <Cpu className="w-5 h-5 text-cyan-300" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-wider text-white">ADGM INTELLIGENCE</h1>
              <p className="text-[11px] text-cyan-300/80 font-mono uppercase tracking-wider">
                Aerospace ML Platform
              </p>
            </div>
          </div>
          <p className="mt-3 text-xs text-slate-400 leading-relaxed">
            Machine Learning, Sensor Intelligence &amp; Aerodynamic Research Platform
          </p>
        </div>

        <nav className="p-3 space-y-1.5">
          {NAV_ITEMS.map((item) => {
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelectPage(item.id)}
                className={`w-full text-left px-3.5 py-2.5 rounded-lg transition-all duration-150 flex items-center gap-3 border ${
                  active
                    ? 'bg-gradient-to-r from-cyan-500/15 to-blue-600/10 border-cyan-400/40 text-white shadow-[0_0_16px_rgba(0,212,255,0.08)]'
                    : 'border-transparent text-slate-400 hover:text-slate-100 hover:bg-slate-800/40'
                }`}
              >
                <span className={active ? 'text-cyan-300' : 'text-slate-500'}>{item.icon}</span>
                <div className="min-w-0">
                  <div className="text-sm font-medium truncate">{item.label}</div>
                  <div className="text-[11px] text-slate-500 truncate">{item.subtitle}</div>
                </div>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-4 border-t border-[#1E2D4A] space-y-3 hidden lg:block">
        <div className="rounded-lg bg-[#0B1424] border border-[#1E2D4A] p-3">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-400 font-mono">ENGINE STATUS</span>
            <span className="inline-flex items-center gap-1.5 text-emerald-400 font-mono font-semibold">
              <span className="w-2 h-2 rounded-full bg-emerald-400 status-pulse" />
              {systemStatus}
            </span>
          </div>
          <div className="mt-2 flex items-center gap-2 text-[11px] text-slate-400">
            <ShieldCheck className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
            <span>Independent Non-Weaponized Research Mode</span>
          </div>
        </div>
      </div>
    </aside>
  );
};
