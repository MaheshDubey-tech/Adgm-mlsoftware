import React, { useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { PageId } from './types';
import { CommandOverview } from './pages/CommandOverview';
import { SensorAnalytics } from './pages/SensorAnalytics';
import { AerodynamicLab } from './pages/AerodynamicLab';
import { MachineLearningLab } from './pages/MachineLearningLab';
import { PerformanceAnalytics } from './pages/PerformanceAnalytics';
import { ResearchReport } from './pages/ResearchReport';

export function App() {
  const [activePage, setActivePage] = useState<PageId>('overview');

  const renderPage = () => {
    switch (activePage) {
      case 'overview':
        return <CommandOverview onNavigate={setActivePage} />;
      case 'sensors':
        return <SensorAnalytics />;
      case 'aero':
        return <AerodynamicLab />;
      case 'ml-lab':
        return <MachineLearningLab />;
      case 'analytics':
        return <PerformanceAnalytics />;
      case 'report':
        return <ResearchReport />;
      default:
        return <CommandOverview onNavigate={setActivePage} />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#050A14] text-slate-100 aero-grid-bg">
      <Sidebar activePage={activePage} onSelectPage={setActivePage} />
      <main className="flex-1 min-w-0 p-5 sm:p-7 lg:p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto">{renderPage()}</div>
      </main>
    </div>
  );
}

export default App;
