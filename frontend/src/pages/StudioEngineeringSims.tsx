import React, { useEffect, useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';

export const StudioEngineeringSims: React.FC = () => {
  const [tab, setTab] = useState<'beam' | 'heat'>('beam');
  const [beamMats, setBeamMats] = useState<Record<string, number>>({});
  const [heatMats, setHeatMats] = useState<Record<string, { alpha_mm2_s: number; k_w_mk: number }>>({});

  const [beamInp, setBeamInp] = useState({
    length_m: 1.2,
    youngs_modulus_gpa: 68.9,
    width_m: 0.05,
    height_m: 0.03,
    tip_load_n: 250,
    distributed_load_n_m: 40,
    num_nodes: 61,
  });
  const [beamRes, setBeamRes] = useState<Awaited<ReturnType<typeof api.studioRunCantilever>> | null>(null);

  const [heatInp, setHeatInp] = useState({
    length_m: 0.4,
    alpha_mm2_s: 68.9,
    t_init_c: 25,
    t_left_c: 160,
    t_right_c: 35,
    total_time_s: 120,
    nx: 51,
    nt: 120,
    scheme: 'Crank-Nicolson (Implicit)',
  });
  const [heatRes, setHeatRes] = useState<Awaited<ReturnType<typeof api.studioRunHeat>> | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    api.studioSimPresets().then((p) => {
      setBeamMats(p.beam_materials);
      setHeatMats(p.thermal_materials);
    });
    api.studioRunCantilever({ ...beamInp, save_to_db: false }).then(setBeamRes);
    api.studioRunHeat({ ...heatInp, save_to_db: false }).then(setHeatRes);
  }, []);

  const runBeam = async (saveToDb = false) => {
    const res = await api.studioRunCantilever({ ...beamInp, save_to_db: saveToDb });
    setBeamRes(res);
    if (res.saved_code) setMsg(`Saved ${res.saved_code} to Simulation History & V&V Centre.`);
  };

  const runHeat = async (saveToDb = false) => {
    const res = await api.studioRunHeat({ ...heatInp, save_to_db: saveToDb });
    setHeatRes(res);
    if (res.saved_code) setMsg(`Saved ${res.saved_code} to Simulation History & V&V Centre.`);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold font-serif">D. Engineering Simulation Lab</h2>
          <p className="text-sm text-[#4A463F] mt-1">
            Reproducible non-weaponized physics studies comparing finite-difference numerical solvers against analytical solutions.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setTab('beam')}
            className={tab === 'beam' ? 'studio-btn-primary' : 'studio-btn-secondary'}
          >
            Study 1: Cantilever Beam
          </button>
          <button
            onClick={() => setTab('heat')}
            className={tab === 'heat' ? 'studio-btn-primary' : 'studio-btn-secondary'}
          >
            Study 2: 1D Heat Conduction
          </button>
        </div>
      </div>

      {msg && <div className="bg-[#EFECE4] border border-[#C9C0B0] rounded-lg px-4 py-2 text-xs font-mono">{msg}</div>}

      {tab === 'beam' && beamRes && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="aero-card rounded-xl p-5 space-y-3 text-xs">
              <h3 className="text-base font-bold font-serif">Beam Parameters</h3>
              <label className="block space-y-1">
                <span className="font-semibold text-[#4A463F]">Material Preset</span>
                <select
                  className="aero-input w-full"
                  onChange={(e) => setBeamInp({ ...beamInp, youngs_modulus_gpa: Number(e.target.value) })}
                >
                  {Object.entries(beamMats).map(([k, v]) => (
                    <option key={k} value={v}>{k}</option>
                  ))}
                </select>
              </label>
              <div className="grid grid-cols-3 gap-2">
                <label className="space-y-1"><span>Length L (m)</span><input type="number" step="0.1" className="aero-input w-full" value={beamInp.length_m} onChange={(e) => setBeamInp({ ...beamInp, length_m: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Width b (m)</span><input type="number" step="0.005" className="aero-input w-full" value={beamInp.width_m} onChange={(e) => setBeamInp({ ...beamInp, width_m: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Height h (m)</span><input type="number" step="0.005" className="aero-input w-full" value={beamInp.height_m} onChange={(e) => setBeamInp({ ...beamInp, height_m: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Modulus E (GPa)</span><input type="number" step="1" className="aero-input w-full" value={beamInp.youngs_modulus_gpa} onChange={(e) => setBeamInp({ ...beamInp, youngs_modulus_gpa: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Tip Load P (N)</span><input type="number" step="25" className="aero-input w-full" value={beamInp.tip_load_n} onChange={(e) => setBeamInp({ ...beamInp, tip_load_n: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Uniform w (N/m)</span><input type="number" step="10" className="aero-input w-full" value={beamInp.distributed_load_n_m} onChange={(e) => setBeamInp({ ...beamInp, distributed_load_n_m: Number(e.target.value) })} /></label>
              </div>
              <div className="flex gap-2 pt-2">
                <button onClick={() => runBeam(false)} className="studio-btn-primary">Compute Deflection</button>
                <button onClick={() => runBeam(true)} className="studio-btn-secondary">Save &amp; Log to V&amp;V</button>
              </div>
            </div>

            <div className="aero-card rounded-xl p-5 space-y-2">
              <h3 className="text-base font-bold font-serif">Governing Equations &amp; Assumptions</h3>
              {beamRes.equations.map((eq, i) => (
                <div key={i} className="font-mono text-[11px] bg-[#FAF8F4] border border-[#DDD6C7] rounded px-2.5 py-1.5">{eq}</div>
              ))}
              <ul className="list-disc pl-5 text-xs text-[#4A463F] space-y-1 pt-1">
                {beamRes.assumptions.map((a, i) => <li key={i}>{a}</li>)}
              </ul>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <StatCard label="Analytical Tip" value={`${beamRes.metrics.tip_deflection_analytical_mm} mm`} />
            <StatCard label="Numerical Tip" value={`${beamRes.metrics.tip_deflection_numerical_mm} mm`} />
            <StatCard label="Max Abs Error" value={`${beamRes.metrics.max_abs_error_mm} mm`} />
            <StatCard label="Root Stress" value={`${beamRes.metrics.max_bending_stress_mpa} MPa`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Cantilever Deflection Profile (mm)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={beamRes.profile}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="x_m" tick={{ fill: '#111111', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Legend />
                    <Line type="monotone" dataKey="analytical_mm" name="Analytical" stroke="#111111" strokeWidth={2.5} dot={false} />
                    <Line type="monotone" dataKey="numerical_mm" name="Finite-Difference" stroke="#8E8577" strokeDasharray="4 4" dot={false} strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Spatial Discretization Error |Δy(x)| (mm)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={beamRes.profile}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="x_m" tick={{ fill: '#111111', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Line type="monotone" dataKey="abs_error_mm" name="Absolute Error (mm)" stroke="#111111" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'heat' && heatRes && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="aero-card rounded-xl p-5 space-y-3 text-xs">
              <h3 className="text-base font-bold font-serif">1D Thermal Conduction Parameters</h3>
              <div className="grid grid-cols-3 gap-2">
                <label className="space-y-1"><span>Length L (m)</span><input type="number" step="0.05" className="aero-input w-full" value={heatInp.length_m} onChange={(e) => setHeatInp({ ...heatInp, length_m: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Diffusivity α (mm²/s)</span><input type="number" step="1" className="aero-input w-full" value={heatInp.alpha_mm2_s} onChange={(e) => setHeatInp({ ...heatInp, alpha_mm2_s: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Time (s)</span><input type="number" step="10" className="aero-input w-full" value={heatInp.total_time_s} onChange={(e) => setHeatInp({ ...heatInp, total_time_s: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>T₀ (°C)</span><input type="number" className="aero-input w-full" value={heatInp.t_init_c} onChange={(e) => setHeatInp({ ...heatInp, t_init_c: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Left BC (°C)</span><input type="number" className="aero-input w-full" value={heatInp.t_left_c} onChange={(e) => setHeatInp({ ...heatInp, t_left_c: Number(e.target.value) })} /></label>
                <label className="space-y-1"><span>Right BC (°C)</span><input type="number" className="aero-input w-full" value={heatInp.t_right_c} onChange={(e) => setHeatInp({ ...heatInp, t_right_c: Number(e.target.value) })} /></label>
                <label className="space-y-1 col-span-2"><span>Scheme</span>
                  <select className="aero-input w-full" value={heatInp.scheme} onChange={(e) => setHeatInp({ ...heatInp, scheme: e.target.value })}>
                    <option>Crank-Nicolson (Implicit)</option>
                    <option>Explicit FTCS</option>
                  </select>
                </label>
                <label className="space-y-1"><span>Time Steps (nt)</span><input type="number" className="aero-input w-full" value={heatInp.nt} onChange={(e) => setHeatInp({ ...heatInp, nt: Number(e.target.value) })} /></label>
              </div>
              <div className="flex gap-2 pt-2">
                <button onClick={() => runHeat(false)} className="studio-btn-primary">Solve Heat PDE</button>
                <button onClick={() => runHeat(true)} className="studio-btn-secondary">Save &amp; Log to V&amp;V</button>
              </div>
            </div>

            <div className="aero-card rounded-xl p-5 space-y-2">
              <h3 className="text-base font-bold font-serif">Governing PDE &amp; Stability</h3>
              {heatRes.equations.map((eq, i) => (
                <div key={i} className="font-mono text-[11px] bg-[#FAF8F4] border border-[#DDD6C7] rounded px-2.5 py-1.5">{eq}</div>
              ))}
              <div className="mt-2 p-3 rounded bg-[#EFECE4] border border-[#C9C0B0] text-xs font-medium">
                {heatRes.stability_note}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <StatCard label="Fourier Number (Fo)" value={heatRes.fourier_number} />
            <StatCard label="Final Midpoint" value={`${heatRes.final_midpoint_temp_c} °C`} />
            <StatCard label="Max Abs Error" value={`${heatRes.max_abs_error_c} °C`} />
            <StatCard label="Profile RMSE" value={`${heatRes.rmse_c} °C`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Final Spatial Temperature Profile (°C)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={heatRes.spatial}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="x_m" tick={{ fill: '#111111', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Legend />
                    <Line type="monotone" dataKey="analytical_c" name="Analytical Fourier" stroke="#111111" strokeWidth={2.5} dot={false} />
                    <Line type="monotone" dataKey="numerical_c" name="Numerical" stroke="#8E8577" strokeDasharray="4 4" dot={false} strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Temperature vs Time at Probe Locations</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={heatRes.temporal}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="t_s" tick={{ fill: '#111111', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Legend />
                    <Line type="monotone" dataKey="q1_c" name="x = 0.25L" stroke="#57524A" dot={false} />
                    <Line type="monotone" dataKey="mid_num_c" name="x = 0.50L (Num)" stroke="#111111" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="mid_ana_c" name="x = 0.50L (Ana)" stroke="#9E9381" strokeDasharray="3 3" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
