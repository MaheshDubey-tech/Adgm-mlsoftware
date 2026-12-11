import React, { useState } from 'react';

const STAGES = [
  {
    id: '1. Research & Design',
    tier: 'Specification Tier',
    desc: 'Define objectives, governing equations, and strict evidence criteria (Proposed).',
  },
  {
    id: '2. Computational Modelling',
    tier: 'Computation Tier',
    desc: 'Cantilever beam mechanics & 1D thermal PDE numerical solvers (Simulated).',
  },
  {
    id: '3. Independent ML Benchmarking',
    tier: 'Computation Tier',
    desc: 'Benign UCI & calibration datasets with Scikit-learn & PyTorch (Measured).',
  },
  {
    id: '4. Engineering Verification',
    tier: 'Validation Tier',
    desc: 'Analytical vs. numerical residuals, sensitivity sweeps & Monte Carlo UQ.',
  },
  {
    id: '5. Embedded Feasibility Assessment',
    tier: 'Validation Tier',
    desc: 'Host CPU latency, P95, RSS memory & artifact footprint (Host Proxy).',
  },
  {
    id: '6. Validation & Documentation',
    tier: 'Reporting Tier',
    desc: 'SQLite experiment registry, literature gap matrix, PDF & CSV exports.',
  },
];

export const StudioArchitecture: React.FC = () => {
  const [activeIdx, setActiveIdx] = useState(0);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">Conceptual System Visualization</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Interactive architectural blueprint of ADGM Research Studio’s non-weaponized computational and validation workflow.
        </p>
      </div>

      {/* Isometric 3D-Style Layered Architecture SVG */}
      <div className="aero-card rounded-xl p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-base font-bold font-serif">Layered 3D Research Architecture</h3>
          <span className="text-xs font-mono text-[#57524A]">Click any stage node to inspect</span>
        </div>

        <svg viewBox="0 0 860 320" className="w-full h-auto bg-[#FAF8F4] rounded-lg border border-[#DDD6C7]">
          {/* Isometric horizontal tier planes */}
          <polygon points="90,260 720,260 790,215 160,215" fill="#EFECE4" stroke="#C9C0B0" strokeWidth="1" />
          <text x="110" y="250" fontSize="11" fill="#57524A" fontFamily="monospace">SPECIFICATION &amp; DATA PROVENANCE TIER</text>

          <polygon points="90,175 720,175 790,130 160,130" fill="#FFFFFF" stroke="#C9C0B0" strokeWidth="1" />
          <text x="110" y="165" fontSize="11" fill="#57524A" fontFamily="monospace">COMPUTATION &amp; BENCHMARKING TIER</text>

          <polygon points="90,90 720,90 790,45 160,45" fill="#EFECE4" stroke="#C9C0B0" strokeWidth="1" />
          <text x="110" y="80" fontSize="11" fill="#57524A" fontFamily="monospace">VERIFICATION, VALIDATION &amp; REPORTING TIER</text>

          {/* Connecting pathway */}
          <polyline
            points="160,235 280,152 400,152 520,68 630,152 730,68"
            fill="none"
            stroke="#111111"
            strokeWidth="2"
            strokeDasharray="5 4"
          />

          {[
            { x: 160, y: 235 },
            { x: 280, y: 152 },
            { x: 400, y: 152 },
            { x: 520, y: 68 },
            { x: 630, y: 152 },
            { x: 730, y: 68 },
          ].map((pt, idx) => {
            const active = activeIdx === idx;
            return (
              <g key={idx} onClick={() => setActiveIdx(idx)} style={{ cursor: 'pointer' }}>
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={active ? 14 : 10}
                  fill={active ? '#111111' : '#FFFFFF'}
                  stroke="#111111"
                  strokeWidth="2"
                />
                <text
                  x={pt.x}
                  y={pt.y + 4}
                  textAnchor="middle"
                  fontSize="11"
                  fontWeight="bold"
                  fill={active ? '#FFFFFF' : '#111111'}
                >
                  {idx + 1}
                </text>
                <text
                  x={pt.x}
                  y={pt.y - 18}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="600"
                  fill="#111111"
                >
                  {STAGES[idx].id.split('. ')[1]}
                </text>
              </g>
            );
          })}
        </svg>

        <div className="mt-4 p-4 rounded-lg bg-[#EFECE4] border border-[#DDD6C7]">
          <div className="text-xs font-mono text-[#57524A] uppercase">{STAGES[activeIdx].tier}</div>
          <div className="text-base font-bold font-serif mt-0.5">{STAGES[activeIdx].id}</div>
          <div className="text-xs text-[#4A463F] mt-1">{STAGES[activeIdx].desc}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {STAGES.map((s, idx) => (
          <button
            key={s.id}
            onClick={() => setActiveIdx(idx)}
            className={`text-left aero-card rounded-xl p-4 border-l-4 transition ${
              activeIdx === idx ? 'border-l-[#111111] bg-[#EFECE4]' : 'border-l-[#C9C0B0]'
            }`}
          >
            <div className="text-sm font-bold text-[#111111]">{s.id}</div>
            <div className="text-xs text-[#4A463F] mt-1">{s.desc}</div>
          </button>
        ))}
      </div>
    </div>
  );
};
