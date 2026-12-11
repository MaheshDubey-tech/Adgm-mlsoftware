import React, { useState } from 'react';
import { PATHWAY_STEPS, Sidebar } from './components/Sidebar';
import { PageId } from './types';
import { StudioOverview } from './pages/StudioOverview';
import { StudioMLBenchmark } from './pages/StudioMLBenchmark';
import { StudioEmbeddedPerf } from './pages/StudioEmbeddedPerf';
import { StudioEngineeringSims } from './pages/StudioEngineeringSims';
import { StudioSignalQuality } from './pages/StudioSignalQuality';
import { StudioValidationCentre } from './pages/StudioValidationCentre';
import { StudioLiteratureCentre } from './pages/StudioLiteratureCentre';
import { StudioReports } from './pages/StudioReports';
import { StudioArchitecture } from './pages/StudioArchitecture';
import { SensorAnalytics } from './pages/SensorAnalytics';
import { AerodynamicLab } from './pages/AerodynamicLab';

export function App() {
  const [activePage, setActivePage] = useState<PageId>('studio-overview');

  const renderPage = () => {
    switch (activePage) {
      case 'studio-overview':
        return <StudioOverview />;
      case 'studio-ml':
        return <StudioMLBenchmark />;
      case 'studio-perf':
        return <StudioEmbeddedPerf />;
      case 'studio-sims':
        return <StudioEngineeringSims />;
      case 'studio-signal':
        return <StudioSignalQuality />;
      case 'studio-vv':
        return <StudioValidationCentre />;
      case 'studio-literature':
        return <StudioLiteratureCentre />;
      case 'studio-reports':
        return <StudioReports />;
      case 'studio-architecture':
        return <StudioArchitecture />;
      case 'sensors':
        return <SensorAnalytics />;
      case 'aero':
        return <AerodynamicLab />;
      default:
        return <StudioOverview />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#FAF8F4] text-[#111111]">
      <Sidebar activePage={activePage} onSelectPage={setActivePage} />
      <main className="flex-1 min-w-0 p-5 sm:p-7 lg:p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto space-y-5">
          {/* Editorial White Header */}
          <header className="bg-[#FFFFFF] border border-[#DDD6C7] rounded-xl px-6 py-5 shadow-sm">
            <div className="text-[11px] font-mono font-semibold uppercase tracking-widest text-[#57524A]">
              Computational Engineering &amp; Validation Workspace
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold font-serif text-[#111111] mt-1">
              ADGM Research Studio
            </h1>
            <p className="text-sm text-[#4A463F] mt-1">
              Computational Research, Machine Learning Benchmarking &amp; Engineering Validation Platform
            </p>
          </header>

          {/* Interactive Research Pathway Stepper */}
          <div className="bg-[#EFECE4] border border-[#DDD6C7] rounded-xl p-2.5 flex flex-wrap items-center gap-1.5">
            {PATHWAY_STEPS.map((step, idx) => {
              const active = activePage === step.id;
              return (
                <React.Fragment key={step.id}>
                  <button
                    onClick={() => setActivePage(step.id)}
                    className={`px-2.5 py-1 rounded text-xs font-medium transition border ${
                      active
                        ? 'bg-[#111111] text-[#FFFFFF] border-[#111111] font-semibold'
                        : 'bg-[#FFFFFF] text-[#111111] border-[#DDD6C7] hover:border-[#111111]'
                    }`}
                  >
                    {step.short}
                  </button>
                  {idx < PATHWAY_STEPS.length - 1 && (
                    <span className="text-xs text-[#8A8275] select-none">→</span>
                  )}
                </React.Fragment>
              );
            })}
          </div>

          {renderPage()}
        </div>
      </main>
    </div>
  );
}

export default App;
