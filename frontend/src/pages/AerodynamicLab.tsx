import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Gauge,
  Play,
  Shield,
  Sparkles,
  Upload,
  Wind,
} from 'lucide-react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { AeroObservation, DatasetInfo } from '../types';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';

export const AerodynamicLab: React.FC = () => {
  const [testBodies, setTestBodies] = useState<string[]>([
    'NACA-0012 Airfoil',
    'Calibration Sphere',
    'Pitot-Static Probe',
    'Blunt Cylinder Probe',
    'Research Lifting Body',
  ]);
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<number | undefined>(undefined);
  const [observations, setObservations] = useState<AeroObservation[]>([]);

  const [inputs, setInputs] = useState({
    experiment_id: 'WT-EXP-204',
    test_body_type: 'NACA-0012 Airfoil',
    air_density_kg_m3: 1.225,
    air_velocity_m_s: 48.0,
    temperature_k: 288.15,
    pressure_pa: 101325,
    reference_area_m2: 0.08,
    characteristic_length_m: 0.25,
    angle_of_attack_deg: 4.0,
    measured_cd: '',
    save_observation: false,
    approve_for_training: false,
  });

  const [result, setResult] = useState<Awaited<ReturnType<typeof api.analyzeAeroCondition>> | null>(null);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const loadData = async (dsId = selectedDatasetId) => {
    try {
      const [cfg, opts] = await Promise.all([api.getAeroConfig(), api.getMlOptions()]);
      setTestBodies(cfg.test_bodies);
      const aeroDs = opts.datasets.filter((d) => d.domain === 'aerodynamic');
      setDatasets(aeroDs);
      const activeId = dsId ?? aeroDs[0]?.id;
      if (!dsId && activeId) setSelectedDatasetId(activeId);
      const obsRes = await api.getAeroObservations({ dataset_id: activeId, limit: 100 });
      setObservations(obsRes.observations);
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Failed to load aerodynamic lab' });
    }
  };

  const runAnalysis = async (saveObs = inputs.save_observation) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.analyzeAeroCondition({
        ...inputs,
        measured_cd: inputs.measured_cd ? Number(inputs.measured_cd) : null,
        dataset_id: selectedDatasetId,
        save_observation: saveObs,
      });
      setResult(res);
      if (saveObs && res.saved_observation) {
        setBanner({
          type: 'ok',
          text: `Saved wind-tunnel experiment ${res.experiment_id} (#${res.saved_observation.id}).`,
        });
        await loadData(selectedDatasetId);
      }
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Analysis failed' });
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    loadData();
    runAnalysis(false);
  }, []);

  const handleGenerate = async () => {
    setBusy(true);
    try {
      const res = await api.generateAeroDataset({ count: 200, seed: Math.floor(Math.random() * 900) + 100 });
      setSelectedDatasetId(res.dataset_id);
      setBanner({ type: 'ok', text: `Generated wind-tunnel dataset '${res.dataset_name}' (${res.inserted_rows} runs).` });
      await loadData(res.dataset_id);
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Generation failed' });
    } finally {
      setBusy(false);
    }
  };

  const handleCsvUpload = async () => {
    if (!csvFile) return;
    setBusy(true);
    try {
      const res = await api.uploadAeroCsv(csvFile);
      setSelectedDatasetId(res.dataset_id);
      setBanner({ type: 'ok', text: `Ingested experimental CSV '${res.dataset_name}' (${res.inserted_rows} rows).` });
      await loadData(res.dataset_id);
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Upload failed' });
    } finally {
      setBusy(false);
    }
  };

  const scatterData = observations
    .filter((o) => o.predicted_cd != null)
    .slice(0, 80)
    .map((o) => ({
      actual_cd: o.drag_coefficient,
      ml_cd: o.predicted_cd,
      body: o.test_body_type,
      re_k: Math.round(o.reynolds_number / 1000),
    }));

  const phys = result?.physics;
  const mlEst = result?.ml_estimate;
  const errAnalysis = result?.error_analysis;

  // Dynamic force arrow scaling for non-weaponized wind-tunnel SVG visualizer
  const dragN = mlEst?.predicted_drag_force_n ?? phys?.reference_drag_force_n ?? 0;
  const arrowLen = Math.min(130, Math.max(30, 30 + dragN * 0.45));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs font-mono uppercase tracking-widest text-[#57524A]">
            Module 1B • Non-Weaponized Wind-Tunnel Analytics
          </div>
          <h2 className="text-2xl font-bold text-[#111111] mt-0.5">Aerodynamic Research Lab</h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-[11px] font-mono text-[#111111]">
            <Shield className="w-3.5 h-3.5" />
            Calibration Bodies Only • No Trajectory / Targeting
          </span>
          <select
            value={selectedDatasetId || ''}
            onChange={(e) => {
              const id = Number(e.target.value);
              setSelectedDatasetId(id);
              loadData(id);
            }}
            className="aero-input text-xs font-mono"
          >
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.row_count} runs)
              </option>
            ))}
          </select>
        </div>
      </div>

      {banner && (
        <div
          className={`p-3 rounded-lg border text-xs font-mono flex items-center gap-2 ${
            banner.type === 'ok'
              ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-200'
              : 'bg-rose-500/10 border-rose-500/40 text-rose-200'
          }`}
        >
          {banner.type === 'ok' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{banner.text}</span>
        </div>
      )}

      {/* Inputs & Non-Weaponized Force Visualizer */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 aero-card rounded-xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#111111]">Controlled Wind-Tunnel Condition Parameters</h3>
            <span className="text-xs font-mono text-[#111111]">
              {mlEst ? `ML Model: ${mlEst.model_family} (${mlEst.model_version})` : 'Analytical Baseline'}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Experiment ID</span>
              <input className="aero-input w-full" value={inputs.experiment_id} onChange={(e) => setInputs({ ...inputs, experiment_id: e.target.value })} />
            </label>
            <label className="space-y-1 col-span-2 sm:col-span-2">
              <span className="text-[#57524A] font-mono">Non-Weaponized Test Body</span>
              <select className="aero-input w-full" value={inputs.test_body_type} onChange={(e) => setInputs({ ...inputs, test_body_type: e.target.value })}>
                {testBodies.map((b) => (
                  <option key={b} value={b}>{b}</option>
                ))}
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Air Density ρ (kg/m³)</span>
              <input type="number" step="0.005" className="aero-input w-full" value={inputs.air_density_kg_m3} onChange={(e) => setInputs({ ...inputs, air_density_kg_m3: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Air Velocity v (m/s)</span>
              <input type="number" step="0.5" className="aero-input w-full" value={inputs.air_velocity_m_s} onChange={(e) => setInputs({ ...inputs, air_velocity_m_s: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Temperature T (K)</span>
              <input type="number" step="0.5" className="aero-input w-full" value={inputs.temperature_k} onChange={(e) => setInputs({ ...inputs, temperature_k: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Static Pressure P (Pa)</span>
              <input type="number" step="100" className="aero-input w-full" value={inputs.pressure_pa} onChange={(e) => setInputs({ ...inputs, pressure_pa: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Ref Surface Area A (m²)</span>
              <input type="number" step="0.005" className="aero-input w-full" value={inputs.reference_area_m2} onChange={(e) => setInputs({ ...inputs, reference_area_m2: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Char. Length L (m)</span>
              <input type="number" step="0.01" className="aero-input w-full" value={inputs.characteristic_length_m} onChange={(e) => setInputs({ ...inputs, characteristic_length_m: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Angle of Attack (°)</span>
              <input type="number" step="0.5" className="aero-input w-full" value={inputs.angle_of_attack_deg} onChange={(e) => setInputs({ ...inputs, angle_of_attack_deg: Number(e.target.value) })} />
            </label>
            <label className="space-y-1 col-span-2">
              <span className="text-[#57524A] font-mono">Optional Measured Wind-Tunnel Cd (for Error Analysis)</span>
              <input type="number" step="0.0001" placeholder="Leave blank to compare vs analytical physics" className="aero-input w-full" value={inputs.measured_cd} onChange={(e) => setInputs({ ...inputs, measured_cd: e.target.value })} />
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <label className="inline-flex items-center gap-2 text-xs text-[#3D3932]">
              <input
                type="checkbox"
                checked={inputs.approve_for_training}
                onChange={(e) => setInputs({ ...inputs, approve_for_training: e.target.checked })}
              />
              Approve logged run for ML training pool
            </label>
            <div className="flex items-center gap-2">
              <button
                disabled={busy}
                onClick={() => runAnalysis(false)}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-semibold text-xs hover:from-cyan-400 hover:to-blue-500 transition"
              >
                <Play className="w-3.5 h-3.5" />
                Run Aero Simulation &amp; ML Estimate
              </button>
              <button
                disabled={busy}
                onClick={() => runAnalysis(true)}
                className="px-3.5 py-2 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-[#111111] font-mono text-xs hover:bg-emerald-500/25 transition"
              >
                Log Experiment
              </button>
            </div>
          </div>
        </div>

        {/* Aerodynamic Force Visualization */}
        <div className="aero-card rounded-xl p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-mono uppercase tracking-wider text-[#111111]">
                Wind-Tunnel Force Vector View
              </span>
              {phys && <StatusBadge status={phys.flow_regime} />}
            </div>
            <div className="rounded-lg bg-[#FAF8F4] border border-[#DDD6C7] p-3 mt-2">
              <svg viewBox="0 0 360 165" className="w-full h-40">
                {/* Airflow streamlines */}
                {[30, 55, 82, 110, 135].map((y) => (
                  <line
                    key={y}
                    x1="12"
                    y1={y}
                    x2="348"
                    y2={y}
                    stroke="#1E3A5F"
                    strokeWidth="1"
                    strokeDasharray="6 6"
                  />
                ))}
                {/* Velocity inlet arrow */}
                <line x1="18" y1="82" x2="88" y2="82" stroke="#00D4FF" strokeWidth="2.5" />
                <polygon points="88,77 98,82 88,87" fill="#00D4FF" />
                <text x="18" y="72" fill="#7DD3FC" fontSize="10" fontFamily="monospace">
                  v = {inputs.air_velocity_m_s} m/s
                </text>

                {/* Non-weaponized test body shape */}
                <g transform={`translate(160,82) rotate(${-inputs.angle_of_attack_deg})`}>
                  {inputs.test_body_type.includes('Sphere') ? (
                    <circle cx="0" cy="0" r="24" fill="#1E293B" stroke="#38BDF8" strokeWidth="2" />
                  ) : inputs.test_body_type.includes('Cylinder') ? (
                    <rect x="-18" y="-24" width="36" height="48" rx="4" fill="#1E293B" stroke="#38BDF8" strokeWidth="2" />
                  ) : (
                    <path
                      d="M -42,0 C -26,-16 12,-14 44,0 C 12,14 -26,16 -42,0 Z"
                      fill="#1E293B"
                      stroke="#38BDF8"
                      strokeWidth="2"
                    />
                  )}
                </g>

                {/* Drag Force Vector */}
                <line
                  x1="205"
                  y1="82"
                  x2={205 + arrowLen}
                  y2="82"
                  stroke="#F59E0B"
                  strokeWidth="3"
                />
                <polygon
                  points={`${205 + arrowLen},76 ${216 + arrowLen},82 ${205 + arrowLen},88`}
                  fill="#F59E0B"
                />
                <text x="205" y="70" fill="#FCD34D" fontSize="10" fontFamily="monospace">
                  F_D = {dragN.toFixed(2)} N
                </text>
              </svg>
            </div>
          </div>

          {errAnalysis && (
            <div className="mt-3 rounded-lg bg-[#FAF8F4] border border-[#DDD6C7] p-3 space-y-1.5 text-xs font-mono">
              <div className="text-[#57524A]">ERROR ANALYSIS ({errAnalysis.reference_source.replace('_', ' ').toUpperCase()})</div>
              <div className="flex justify-between">
                <span className="text-[#3D3932]">Reference Cd:</span>
                <span className="text-[#111111]">{errAnalysis.reference_cd}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#3D3932]">ML Estimate Cd:</span>
                <span className="text-[#111111]">{errAnalysis.ml_estimated_cd}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#3D3932]">Abs / Rel Error:</span>
                <span className={errAnalysis.pct_cd_error < 5 ? 'text-[#111111]' : 'text-[#4A463F]'}>
                  {errAnalysis.abs_cd_error} ({errAnalysis.pct_cd_error}%)
                </span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Computed Physics & ML Output Cards */}
      {phys && (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          <StatCard
            label="Reynolds Number (Re)"
            value={Math.round(phys.reynolds_number).toLocaleString()}
            sublabel={`Regime: ${phys.flow_regime} | Mach ${phys.mach_number.toFixed(3)}`}
            accent="cyan"
            icon={<Wind className="w-4 h-4" />}
          />
          <StatCard
            label="ML Drag Coefficient (Cd)"
            value={mlEst?.predicted_cd?.toFixed(4) ?? phys.reference_cd.toFixed(4)}
            sublabel={`Ref Cd: ${phys.reference_cd.toFixed(4)}`}
            accent="blue"
            icon={<Gauge className="w-4 h-4" />}
          />
          <StatCard
            label="Estimated Drag Force"
            value={`${(mlEst?.predicted_drag_force_n ?? phys.reference_drag_force_n).toFixed(2)} N`}
            sublabel={`Dynamic Pressure q = ${phys.dynamic_pressure_pa.toFixed(1)} Pa`}
            accent="amber"
          />
          <StatCard
            label="Sutherland Viscosity μ"
            value={`${(phys.dynamic_viscosity_pa_s * 1e5).toFixed(3)}×10⁻⁵`}
            sublabel="Pa·s at test temperature"
            accent="emerald"
          />
        </div>
      )}

      {/* Charts: Airflow Velocity Sweep + Experimental vs ML Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-[#111111] mb-1">Airflow Velocity Sweep: Reference vs ML Drag Force</h3>
          <p className="text-xs text-[#57524A] mb-4">Drag force (N) across controlled tunnel velocities (15–115 m/s)</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={result?.velocity_sweep || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="velocity_m_s" tick={{ fill: '#94A3B8', fontSize: 10 }} label={{ value: 'Velocity (m/s)', position: 'insideBottom', offset: -2, fill: '#64748B', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="reference_drag_n" name="Physics Reference (N)" stroke="#3B82F6" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="ml_drag_n" name="ML Estimate (N)" stroke="#00D4FF" strokeWidth={2} strokeDasharray="4 4" dot={{ r: 2 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-[#111111] mb-1">Experimental / Reference Cd vs ML Predicted Cd</h3>
          <p className="text-xs text-[#57524A] mb-4">Stored dataset parity across non-weaponized test bodies</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis type="number" dataKey="actual_cd" name="Observed Cd" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis type="number" dataKey="ml_cd" name="ML Cd" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Scatter name="Test Runs" data={scatterData} fill="#10B981" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Dataset Ingestion Tools */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-4 flex items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[#111111]">
              <Sparkles className="w-4 h-4 text-[#111111]" />
              Generate Synthetic Wind-Tunnel Batch
            </div>
            <p className="text-xs text-[#57524A] mt-0.5">Creates 200 reproducible runs across all 5 test bodies.</p>
          </div>
          <button
            disabled={busy}
            onClick={handleGenerate}
            className="px-3.5 py-2 rounded-lg bg-cyan-500/15 border border-cyan-500/40 text-cyan-200 text-xs font-mono shrink-0"
          >
            Generate Batch
          </button>
        </div>

        <div className="aero-card rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#111111]">
            <Upload className="w-4 h-4 text-[#111111]" />
            <span>Upload Experimental Tunnel CSV</span>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
              className="text-xs text-[#3D3932] max-w-[180px]"
            />
            <button
              disabled={busy || !csvFile}
              onClick={handleCsvUpload}
              className="px-3 py-1.5 rounded-lg bg-blue-500/20 border border-blue-500/40 text-blue-200 text-xs font-mono disabled:opacity-40"
            >
              Upload CSV
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
