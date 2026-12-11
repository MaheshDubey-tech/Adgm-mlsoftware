import React from 'react';
import { PageId } from '../types';

interface SidebarProps {
  activePage: PageId;
  onSelectPage: (page: PageId) => void;
}

const STUDIO_NAV: { id: PageId; short: string; label: string }[] = [
  { id: 'studio-overview', short: '1. Overview', label: 'A. Research Overview' },
  { id: 'studio-ml', short: '2. ML Benchmark', label: 'B. Independent ML Benchmark Lab' },
  { id: 'studio-perf', short: '3. Compute Profiler', label: 'C. Embedded Performance Lab' },
  { id: 'studio-sims', short: '4. Simulations', label: 'D. Engineering Simulation Lab' },
  { id: 'studio-signal', short: '5. Signal Quality', label: 'E. Signal Quality Research' },
  { id: 'studio-vv', short: '6. V&V Centre', label: 'F. Verification & Validation Centre' },
  { id: 'studio-literature', short: '7. Literature', label: 'G. Research Literature Centre' },
  { id: 'studio-reports', short: '8. Reports', label: 'H. Research Reports (PDF / CSV)' },
  { id: 'studio-architecture', short: '9. Architecture', label: 'Conceptual System Visualization' },
];

const EXTRA_NAV: { id: PageId; label: string }[] = [
  { id: 'sensors', label: 'Sensor Data Analytics' },
  { id: 'aero', label: 'Aerodynamic Research Lab' },
];

export const Sidebar: React.FC<SidebarProps> = ({ activePage, onSelectPage }) => {
  return (
    <aside className="w-full lg:w-72 shrink-0 bg-[#EFECE4] border-b lg:border-b-0 lg:border-r border-[#DCD5C7] flex flex-col">
      <div className="p-5 border-b border-[#DCD5C7]">
        <h1 className="text-xl font-bold font-serif text-[#111111]">ADGM Research Studio</h1>
        <p className="mt-1.5 text-xs text-[#4A463F] leading-relaxed">
          Computational Research, Machine Learning Benchmarking &amp; Engineering Validation Platform
        </p>
      </div>

      <div className="p-3.5 flex-1">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#57524A] px-2 mb-2">
          Research Pathway
        </div>
        <nav className="space-y-1.5">
          {STUDIO_NAV.map((item) => {
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelectPage(item.id)}
                className={`w-full text-left px-3 py-2 rounded-lg text-xs font-medium transition border ${
                  active
                    ? 'bg-[#111111] text-[#FFFFFF] border-[#111111] font-semibold'
                    : 'bg-[#FFFFFF] text-[#111111] border-[#DDD6C7] hover:border-[#111111]'
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="mt-5 pt-4 border-t border-[#DCD5C7]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#57524A] px-2 mb-2">
            Extended Research Modules
          </div>
          <nav className="space-y-1.5">
            {EXTRA_NAV.map((item) => {
              const active = activePage === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => onSelectPage(item.id)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-xs font-medium transition border ${
                    active
                      ? 'bg-[#111111] text-[#FFFFFF] border-[#111111] font-semibold'
                      : 'bg-[#FAF8F4] text-[#111111] border-[#DDD6C7] hover:border-[#111111]'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>
      </div>
    </aside>
  );
};

export const PATHWAY_STEPS = STUDIO_NAV;
