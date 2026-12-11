import React, { Suspense, lazy, useState } from 'react';
import { PATHWAY_STEPS, Sidebar } from './components/Sidebar';
import { PageId } from './types';
import { StudioOverview } from './pages/StudioOverview';

const StudioMLBenchmark = lazy(() => import('./pages/StudioMLBenchmark').then((m) => ({ default: m.StudioMLBenchmark })));
const StudioEmbeddedPerf = lazy(() => import('./pages/StudioEmbeddedPerf').then((m) => ({ default: m.StudioEmbeddedPerf })));
const StudioEngineeringSims = lazy(() => import('./pages/StudioEngineeringSims').then((m) => ({ default: m.StudioEngineeringSims })));
const StudioSignalQuality = lazy(() => import('./pages/StudioSignalQuality').then((m) => ({ default: m.StudioSignalQuality })));
const StudioValidationCentre = lazy(() => import('./pages/StudioValidationCentre').then((m) => ({ default: m.StudioValidationCentre })));
const StudioLiteratureCentre = lazy(() => import('./pages/StudioLiteratureCentre').then((m) => ({ default: m.StudioLiteratureCentre })));
const StudioReports = lazy(() => import('./pages/StudioReports').then((m) => ({ default: m.StudioReports })));
const StudioArchitecture = lazy(() => import('./pages/StudioArchitecture').then((m) => ({ default: m.StudioArchitecture })));
const SensorAnalytics = lazy(() => import('./pages/SensorAnalytics').then((m) => ({ default: m.SensorAnalytics })));
const AerodynamicLab = lazy(() => import('./pages/AerodynamicLab').then((m) => ({ default: m.AerodynamicLab })));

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

          <Suspense fallback={<div className="aero-card rounded-xl p-6 text-sm text-[#4A463F]">Loading module...</div>}>
            {renderPage()}
          </Suspense>
        </div>
      </main>
    </div>
  );
}

export default App;
